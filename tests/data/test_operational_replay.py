from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget
from laia_flights.features.historical_rates import Flight
from laia_operational.replay import ReplayFlight, replay_day


UTC = timezone.utc


def row(identity, day, *, delay=0, arrival_offset=2):
    flight = Flight(identity, "JFK", "LAX", datetime(2023, 1, day, 8, tzinfo=UTC), 180)
    arrived = flight.scheduled_at + timedelta(hours=arrival_offset)
    return ReplayFlight(
        PriorTarget(flight, "AA"), {"distance": 1000},
        ArrivalObservation(flight, "AA", arrived, arrived, delay),
        DepartureObservation(flight, flight.scheduled_at, flight.scheduled_at, 0),
    )


def test_replay_releases_prior_day_callbacks_but_not_current_outcomes():
    history = [row("prior", 7, delay=70)]
    records = [row("one", 9), row("two", 9, delay=20)]
    examples = replay_day(records, history, day_schedules=[item.target.flight for item in records], batch_size=1)
    assert [item.features["prior_route_severe_delay"] for item in examples] == [1, 1]
    assert all(item.features["origin_scheduled_departures"] == 1 for item in examples)
    assert examples[0].label_available_at == datetime(2023, 1, 10, 12, tzinfo=UTC)


def test_prior_day_is_not_released_before_global_date_boundary():
    current = row("target", 8)
    example = replay_day([current], [row("prior", 7, delay=70)],
                         day_schedules=[current.target.flight])[0]
    assert example.features["prior_route_severe_delay"] is None


def test_replay_delays_late_arrival_callback_and_rejects_future_history():
    late = row("late", 7, delay=70, arrival_offset=20)
    current = row("target", 8)
    example = replay_day([current], [late], day_schedules=[current.target.flight])[0]
    assert example.features["prior_route_severe_delay"] is None
    following = row("next", 9)
    assert replay_day([following], [late], day_schedules=[following.target.flight])[0].features[
        "prior_route_severe_delay"
    ] == 1
    with pytest.raises(ValueError, match="precede"):
        replay_day([current], [row("future", 8)], day_schedules=[current.target.flight])


def test_replay_rejects_duplicate_source_and_feature_collisions():
    item = row("same", 7)
    current = row("same", 8)
    with pytest.raises(ValueError, match="duplicate"):
        replay_day([current], [item], day_schedules=[current.target.flight])
    item.base_features["prior_route_severe_delay"] = 1
    with pytest.raises(ValueError, match="collide"):
        replay_day([item], [], day_schedules=[item.target.flight])


def test_request_schedules_include_flights_without_eligible_outcomes():
    item = row("target", 8)
    other = row("unlabelled", 8).target.flight
    example = replay_day([item], [], day_schedules=[item.target.flight, other])[0]
    assert example.features["origin_scheduled_departures"] == 2
