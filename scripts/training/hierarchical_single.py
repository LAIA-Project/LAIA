"""Fit the hierarchical research predictor without its flat comparator."""
from sklearn.pipeline import make_pipeline

from laia_flights.models.hierarchical import HierarchicalDelayClassifier
from laia_flights.models.registry import make_classifier
from laia_flights.training.hierarchical_research import (
    _fit_model,
    _representation,
    _validate_partitions,
)


def fit_hierarchical(train, calibration, decision, evaluation, *,
                     seed=42, lightgbm_parameters=None, catboost_parameters=None,
                     max_dense_bytes=268435456):
    """Fit one calibrated cascade with separate chronological partitions."""
    partitions = tuple(list(items) for items in (train, calibration, decision, evaluation))
    _validate_partitions(partitions)
    train, calibration, decision, _ = partitions
    lightgbm_parameters = dict(lightgbm_parameters or {})
    catboost_parameters = dict(catboost_parameters or {})
    catboost_parameters.setdefault("loss_function", "Logloss")
    if catboost_parameters["loss_function"] != "Logloss":
        raise ValueError("Conditional severity requires binary CatBoost Logloss")
    disruption = make_pipeline(
        _representation(False, max_dense_bytes),
        make_classifier("lightgbm", lightgbm_parameters, classifier_seed=seed),
    )
    severity = make_pipeline(
        _representation(True, max_dense_bytes),
        make_classifier("catboost", catboost_parameters, classifier_seed=seed),
    )
    return _fit_model(HierarchicalDelayClassifier(disruption, severity), train, calibration, decision)
