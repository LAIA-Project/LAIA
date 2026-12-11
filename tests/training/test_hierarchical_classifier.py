import numpy as np
import pytest
from scipy import sparse
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier

from laia_flights.models.hierarchical import HierarchicalDelayClassifier


def test_hierarchy_trains_on_conditional_population_and_predicts_all_rows():
    X = sparse.csr_matrix([[0], [1], [2], [3]])
    labels = ["on_time", "on_time", "moderate_delay", "severe_delay"]
    model = HierarchicalDelayClassifier(
        DummyClassifier(strategy="prior"), DummyClassifier(strategy="prior"),
    ).fit(X, labels)

    assert model.disruption_estimator_.class_prior_.tolist() == [0.5, 0.5]
    assert model.severity_estimator_.class_prior_.tolist() == [0.5, 0.5]
    np.testing.assert_allclose(
        model.predict_proba(X), np.tile([0.5, 0.25, 0.25], (4, 1)),
    )
    assert model.predict(X).tolist() == ["on_time"] * 4


def test_hierarchy_requires_all_three_labels():
    model = HierarchicalDelayClassifier(DummyClassifier(), DummyClassifier())
    with pytest.raises(ValueError, match="all three classes"):
        model.fit([[0], [1]], ["on_time", "moderate_delay"])


class InvalidProbabilityClassifier(ClassifierMixin, BaseEstimator):
    def fit(self, X, y):
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        return np.tile([0.4, 0.9], (len(X), 1))


def test_hierarchy_rejects_invalid_stage_probabilities():
    model = HierarchicalDelayClassifier(
        InvalidProbabilityClassifier(), DummyClassifier(),
    ).fit([[0], [1], [2]], ["on_time", "moderate_delay", "severe_delay"])
    with pytest.raises(ValueError, match="invalid probabilities"):
        model.predict_proba([[0], [1]])


def test_hierarchy_fits_lightgbm_and_conditional_catboost():
    import pandas as pd

    from laia_flights.models.registry import make_classifier

    X = pd.DataFrame({"schedule": range(30), "distance": np.arange(30) % 4})
    labels = ["on_time", "moderate_delay", "severe_delay"] * 10
    model = HierarchicalDelayClassifier(
        make_classifier("lightgbm", {"n_estimators": 3}, classifier_seed=42),
        make_classifier("catboost", {"iterations": 3, "loss_function": "Logloss"}, classifier_seed=42),
    ).fit(X, labels)
    probabilities = model.predict_proba(X)
    assert probabilities.shape == (30, 3)
    np.testing.assert_allclose(probabilities.sum(axis=1), 1.0)
    assert set(model.predict(X)).issubset(model.classes_)
