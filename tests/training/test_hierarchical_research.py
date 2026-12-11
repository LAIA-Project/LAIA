import json
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import log_loss

from laia_flights.models.hierarchical import CLASSES
from laia_flights.training.hierarchical_research import ResearchExample, fit_paired_research
from scripts.training.run_hierarchical_full_research import _content_hash, fit_models
from scripts.training.run_hierarchical_cached_research import load_partition
from scripts.training.hierarchical_frozen_contract import validate_manifest, verify_artifacts
from scripts.training.hierarchical_single import fit_hierarchical
from scripts.training.resume_hierarchical_full_research import write_partition_cache


def partition(month, count=18):
    start = datetime(2022, month, 1, tzinfo=timezone.utc)
    return [
        ResearchExample(
            identity=f"{month}-{index}",
            cutoff=start + timedelta(hours=index),
            label_available_at=start + timedelta(hours=index + 3),
            label=CLASSES[index % 3],
            features={"distance": float(index), "carrier": "AA" if index % 2 else "BB",
                      "past_signal": None if month == 1 else 0.5},
        )
        for index in range(count)
    ]


def test_paired_research_fits_calibrated_models_on_identical_rows():
    parts = [partition(month) for month in (1, 2, 3, 4)]
    models, metrics = fit_paired_research(
        *parts, lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3},
    )
    rows = [item.features for item in parts[-1]]
    for name in ("flat", "hierarchical"):
        probabilities = models[name].predict_proba(rows)
        assert probabilities.shape == (len(rows), 3)
        np.testing.assert_allclose(probabilities.sum(axis=1), 1)
        assert metrics[name]["class_order"] == list(CLASSES)
        assert sum(sum(row) for row in metrics[name]["confusion_matrix"]) == len(rows)
        assert np.isfinite(metrics[name]["log_loss"])
        expected = log_loss(
            [CLASSES.index(item.label) for item in parts[-1]], probabilities, labels=[0, 1, 2],
        )
        assert metrics[name]["log_loss"] == pytest.approx(expected)
    representation = models["hierarchical"].model.severity_estimator_.named_steps[
        "nativecategoricalrepresentation"
    ]
    assert representation.transform([rows[0]])["past_signal"].iloc[0] == 0.5


def test_paired_research_rejects_late_training_labels():
    parts = [partition(month) for month in (1, 2, 3, 4)]
    item = parts[0][0]
    parts[0][0] = ResearchExample(
        item.identity, item.cutoff, parts[1][0].cutoff, item.label, item.features,
    )
    with pytest.raises(ValueError, match="labels available"):
        fit_paired_research(*parts)


def test_single_cascade_fits_without_flat_comparator(monkeypatch):
    from laia_flights.training import hierarchical_research

    calls = []
    original = hierarchical_research._fit_model

    def record_fit(*args):
        calls.append(args[0])
        return original(*args)

    monkeypatch.setattr("scripts.training.hierarchical_single._fit_model", record_fit)
    parts = [partition(month) for month in (1, 2, 3, 4)]
    predictor = fit_hierarchical(
        *parts, lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3},
    )
    assert len(calls) == 1
    probabilities = predictor.predict_proba([item.features for item in parts[-1]])
    assert probabilities.shape == (len(parts[-1]), 3)
    np.testing.assert_allclose(probabilities.sum(axis=1), 1)


def test_single_cascade_rejects_late_training_labels():
    parts = [partition(month) for month in (1, 2, 3, 4)]
    item = parts[0][0]
    parts[0][0] = ResearchExample(
        item.identity, item.cutoff, parts[1][0].cutoff, item.label, item.features,
    )
    with pytest.raises(ValueError, match="labels available"):
        fit_hierarchical(*parts)


def test_full_research_applies_threads_through_execution_context():
    parts = [partition(month) for month in (1, 2, 3, 4)]
    models, _ = fit_models(
        parts, seed=42, threads=2, lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3},
    )
    severity = models["hierarchical"].model.severity_estimator_
    estimator = severity.named_steps["catboostclassifieradapter"].estimator_
    assert estimator.get_param("thread_count") == 2


def test_recovery_partition_cache_preserves_feature_content(tmp_path):
    examples = partition(1, count=3)
    hashes = write_partition_cache(tmp_path, [examples])
    assert len(hashes) == 1
    recovered = []
    for line in (tmp_path / "partition-0.jsonl").read_text().splitlines():
        identity, cutoff, available, label, features = json.loads(line)
        recovered.append(ResearchExample(
            identity, datetime.fromisoformat(cutoff), datetime.fromisoformat(available), label, features,
        ))
    assert _content_hash(recovered) == _content_hash(examples)
    path = tmp_path / "partition-0.jsonl"
    loaded = load_partition(
        path, expected_file_sha256=hashes[0],
        expected_content_sha256=_content_hash(examples), expected_count=len(examples),
    )
    assert loaded == examples
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_partition(path, expected_file_sha256="0" * 64,
                       expected_content_sha256=_content_hash(examples), expected_count=len(examples))


def test_frozen_contract_rejects_modified_artifact(tmp_path):
    source = json.loads(Path("configs/hierarchical-research/manifest.json").read_text(encoding="utf-8"))
    report = {
        "scope": source["scope"], "release_permitted": False,
        "source_tree_sha256": source["source_tree_sha256"], "runtime": source["runtime"],
        "logical_feature_names": list(source["smoke_input"]), "seeds": {},
    }
    for name in source["artifacts"]:
        if name == "report.json":
            continue
        content = name.encode()
        (tmp_path / name).write_bytes(content)
        source["artifacts"][name] = hashlib.sha256(content).hexdigest()
    for seed in range(42, 47):
        report["seeds"][str(seed)] = {
            "artifacts_sha256": {"hierarchical": source["artifacts"][f"hierarchical-seed-{seed}.joblib"]}
        }
    content = json.dumps(report).encode()
    (tmp_path / "report.json").write_bytes(content)
    source["artifacts"]["report.json"] = hashlib.sha256(content).hexdigest()
    validate_manifest(source)
    verify_artifacts(source, tmp_path)
    (tmp_path / "hierarchical-seed-42.joblib").write_bytes(b"modified")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_artifacts(source, tmp_path)
