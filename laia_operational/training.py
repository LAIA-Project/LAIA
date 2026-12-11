"""Fit and evaluate one calibrated operational cascade locally."""
from laia_flights.models.hierarchical import CLASSES
from laia_flights.training.evaluation import evaluate, metric_scores
from laia_flights.training.execution import execution_context
from sklearn.metrics import accuracy_score
from scripts.training.hierarchical_single import fit_hierarchical


class _EvaluationAdapter:
    config = {"classes": list(CLASSES), "max_batch_size": 1000}
    supports_probabilities = True

    def __init__(self, predictor):
        self.predictor = predictor

    def predict(self, rows):
        return self.predictor.predict(rows)

    def predict_proba(self, rows):
        return self.predictor.predict_proba(rows)


def score(predictor, examples):
    examples = list(examples)
    if not examples:
        raise ValueError("Evaluation requires nonempty examples")
    rows = [item.features for item in examples]
    labels = [item.label for item in examples]
    metrics = evaluate(_EvaluationAdapter(predictor), rows, labels)
    if "accuracy" not in metrics["classification_report"]:
        metrics["classification_report"]["accuracy"] = float(accuracy_score(labels, predictor.predict(rows)))
    return {"metrics": metrics, "summary": metric_scores(metrics)}


def train_and_validate(partitions, *, seed=42, threads=1,
                       lightgbm_parameters=None, catboost_parameters=None):
    """Train one cascade on three periods and evaluate on the fourth."""
    partitions = tuple(list(items) for items in partitions)
    if len(partitions) != 4:
        raise ValueError("Expected train, calibration, decision and validation partitions")
    if type(threads) is not int or threads < 1:
        raise ValueError("A positive thread limit is required")
    plan = {"threads_per_worker": threads}
    devices = {name: {"device": "cpu"} for name in ("lightgbm", "catboost")}
    with execution_context(plan, devices):
        predictor = fit_hierarchical(
            *partitions, seed=seed, lightgbm_parameters=lightgbm_parameters,
            catboost_parameters=catboost_parameters,
        )
    validation = partitions[3]
    return predictor, {**score(predictor, validation), "decision_multipliers": predictor.multipliers.tolist()}
