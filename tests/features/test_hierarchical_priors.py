from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.hierarchical_priors import (
    ArrivalObservation,
    PriorTarget,
    rolling_prior_features,
)
from laia_flights.features.historical_rates import Flight


UTC = timezone.utc


def flight(identity, scheduled, origin="JFK", destination="LAX"):
    return Flight(identity, origin, destination, scheduled, 300)


def test_priors_apply_availability_and_windows_without_future_labels():
    departure = datetime(2022, 4, 1, 12, tzinfo=UTC)
    target = PriorTarget(flight("target", departure), "AA")
    cutoff = target.cutoff
    old = ArrivalObservation(
        flight("old", departure - timedelta(days=2)), "AA",
        cutoff - timedelta(days=1), cutoff - timedelta(days=1), 75,
    )
    recent = ArrivalObservation(
        flight("recent", departure - timedelta(days=1)), "BB",
        cutoff - timedelta(hours=1), cutoff - timedelta(minutes=30), 20,
    )
    at_cutoff = ArrivalObservation(
        flight("late", departure - timedelta(days=1)), "AA",
        cutoff - timedelta(minutes=1), cutoff, 5,
    )
    outside = ArrivalObservation(
        flight("outside", departure - timedelta(days=31)), "AA",
        cutoff - timedelta(days=30, seconds=1), cutoff - timedelta(days=30, seconds=1), 5,
    )
    result = rolling_prior_features([target], [old, recent, at_cutoff, outside])[0]
    assert result["prior_route_moderate_delay"] == pytest.approx(0.5)
    assert result["prior_route_severe_delay"] == pytest.approx(0.5)
    assert result["prior_carrier_origin_severe_delay"] == pytest.approx(6 / 11)
    assert result["origin_hour_severe_rate_30d"] == pytest.approx(0.5)
    assert result["origin_arrival_delay_volatility_14d"] == pytest.approx(27.5)


def test_priors_exclude_own_outcome_and_keep_empty_history_missing():
    scheduled = datetime(2022, 4, 1, 12, tzinfo=UTC)
    target = PriorTarget(flight("target", scheduled), "AA")
    own = ArrivalObservation(
        target.flight, target.carrier,
        target.cutoff - timedelta(hours=1), target.cutoff - timedelta(minutes=1), 70,
    )
    result = rolling_prior_features([target], [own])[0]
    assert all(value is None for value in result.values())


def test_priors_reject_conflicting_identity_and_early_availability():
    scheduled = datetime(2022, 4, 1, 12, tzinfo=UTC)
    target = PriorTarget(flight("same", scheduled), "AA")
    with pytest.raises(ValueError, match="before arrival"):
        ArrivalObservation(target.flight, "AA", scheduled, scheduled - timedelta(seconds=1), 5)
    observation = ArrivalObservation(target.flight, "BB", scheduled, scheduled, 5)
    with pytest.raises(ValueError, match="Conflicting flight identity"):
        rolling_prior_features([target], [observation])
