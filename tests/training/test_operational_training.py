import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features import fingerprint, load_config
from laia_flights.training.hierarchical_research import ResearchExample, _source_tree_hash
from laia_operational.training import score, train_and_validate
from scripts.training.prepare_operational_features import _operational_hash
from scripts.training.train_operational_cascade import main


def examples(month):
    start = datetime(2022, month, 1, tzinfo=timezone.utc)
    labels = ("on_time", "moderate_delay", "severe_delay")
    return [
        ResearchExample(f"{month}-{i}", start + timedelta(days=i),
                        start + timedelta(days=i, hours=2), labels[i % 3],
                        {"distance": 1000 + i, "carrier": "AA"})
        for i in range(9)
    ]


def test_one_cascade_trains_and_evaluates_only_on_later_partition():
    partitions = [examples(month) for month in (1, 2, 3, 4)]
    predictor, report = train_and_validate(
        partitions, threads=1,
        lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3, "thread_count": 1},
    )
    assert len(predictor.predict([item.features for item in partitions[3]])) == 9
    assert len(predictor.predict([
        {"distance": None, "carrier": "AA"},
        {"distance": 1000, "carrier": "UNSEEN"},
    ])) == 2
    assert sum(map(sum, report["metrics"]["confusion_matrix"])) == 9
    assert set(report["metrics"]["class_order"]) == {"on_time", "moderate_delay", "severe_delay"}
    assert score(predictor, partitions[3][:1])["summary"]["accuracy"] in (0, 1)


def test_rejects_overlapping_train_and_calibration_before_fitting():
    partitions = [examples(month) for month in (1, 1, 3, 4)]
    with pytest.raises(ValueError, match="disjoint"):
        train_and_validate(partitions)


def test_local_training_entrypoint_writes_verified_model_and_coverage(tmp_path):
    prepared = tmp_path / "prepared"
    prepared.mkdir()
    partitions = [examples(month) for month in (1, 2, 3, 4)]

    def write(name, items):
        data = "".join(json.dumps([item.identity, item.cutoff.isoformat(), item.label_available_at.isoformat(),
                                   item.label, item.features]) + "\n" for item in items).encode()
        (prepared / name).write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    hashes = [write(f"partition-{i}.jsonl", items) for i, items in enumerate(partitions)]
    coverage = {str(n): write(f"coverage-{n}.jsonl", partitions[3]) for n in (10, 50, 100)}
    config = load_config()
    config_data = json.dumps(config).encode()
    (prepared / "feature_config.json").write_bytes(config_data)
    evidence = {
        "scope": "local_operational_replay_not_release",
        "research_source_sha256": _source_tree_hash(), "operational_source_sha256": _operational_hash(),
        "partition_counts": [9] * 4, "partition_sha256": hashes,
        "feature_config_sha256": fingerprint(config),
        "feature_config_file_sha256": hashlib.sha256(config_data).hexdigest(),
        "airport_timezone_sha256": "a" * 64,
        "coverage_counts": {str(n): 9 for n in (10, 50, 100)},
        "coverage_sha256": coverage, "coverage_days": ["2022-04-01"], "assumptions": [],
    }
    data = json.dumps(evidence).encode()
    (prepared / "input_evidence.json").write_bytes(data)
    output = tmp_path / "result"
    main(["--prepared", str(prepared), "--evidence-sha256", hashlib.sha256(data).hexdigest(),
          "--output", str(output), "--threads", "1"])
    report = json.loads((output / "report.json").read_text())
    assert report["model_sha256"] == hashlib.sha256((output / "cascade.joblib").read_bytes()).hexdigest()
    assert set(report["coverage"]) == {"10", "50", "100"}
