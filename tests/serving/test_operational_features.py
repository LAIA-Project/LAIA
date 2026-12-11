import hashlib
from datetime import date, datetime, timedelta, timezone

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.data.historical_rates import _scheduled_flight
from laia_flights.features import extract_rows, load_config
from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget
from laia_operational.ingestion import received_events
from laia_operational.ledger import OperationalLedger
from laia_operational.replay import ReplayFlight, replay_day
from laia_operational.serving import build_request_features


UTC = timezone.utc


@pytest.fixture
def context(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    return (
        load_config(),
        load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest()),
        OperationalLedger(tmp_path / "ledger.sqlite"),
    )


def flight(day, number=1, **overrides):
    return {
        "FL_DATE": day, "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": number,
        "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
        "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000,
        **overrides,
    }


def test_serving_and_replay_produce_identical_features(context):
    config, zones, ledger = context
    before = flight("2024-01-07")
    current = flight("2024-01-09", 2)
    callback = datetime(2024, 1, 8, 12, tzinfo=UTC)
    receipt = datetime(2024, 1, 9, 0, 0, 0, 1, tzinfo=UTC)
    ledger.record_request("live", "previous", [before], ["on_time"], callback - timedelta(hours=1))
    ledger.record_outcomes("live", "previous", ["severe_delay"], [{
        "DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": 70,
    }], callback)
    actual, counts = build_request_features([current], "live", receipt, config, zones, ledger,
                                             max_history_rows=10)
    history_rows = ledger.received_history("live", date(2024, 1, 9), receipt, max_rows=10)
    arrivals, departures, _ = received_events(history_rows, "live", config, zones)
    previous = ReplayFlight(PriorTarget(arrivals[0].arrival.flight, "AA"), None,
                            arrivals[0].arrival, departures[0].departure)
    scheduled = _scheduled_flight(current, date(2024, 1, 9), zones.zones, config)
    arrived = scheduled.scheduled_at + timedelta(hours=3)
    target = ReplayFlight(PriorTarget(scheduled, "AA"), extract_rows([current], config)[0],
                          ArrivalObservation(scheduled, "AA", arrived, arrived, 0), None)
    expected = replay_day([target], [previous], day_schedules=[scheduled])[0].features
    assert actual == [expected]
    assert counts == {"history_usable": 1, "resolved_schedules": 1}
    assert actual[0]["prior_route_severe_delay"] == 1


def test_missing_unknown_and_duplicate_flights_preserve_positions(context):
    config, zones, ledger = context
    rows = [
        flight("2024-01-09", 1, DISTANCE=None),
        flight("2024-01-09", 2, ORIGIN="ZZZ", TAIL_NUM=None, extra="ignored"),
        flight("2024-01-09", 3, OP_CARRIER_FL_NUM=None),
        flight("2024-01-09", 1, DISTANCE=None),
    ]
    features, counts = build_request_features(
        rows, "sandbox", datetime(2026, 12, 10, tzinfo=UTC), config, zones, ledger, max_history_rows=10,
    )
    assert len(features) == 4 and features[0] == features[3]
    assert features[0]["distance"] is None
    assert features[1]["origin_scheduled_departures"] is None
    assert features[2]["prior_route_severe_delay"] is None
    assert counts == {"unknown_origin_timezone": 1, "missing_schedule_fields": 1, "resolved_schedules": 2}


def test_invalid_mode_and_history_overflow_fail_explicitly(context):
    config, zones, ledger = context
    now = datetime(2026, 12, 10, tzinfo=UTC)
    with pytest.raises(ValueError, match="live or sandbox"):
        build_request_features([flight("2024-01-09", OP_CARRIER_FL_NUM=None)],
                               "other", now, config, zones, ledger, max_history_rows=1)
    previous = [flight("2024-01-07", 1), flight("2024-01-07", 2)]
    ledger.record_request("live", "previous", previous, ["on_time"] * 2, now - timedelta(seconds=2))
    ledger.record_outcomes("live", "previous", ["on_time"] * 2, [{}, {}], now - timedelta(seconds=1))
    with pytest.raises(ValueError, match="exceeds"):
        build_request_features([flight("2024-01-09")], "live", now, config, zones, ledger, max_history_rows=1)
