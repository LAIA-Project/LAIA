"""Deterministic, unfitted predictor component for synthetic CI validation."""
import numpy as np


class ValidationEstimator:
    """Produce predictable outputs without learning from data."""

    classes_ = np.asarray(("on_time", "moderate_delay", "severe_delay"))

    def predict(self, rows):
        return np.full(len(rows), "on_time")

    def predict_proba(self, rows):
        result = np.zeros((len(rows), len(self.classes_)), dtype=float)
        result[:, 0] = 1.0
        return result
