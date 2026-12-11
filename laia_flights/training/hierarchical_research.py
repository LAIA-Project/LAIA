"""Time-separated paired research for the alternative hierarchical classifier."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import importlib.metadata
from itertools import product
import json
from pathlib import Path
import platform

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, confusion_matrix, f1_score, log_loss,
    precision_recall_fscore_support,
)
from sklearn.pipeline import make_pipeline

from laia_flights.features.hierarchical_priors import _utc
from laia_flights.models.hierarchical import CLASSES, HierarchicalDelayClassifier
from laia_flights.models.registry import make_classifier
from laia_flights.training.configuration import NativeCategoricalRepresentation, ResearchRepresentation


@dataclass(frozen=True)
class ResearchExample:
    identity: str
    cutoff: datetime
    label_available_at: datetime
    label: str
    features: dict

    def __post_init__(self):
        if not isinstance(self.identity, str) or not self.identity or self.identity != self.identity.strip():
            raise ValueError("A stable example identity is required")
        _utc(self.cutoff)
        _utc(self.label_available_at)
        if self.label not in CLASSES:
            raise ValueError("Invalid research label")
        if not isinstance(self.features, dict) or not self.features:
            raise ValueError("A nonempty feature mapping is required")


def _representation(native, max_dense_bytes):
    kind = NativeCategoricalRepresentation if native else ResearchRepresentation
    return kind(kind="none", scope="numeric", numeric_scaling="none",
                max_dense_bytes=max_dense_bytes)


def _probabilities(model, rows):
    values = np.asarray(model.predict_proba(rows), dtype=float)
    if values.shape != (len(rows), len(CLASSES)):
        raise ValueError("Model returned invalid multiclass probability shape")
    if (not np.isfinite(values).all() or np.any(values < 0) or np.any(values > 1)
            or not np.allclose(values.sum(axis=1), 1.0, rtol=0.0, atol=1e-8)):
        raise ValueError("Model returned invalid multiclass probabilities")
    classes = list(model.classes_)
    if set(classes) != set(CLASSES):
        raise ValueError("Model classes do not match the flight labels")
    return values[:, [classes.index(label) for label in CLASSES]]


def _calibration_input(probabilities):
    return np.log(np.maximum(probabilities, 1e-15))


def _source_tree_hash():
    digest = hashlib.sha256()
    root = Path(__file__).resolve().parents[2]
    for path in sorted((root / "laia_flights").rglob("*.py")):
        if path.is_symlink():
            raise ValueError("Research source tree cannot contain symbolic-link Python files")
        name = path.relative_to(root).as_posix().encode("utf-8")
        content = path.read_bytes()
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


class CalibratedResearchPredictor:
    """Keep the fitted classifier, calibration and decision policy together."""

    def __init__(self, model, calibrator, multipliers):
        self.model = model
        self.calibrator = calibrator
        self.multipliers = np.asarray(multipliers, dtype=float)
        if (self.multipliers.shape != (3,) or not np.isfinite(self.multipliers).all()
                or np.any(self.multipliers <= 0)):
            raise ValueError("Three positive finite decision multipliers are required")
        if set(self.calibrator.classes_) != set(CLASSES):
            raise ValueError("Calibrator classes do not match the flight labels")

    def predict_proba(self, rows):
        probabilities = _probabilities(self.model, rows)
        calibrated = self.calibrator.predict_proba(_calibration_input(probabilities))
        order = [list(self.calibrator.classes_).index(label) for label in CLASSES]
        result = np.asarray(calibrated[:, order], dtype=float)
        if (not np.isfinite(result).all() or np.any(result < 0) or np.any(result > 1)
                or not np.allclose(result.sum(axis=1), 1.0, rtol=0.0, atol=1e-8)):
            raise ValueError("Calibrator returned invalid probabilities")
        return result

    def predict(self, rows):
        scores = self.predict_proba(rows) * self.multipliers
        return np.asarray(CLASSES)[np.argmax(scores, axis=1)]


def _validate_partitions(partitions):
    if any(not items for items in partitions):
        raise ValueError("Training, calibration, decision and evaluation partitions must be nonempty")
    examples = [item for partition in partitions for item in partition]
    if any(not isinstance(item, ResearchExample) for item in examples):
        raise ValueError("Research partitions require ResearchExample records")
    identities = [item.identity for item in examples]
    if len(identities) != len(set(identities)):
        raise ValueError("Research partitions must have disjoint flight identities")
    feature_names = set(examples[0].features)
    if any(set(item.features) != feature_names for item in examples):
        raise ValueError("Research feature contracts must be identical across partitions")
    for previous, following in zip(partitions[:-1], partitions[1:], strict=True):
        next_cutoff = min(_utc(item.cutoff) for item in following)
        if any(_utc(item.cutoff) >= next_cutoff or _utc(item.label_available_at) >= next_cutoff
               for item in previous):
            raise ValueError("Each preceding partition must precede the next cutoff with labels available")
    for partition in partitions[:3]:
        if {item.label for item in partition} != set(CLASSES):
            raise ValueError("Training, calibration and decision partitions require all classes")


def _fit_model(model, train, calibration, decision):
    model.fit([item.features for item in train], [item.label for item in train])
    calibration_rows = [item.features for item in calibration]
    calibration_labels = [item.label for item in calibration]
    calibrator = LogisticRegression(max_iter=1000, random_state=42).fit(
        _calibration_input(_probabilities(model, calibration_rows)), calibration_labels,
    )
    initial = CalibratedResearchPredictor(model, calibrator, [1.0, 1.0, 1.0])
    probabilities = initial.predict_proba([item.features for item in decision])
    labels = [item.label for item in decision]
    choices = [(1.0, moderate, severe) for moderate, severe in product((0.5, 1.0, 2.0), repeat=2)]
    best = max(
        choices,
        key=lambda weights: (
            f1_score(
                labels, np.asarray(CLASSES)[np.argmax(probabilities * weights, axis=1)],
                labels=list(CLASSES), average="macro", zero_division=0,
            ),
            -sum(abs(np.log(weight)) for weight in weights),
        ),
    )
    return CalibratedResearchPredictor(model, calibrator, best)


def fit_paired_research(train, calibration, decision, evaluation, *,
                        seed=42, lightgbm_parameters=None, catboost_parameters=None,
                        max_dense_bytes=268435456):
    """Fit matched flat/cascade models on distinct chronological partitions.

    Inputs must already carry point-in-time features and truthful label
    availability; this function does not validate their upstream provenance.
    """
    partitions = tuple(list(items) for items in (train, calibration, decision, evaluation))
    _validate_partitions(partitions)
    train, calibration, decision, evaluation = partitions
    lightgbm_parameters = dict(lightgbm_parameters or {})
    catboost_parameters = dict(catboost_parameters or {})
    catboost_parameters.setdefault("loss_function", "Logloss")
    if catboost_parameters["loss_function"] != "Logloss":
        raise ValueError("Conditional severity requires binary CatBoost Logloss")
    flat = make_pipeline(
        _representation(False, max_dense_bytes),
        make_classifier("lightgbm", lightgbm_parameters, classifier_seed=seed),
    )
    disruption = make_pipeline(
        _representation(False, max_dense_bytes),
        make_classifier("lightgbm", lightgbm_parameters, classifier_seed=seed),
    )
    severity = make_pipeline(
        _representation(True, max_dense_bytes),
        make_classifier("catboost", catboost_parameters, classifier_seed=seed),
    )
    hierarchy = HierarchicalDelayClassifier(disruption, severity)
    models = {
        "flat": _fit_model(flat, train, calibration, decision),
        "hierarchical": _fit_model(hierarchy, train, calibration, decision),
    }
    rows = [item.features for item in evaluation]
    labels = [item.label for item in evaluation]
    metrics = {}
    for name, predictor in models.items():
        probabilities = predictor.predict_proba(rows)
        predictions = predictor.predict(rows)
        precision, recall, per_class_f1, support = precision_recall_fscore_support(
            labels, predictions, labels=list(CLASSES), zero_division=0,
        )
        severe = np.asarray(labels) == "severe_delay"
        predicted_severe = predictions == "severe_delay"
        truth = np.eye(3)[[CLASSES.index(label) for label in labels]]
        reliability = {}
        for index, label in enumerate(CLASSES):
            scores = probabilities[:, index]
            bins = np.minimum((scores * 10).astype(int), 9)
            reliability[label] = [
                {"bin": bucket, "count": int(np.sum(bins == bucket)),
                 "mean_probability": float(np.mean(scores[bins == bucket])),
                 "observed_frequency": float(np.mean(truth[bins == bucket, index]))}
                for bucket in range(10) if np.any(bins == bucket)
            ]
        metrics[name] = {
            "accuracy": float(accuracy_score(labels, predictions)),
            "macro_f1": float(f1_score(labels, predictions, labels=list(CLASSES),
                                       average="macro", zero_division=0)),
            "log_loss": float(log_loss(
                [CLASSES.index(label) for label in labels], probabilities, labels=[0, 1, 2],
            )),
            "confusion_matrix": confusion_matrix(labels, predictions, labels=list(CLASSES)).tolist(),
            "class_order": list(CLASSES),
            "decision_multipliers": predictor.multipliers.tolist(),
            "per_class": {
                label: {"precision": float(precision[i]), "recall": float(recall[i]),
                        "f1": float(per_class_f1[i]), "support": int(support[i])}
                for i, label in enumerate(CLASSES)
            },
            "severe_true_alerts": int(np.sum(severe & predicted_severe)),
            "severe_false_alerts": int(np.sum(~severe & predicted_severe)),
            "severe_average_precision": (
                float(average_precision_score(severe, probabilities[:, 2])) if np.any(severe) else None
            ),
            "multiclass_brier": float(np.mean(np.sum((probabilities - truth) ** 2, axis=1))),
            "reliability_bins": reliability,
        }
    return models, metrics


def run_bts_research(rows, feature_config, timezones, *,
                     history_start, history_end, schedule_publication_at,
                     max_source_rows, boundaries, target_identities=None,
                     seed=42, lightgbm_parameters=None, catboost_parameters=None):
    """Run a bounded in-memory research comparison from simulated BTS events.

    Four timezone-aware boundaries end the training, calibration, decision and
    evaluation periods respectively. This is not a release bundle or a claim
    that retrospective BTS schedules were genuinely available at each cutoff.
    """
    from laia_flights.data.hierarchical_replay import prepare_bts_replay

    boundaries = tuple(_utc(value) for value in boundaries)
    if len(boundaries) != 4 or any(left >= right for left, right in zip(boundaries[:-1], boundaries[1:], strict=True)):
        raise ValueError("Four strictly increasing chronological boundaries are required")
    source_hash = _source_tree_hash()
    examples, provenance = prepare_bts_replay(
        rows, feature_config, timezones, history_start=history_start, history_end=history_end,
        schedule_publication_at=schedule_publication_at, max_source_rows=max_source_rows,
        target_identities=target_identities,
    )
    partitions = [[], [], [], []]
    for example in examples:
        for index, boundary in enumerate(boundaries):
            if _utc(example.cutoff) < boundary:
                partitions[index].append(example)
                break
    models, metrics = fit_paired_research(
        *partitions, seed=seed, lightgbm_parameters=lightgbm_parameters,
        catboost_parameters=catboost_parameters,
    )
    sample = [partitions[0][0].features]
    flat_transform = models["flat"].model.named_steps["researchrepresentation"]
    severity_transform = models["hierarchical"].model.severity_estimator_.named_steps[
        "nativecategoricalrepresentation"
    ]
    partition_hashes = []
    for partition in partitions:
        digest = hashlib.sha256()
        for item in partition:
            encoded = json.dumps(
                [item.identity, _utc(item.cutoff).isoformat(), _utc(item.label_available_at).isoformat(),
                 item.label, item.features],
                sort_keys=True, separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
        partition_hashes.append(digest.hexdigest())
    if _source_tree_hash() != source_hash:
        raise ValueError("Research source tree changed during execution")
    report = {
        "scope": "offline_research_only",
        "provenance": provenance,
        "limitations": [
            "Final BTS schedules and event receipt times are simulated, not verified historical snapshots.",
            "Aircraft assignment, weather and live queue features are unavailable.",
            "This in-memory replay has not been validated at full BTS scale.",
        ],
        "source_row_budget": max_source_rows,
        "cutoff": "scheduled_departure_minus_2_hours",
        "boundaries_utc": [value.isoformat() for value in boundaries],
        "partition_counts": [len(partition) for partition in partitions],
        "partition_content_sha256": partition_hashes,
        "source_tree_sha256": source_hash,
        "runtime": {
            "python": platform.python_version(),
            **{name: importlib.metadata.version(name) for name in
               ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")},
        },
        "logical_feature_names": sorted(sample[0]),
        "evaluation_feature_missing_counts": {
            name: sum(item.features[name] is None for item in partitions[3])
            for name in sample[0]
        },
        "encoded_dimensions": {
            "flat_and_disruption": int(flat_transform.transform(sample).shape[1]),
            "severity_native": int(severity_transform.transform(sample).shape[1]),
        },
        "seed": seed,
        "lightgbm_parameters": dict(lightgbm_parameters or {}),
        "catboost_parameters": {"loss_function": "Logloss", **dict(catboost_parameters or {})},
        "numeric_scaling": "none",
        "metrics": metrics,
    }
    return models, report
