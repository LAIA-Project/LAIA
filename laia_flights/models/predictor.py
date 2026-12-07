"""A complete, configuration-bound predictor; no model is loaded on import."""
from copy import deepcopy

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
