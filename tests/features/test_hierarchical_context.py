from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.hierarchical_context import (
    DepartureObservation,
    ScheduleObservation,
    schedule_context_features,
)
from laia_flights.features.hierarchical_priors import PriorTarget
from laia_flights.features.hierarchical_research import build_research_features
from laia_flights.features.historical_rates import Flight


UTC = timezone.utc


def make_flight(identity, origin, destination, hour, minute=0, duration=300):
    return Flight(identity, origin, destination, datetime(2022, 7, 4, hour, minute, tzinfo=UTC), duration)


def test_context_uses_simulated_asof_schedules_and_received_departures():
    target = PriorTarget(make_flight("target", "JFK", "LAX", 12), "AA")
    cutoff = target.cutoff
    schedules = [
        target.flight,
        make_flight("origin_departure", "JFK", "SFO", 12, 30),
        make_flight("origin_arrival", "BOS", "JFK", 6, duration=360),
        make_flight("destination_departure", "LAX", "SFO", 17, 30),
        make_flight("destination_arrival", "SFO", "LAX", 13, duration=240),
        make_flight("prior", "JFK", "LAX", 9),
        make_flight("unavailable", "JFK", "ORD", 12, 45),
    ]
    snapshots = [
        ScheduleObservation(item, cutoff if item.identity == "unavailable" else cutoff - timedelta(days=1))
        for item in schedules
    ]
    prior = schedules[-2]
    departures = [DepartureObservation(
        prior, datetime(2022, 7, 4, 9, 15, tzinfo=UTC),
        datetime(2022, 7, 4, 9, 20, tzinfo=UTC), 15,
    )]
    result = schedule_context_features(
        [target], snapshots, departures, source="simulated_bts_final_schedule",
    )[0]
    assert result["origin_scheduled_departures"] == 2
    assert result["origin_scheduled_arrivals"] == 1
    assert result["destination_scheduled_departures"] == 1
    assert result["destination_scheduled_arrivals"] == 2
    assert result["origin_departure_delay_mean_2h"] == 15
    assert result["departure_minute_sin"] == pytest.approx(0)
    assert result["departure_minute_cos"] == pytest.approx(-1)
    assert result["days_to_us_federal_holiday"] == 0


def test_context_rejects_unavailable_target_and_contradictory_departure():
    target = PriorTarget(make_flight("target", "JFK", "LAX", 12), "AA")
    with pytest.raises(ValueError, match="unavailable"):
        schedule_context_features(
            [target], [ScheduleObservation(target.flight, target.cutoff)], [],
            source="simulated_bts_final_schedule",
        )
    with pytest.raises(ValueError, match="conflicts"):
        DepartureObservation(
            target.flight, target.flight.scheduled_at,
            target.flight.scheduled_at, 15,
        )


def test_reduced_feature_block_keeps_missing_priors_and_declares_16_values():
    target = PriorTarget(make_flight("target", "JFK", "LAX", 12), "AA")
    values = build_research_features(
        [target], [ScheduleObservation(target.flight, target.cutoff - timedelta(days=1))],
        [], [], schedule_source="simulated_bts_final_schedule",
    )[0]
    assert len(values) == 16
    assert values["prior_route_severe_delay"] is None
    assert values["origin_arrival_delay_volatility_14d"] is None
    assert values["origin_departure_delay_mean_2h"] is None


def test_departure_receipt_at_cutoff_is_not_visible():
    target = PriorTarget(make_flight("target", "JFK", "LAX", 12), "AA")
    previous = make_flight("previous", "JFK", "LAX", 9)
    schedules = [
        ScheduleObservation(item, target.cutoff - timedelta(days=1))
        for item in (target.flight, previous)
    ]
    departed = datetime(2022, 7, 4, 9, 15, tzinfo=UTC)
    observation = DepartureObservation(previous, departed, target.cutoff, 15)
    result = schedule_context_features(
        [target], schedules, [observation], source="simulated_bts_final_schedule",
    )[0]
    assert result["origin_departure_delay_mean_2h"] is None
