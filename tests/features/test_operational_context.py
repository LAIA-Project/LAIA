from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import PriorTarget
from laia_flights.features.historical_rates import Flight
from laia_operational.availability import PredictionContext, ReceivedOutcome
from laia_operational.context import OperationalDeparture, request_context_features
from laia_operational.priors import OperationalTarget


UTC = timezone.utc
RECEIPT = datetime(2026, 12, 10, tzinfo=UTC)


def scheduled(identity, instant, origin="JFK", destination="LAX"):
    return Flight(identity, origin, destination, instant, 180)


def target(flight, mode="live", receipt=RECEIPT):
    return OperationalTarget(
        PredictionContext(mode, flight.identity, flight.day, receipt, flight.scheduled_at),
        PriorTarget(flight, "AA"),
    )


def event(flight, delay, *, receipt=RECEIPT - timedelta(seconds=1), mode="live"):
    occurred = flight.scheduled_at + timedelta(minutes=delay)
    return OperationalDeparture(
        ReceivedOutcome(mode, flight.identity, flight.day, receipt, None),
        DepartureObservation(flight, occurred, occurred, delay),
    )


def test_request_schedule_counts_use_half_open_windows():
    base = datetime(2024, 1, 8, 8, tzinfo=UTC)
    flights = [scheduled("target", base), scheduled("lower", base - timedelta(hours=1)),
               scheduled("upper", base + timedelta(hours=1))]
    result = request_context_features([target(flights[0])], flights, [])[0]
    assert result["origin_scheduled_departures"] == 2
    assert result["destination_scheduled_arrivals"] == 2
    assert result["origin_departure_delay_mean_2h"] is None


def test_departure_mean_uses_only_previous_date_received_before_request():
    base = datetime(2024, 1, 8, 0, 30, tzinfo=UTC)
    flight = scheduled("target", base)
    prior = scheduled("prior", base - timedelta(hours=1))
    same = scheduled("same", base - timedelta(minutes=15))
    events = [event(prior, 10), event(prior, 20, mode="sandbox"),
              event(prior, 15, receipt=RECEIPT), event(same, 5)]
    result = request_context_features([target(flight)], [flight], events)[0]
    assert result["origin_departure_delay_mean_2h"] == 10


def test_rejects_mixed_requests_and_duplicate_schedules():
    flight = scheduled("target", datetime(2024, 1, 8, 8, tzinfo=UTC))
    with pytest.raises(ValueError, match="one mode"):
        request_context_features([target(flight), target(flight, mode="sandbox")], [flight], [])
    with pytest.raises(ValueError, match="unique"):
        request_context_features([target(flight)], [flight, flight], [])
