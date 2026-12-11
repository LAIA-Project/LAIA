from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget
from laia_flights.features.historical_rates import Flight
from laia_operational.availability import PredictionContext, ReceivedOutcome
from laia_operational.priors import OperationalArrival, OperationalTarget, arrival_prior_features


UTC = timezone.utc
RECEIPT = datetime(2026, 12, 10, tzinfo=UTC)


def flight(identity, day, hour=8):
    return Flight(identity, "JFK", "LAX", datetime(2024, 1, day, hour, tzinfo=UTC), 180)


def target(identity="target", day=8, mode="live", receipt=RECEIPT):
    item = flight(identity, day)
    return OperationalTarget(
        PredictionContext(mode, identity, item.day, receipt, item.scheduled_at),
        PriorTarget(item, "AA"),
    )


def arrival(identity="prior", day=7, mode="live", receipt=RECEIPT - timedelta(seconds=1),
            arrival_time=None, delay=70):
    item = flight(identity, day)
    occurred = arrival_time or item.scheduled_at + timedelta(hours=2)
    return OperationalArrival(
        ReceivedOutcome(mode, identity, item.day, receipt, occurred),
        ArrivalObservation(item, "AA", occurred, occurred, delay),
    )


def test_prior_uses_receipt_clock_without_comparing_it_to_historical_flight_time():
    features = arrival_prior_features([target()], [arrival()])[0]
    assert features["prior_route_severe_delay"] == 1
    assert features["prior_route_moderate_delay"] == 0


def test_prior_day_arrival_within_two_hours_of_departure_is_not_automatically_excluded():
    event = arrival(arrival_time=datetime(2024, 1, 8, 7, tzinfo=UTC))
    assert arrival_prior_features([target()], [event])[0]["prior_route_severe_delay"] == 1


@pytest.mark.parametrize("event", [
    arrival(mode="sandbox"),
    arrival(receipt=RECEIPT),
    arrival(day=8),
    arrival(day=9),
    arrival(arrival_time=datetime(2024, 1, 8, 8, tzinfo=UTC)),
    arrival(identity="target"),
])
def test_ineligible_arrivals_do_not_contribute(event):
    # A self-identity with a different schedule is a conflict, not a prior.
    if event.outcome.identity == "target":
        with pytest.raises(ValueError, match="Conflicting flight identity"):
            arrival_prior_features([target()], [event])
    else:
        assert arrival_prior_features([target()], [event])[0]["prior_route_severe_delay"] is None


def test_each_batch_uses_its_own_receipt_and_mode():
    earlier = target("first", receipt=RECEIPT - timedelta(seconds=2))
    later = target("second")
    sandbox = target("third", mode="sandbox")
    values = arrival_prior_features([earlier, later, sandbox], [arrival()])
    assert [row["prior_route_severe_delay"] for row in values] == [None, 1, None]


def test_context_must_match_the_flight():
    item = flight("actual", 8)
    with pytest.raises(ValueError, match="conflicts"):
        OperationalTarget(
            PredictionContext("live", "other", item.day, RECEIPT, item.scheduled_at),
            PriorTarget(item, "AA"),
        )


def test_event_availability_is_not_silently_discarded():
    event = arrival()
    observed = event.arrival
    with pytest.raises(ValueError, match="separate server clock"):
        OperationalArrival(
            event.outcome,
            ArrivalObservation(observed.flight, observed.carrier, observed.arrived_at,
                               observed.arrived_at + timedelta(minutes=1), observed.arrival_delay),
        )
