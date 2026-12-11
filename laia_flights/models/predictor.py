"""A complete, configuration-bound predictor; no model is loaded on import."""
from copy import deepcopy
import math

import numpy as np

from laia_flights.features import FROZEN_PROFILE, feature_rows, fingerprint, validate_config
from laia_flights.cache import current_cache


class FlightPredictor:
    """Serializable raw-record predictor with its complete preprocessing contract.

    The estimator holds learned encoding/scaling/model state; config holds the
    deterministic raw-input transformations. Both travel together to serving.
    """
    def __init__(self, config, estimator):
        validate_config(config)
        # Freeze caller-owned dictionaries to avoid accidental experiment/API
        # changes mutating a predictor after it has been fitted.
        self.config = deepcopy(config)
        self.config_hash = fingerprint(config)
        self.estimator = estimator

    def predict(self, records):
        """Return one class per raw input, retaining its original position."""
        return self.estimator.predict(self._features(records))

    def predict_proba(self, records):
        """Probabilities in configured class order, independent of sklearn order."""
        indices = [list(self.estimator.classes_).index(c) for c in self.config["classes"]]
        return self.estimator.predict_proba(self._features(records))[:, indices]

    def _features(self, records):
        cache = current_cache()
        return (cache.extract(records, self.config, feature_rows) if cache is not None
                else feature_rows(records, self.config))

    @property
    def supports_probabilities(self):
        return hasattr(self.estimator, "predict_proba")


class MatchedHistoryPredictor:
    """Route eligible probability-feature rows to their matched history model."""

    HISTORY_FIELDS = (
        "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY",
    )

    def __init__(self, config, base_predictor, history_predictor):
        validate_config(config)
        from laia_flights.training.compact_data import _base_history_feature_config
        expected_base = _base_history_feature_config(config)
        if (not isinstance(base_predictor, FlightPredictor)
                or {key: value for key, value in base_predictor.config.items() if key != "experiment"}
                != expected_base):
            raise ValueError("Matched base predictor does not match the history model contract")
        if (history_predictor is not None
                and (not isinstance(history_predictor, FlightPredictor)
                     or {key: value for key, value in history_predictor.config.items()
                         if key != "experiment"} != config)):
            raise ValueError("History predictor does not match its frozen feature contract")
        base_experiment = base_predictor.config.get("experiment")
        history_experiment = (None if history_predictor is None
                              else history_predictor.config.get("experiment"))
        if (history_predictor is not None and base_experiment is not None
                and history_experiment != base_experiment):
            raise ValueError("Matched predictor members do not share experiment settings")
        self.config = deepcopy(config)
        if base_experiment is not None:
            self.config["experiment"] = deepcopy(base_experiment)
        self.config_hash = fingerprint(self.config)
        self.base_predictor = base_predictor
        self.history_predictor = history_predictor
        self.history_training_n = None
        self.history_model_status = None
        self.history_training_class_counts = None

    @property
    def estimator(self):
        predictor = self.history_predictor or self.base_predictor
        return predictor.estimator

    @property
    def supports_probabilities(self):
        return (self.base_predictor.supports_probabilities
                and (self.history_predictor is None or self.history_predictor.supports_probabilities))

    def _eligible_indices(self, records):
        eligible = []
        for index, record in enumerate(records):
            present = [name in record for name in self.HISTORY_FIELDS]
            if not any(present):
                continue
            if not all(present):
                raise ValueError("History probabilities must be complete or absent")
            values = [record[name] for name in self.HISTORY_FIELDS]
            if any(type(value) not in (int, float) or not math.isfinite(value)
                   or not 0 <= value <= 1 for value in values):
                raise ValueError("History probabilities must be finite values in [0, 1]")
            if not math.isclose(sum(values), 1.0, rel_tol=0.0, abs_tol=1e-12):
                raise ValueError("History probabilities must sum to one")
            eligible.append(index)
        return eligible if self.history_predictor is not None else []

    def predict(self, records):
        eligible = self._eligible_indices(records)
        base_records = [
            {key: value for key, value in record.items() if key not in self.HISTORY_FIELDS}
            for record in records
        ]
        result = list(self.base_predictor.predict(base_records))
        if eligible:
            predictions = self.history_predictor.predict([records[index] for index in eligible])
            for index, prediction in zip(eligible, predictions, strict=True):
                result[index] = prediction
        return result

    def predict_proba(self, records):
        eligible = self._eligible_indices(records)
        base_records = [
            {key: value for key, value in record.items() if key not in self.HISTORY_FIELDS}
            for record in records
        ]
        result = np.asarray(self.base_predictor.predict_proba(base_records), dtype=float).copy()
        if eligible:
            probabilities = self.history_predictor.predict_proba(
                [records[index] for index in eligible])
            result[eligible] = probabilities
        return result


def fit_baseline(records, labels, config, model="logistic", seed=42):
    """Fit an honest reference using training records/labels supplied by the caller.

    Extraction is chunked to respect the shared batch limit. Vocabulary, scaling
    and classifier are fitted together here; validation/test records must not be
    supplied to this function by the development workflow.
    """
    if model == "logistic" and config["active_profile"] == FROZEN_PROFILE:
        if seed != 42:
            raise ValueError("The frozen baseline requires classifier seed 42")
        import warnings
        from sklearn.exceptions import ConvergenceWarning
        from laia_flights.training.representations import fit_frozen_baseline
        with warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            return fit_frozen_baseline(records, labels, config)

    from sklearn.dummy import DummyClassifier
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import MaxAbsScaler

    if model not in {"dummy", "logistic"}:
        raise ValueError("Expected dummy or logistic")
    if set(labels) != set(config["classes"]):
        raise ValueError("Training sample must contain all three classes")
    features = []
    size = config["max_batch_size"]
    for start in range(0, len(records), size):
        features.extend(feature_rows(records[start:start + size], config))
    classifier = (DummyClassifier(strategy="most_frequent") if model == "dummy" else
                  LogisticRegression(max_iter=1000, random_state=seed))
    # MaxAbsScaler preserves sparse one-hot indicators and scales numeric ranges;
    # it is fitted on training only, alongside the categorical vocabulary.
    estimator = make_pipeline(DictVectorizer(sparse=True), MaxAbsScaler(), classifier)
    estimator.fit(features, labels)
    return FlightPredictor(config, estimator)
