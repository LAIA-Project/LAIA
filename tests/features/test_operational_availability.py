from datetime import date, datetime, timedelta, timezone

import pytest

from laia_operational.availability import PredictionContext, ReceivedOutcome, outcome_exclusion


def test_received_prior_day_outcome_is_available_for_historical_replay():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    target = PredictionContext(
        "live", "target", date(2024, 1, 8), now,
        datetime(2024, 1, 8, 15, tzinfo=timezone.utc),
    )
    prior = ReceivedOutcome(
        "live", "prior", date(2024, 1, 7), now - timedelta(seconds=1),
        datetime(2024, 1, 7, 23, tzinfo=timezone.utc),
    )
    assert outcome_exclusion(target, prior) is None


@pytest.mark.parametrize(
    ("mode", "identity", "flight_date", "receipt_offset", "arrival", "reason"),
    [
        ("sandbox", "prior", 7, -1, 7, "different_mode"),
        ("live", "target", 7, -1, 7, "target_flight"),
        ("live", "prior", 7, 0, 7, "not_yet_received"),
        ("live", "prior", 8, -1, 7, "same_or_future_flight_date"),
        ("live", "prior", 9, -1, 7, "same_or_future_flight_date"),
        ("live", "prior", 7, -1, None, "unverifiable_event_time"),
        ("live", "prior", 7, -1, 8, "arrival_not_before_departure"),
        ("live", "prior", 7, -1, 9, "arrival_not_before_departure"),
    ],
)
def test_unavailable_outcomes_are_excluded(mode, identity, flight_date, receipt_offset, arrival, reason):
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    target = PredictionContext("live", "target", date(2024, 1, 8), now,
                               datetime(2024, 1, 8, tzinfo=timezone.utc))
    event_time = None if arrival is None else datetime(2024, 1, arrival, tzinfo=timezone.utc)
    event = ReceivedOutcome(mode, identity, date(2024, 1, flight_date),
                            now + timedelta(seconds=receipt_offset), event_time)
    assert outcome_exclusion(target, event) == reason


def test_unknown_departure_time_does_not_use_outcome():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    target = PredictionContext("live", "target", date(2024, 1, 8), now, None)
    event = ReceivedOutcome("live", "prior", date(2024, 1, 7), now - timedelta(seconds=1),
                            datetime(2024, 1, 7, tzinfo=timezone.utc))
    assert outcome_exclusion(target, event) == "unverifiable_event_time"
