"""Research-only two-stage arrival-delay classifier."""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.utils import _safe_indexing
from sklearn.utils.validation import _num_samples, check_is_fitted


CLASSES = ("on_time", "moderate_delay", "severe_delay")


class HierarchicalDelayClassifier(ClassifierMixin, BaseEstimator):
    """Combine a disruption classifier with a conditional severity classifier."""

    def __init__(self, disruption_estimator, severity_estimator):
        self.disruption_estimator = disruption_estimator
        self.severity_estimator = severity_estimator

    def fit(self, X, y):
        labels = np.asarray(y)
        if labels.ndim != 1 or len(labels) != _num_samples(X) or set(labels) != set(CLASSES):
            raise ValueError("Hierarchical training requires aligned rows and all three classes")

        delayed = labels != "on_time"
        self.disruption_estimator_ = clone(self.disruption_estimator)
        self.severity_estimator_ = clone(self.severity_estimator)
        self.disruption_estimator_.fit(X, delayed.astype(int))
        self.severity_estimator_.fit(
            _safe_indexing(X, np.flatnonzero(delayed)),
            (labels[delayed] == "severe_delay").astype(int),
        )
        self.classes_ = np.asarray(CLASSES)
        return self

    @staticmethod
    def _positive_probability(estimator, X):
        classes = np.asarray(estimator.classes_)
        if classes.ndim != 1 or set(classes.tolist()) != {0, 1}:
            raise ValueError("Binary estimator must contain classes 0 and 1")
        probabilities = np.asarray(estimator.predict_proba(X), dtype=float)
        if probabilities.shape != (_num_samples(X), 2):
            raise ValueError("Binary estimator returned an invalid probability shape")
        if (not np.isfinite(probabilities).all()
                or np.any(probabilities < 0)
                or np.any(probabilities > 1)
                or not np.allclose(probabilities.sum(axis=1), 1.0, rtol=0.0, atol=1e-8)):
            raise ValueError("Binary estimator returned invalid probabilities")
        return probabilities[:, int(np.flatnonzero(classes == 1)[0])]

    def predict_proba(self, X):
        check_is_fitted(self, ("disruption_estimator_", "severity_estimator_", "classes_"))
        disruption = self._positive_probability(self.disruption_estimator_, X)
        severe_given_disruption = self._positive_probability(self.severity_estimator_, X)
        return np.column_stack((
            1.0 - disruption,
            disruption * (1.0 - severe_given_disruption),
            disruption * severe_given_disruption,
        ))

    def predict(self, X):
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]
