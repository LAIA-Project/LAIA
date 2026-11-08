"""Legacy fitted-class paths; new code uses contextual model modules."""
from laia_flights.models.registry import (
    DenseInput as DenseInput,
    MinimumDistanceCentroid as MinimumDistanceCentroid,
    MahalanobisCentroid as MahalanobisCentroid,
    FisherLDA as FisherLDA,
    XGBoostClassifier as XGBoostClassifier,
    LightGBMClassifier as LightGBMClassifier,
)
