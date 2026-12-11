import hashlib
from datetime import date, datetime, timedelta, timezone

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_operational.ingestion import received_events
from laia_operational.ledger import OperationalLedger
from scripts.deployment.operational_event_cache_prototype import EventDecoderCache


def fixture(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    return zones, load_config()


def test_received_callbacks_reconstruct_usable_events_and_count_missing_outcomes(tmp_path):
    zones, config = fixture(tmp_path)
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    ledger = OperationalLedger(tmp_path / "ledger.sqlite")
    instance = {"FL_DATE": "2024-01-07", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
                "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}
    ledger.record_request("live", "a", [instance, {**instance, "OP_CARRIER_FL_NUM": 2}],
                          ["on_time", "on_time"], now - timedelta(seconds=2))
    ledger.record_outcomes("live", "a", ["on_time", "on_time"], [
        {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": -10},
        {"DEP_DELAY": None, "ARR_DELAY": None},
    ], now - timedelta(seconds=1))
    rows = ledger.received_history("live", date(2024, 1, 8), now, max_rows=10)
    arrivals, departures, counts = received_events(rows, "live", config, zones)
    assert counts == {"usable": 1, "missing_outcome_fields": 1}
    assert arrivals[0].arrival.arrival_delay == -10
    assert departures[0].departure.departure_delay == 0


def test_repeated_flight_is_deduplicated_and_conflicts_are_rejected(tmp_path):
    zones, config = fixture(tmp_path)
    record = {
        "instance": {"FL_DATE": "2024-01-07", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
                     "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                     "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180},
        "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": -10},
        "label": "on_time", "received_at": "2026-12-10T00:00:00.000000Z",
    }
    arrivals, _, counts = received_events([record, record], "sandbox", config, zones)
    assert len(arrivals) == 1 and counts["duplicate_flight"] == 1
    changed = {**record, "outcome": {**record["outcome"], "ARR_DELAY": -5}}
    with pytest.raises(ValueError, match="Conflicting"):
        received_events([record, changed], "sandbox", config, zones)


def test_event_cache_preserves_decoding_duplicates_and_invalidations(tmp_path, monkeypatch):
    zones, config = fixture(tmp_path)
    record = {
        "instance": {"FL_DATE": "2024-01-07", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
                     "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                     "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180},
        "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": -10},
        "label": "on_time", "received_at": "2026-12-10T00:00:00.000000Z",
    }
    missing = {**record, "instance": {**record["instance"], "OP_CARRIER_FL_NUM": 2},
               "outcome": {"DEP_DELAY": None}}
    rows = [record, record, missing]
    expected = received_events(rows, "live", config, zones)
    calls = []

    def decode_one(*args, **kwargs):
        calls.append(1)
        return received_events(*args, **kwargs)

    monkeypatch.setattr("scripts.deployment.operational_event_cache_prototype.received_events", decode_one)
    cache = EventDecoderCache(config=config, timezones=zones, max_entries=2)
    assert cache.decode(rows, "live") == expected
    assert cache.decode(rows, "live") == expected
    assert len(calls) == 2
    changed = {**record, "outcome": {**record["outcome"], "ARR_DELAY": -5}}
    with pytest.raises(ValueError, match="Conflicting"):
        cache.decode([record, changed], "live")
    assert len(calls) == 3
    assert cache.decode([record], "sandbox") == received_events([record], "sandbox", config, zones)
    assert len(calls) == 4
    assert cache.decode([missing], "live") == received_events([missing], "live", config, zones)
    assert len(calls) == 5


def test_event_cache_retains_hits_during_an_over_capacity_scan(tmp_path, monkeypatch):
    zones, config = fixture(tmp_path)
    record = {
        "instance": {"FL_DATE": "2024-01-07", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
                     "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                     "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180},
        "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": -10},
        "label": "on_time", "received_at": "2026-12-10T00:00:00.000000Z",
    }
    rows = [{**record, "instance": {**record["instance"], "OP_CARRIER_FL_NUM": number}}
            for number in (1, 2, 3)]
    expected = received_events(rows, "live", config, zones)
    calls = []

    def decode_one(*args, **kwargs):
        calls.append(1)
        return received_events(*args, **kwargs)

    monkeypatch.setattr("scripts.deployment.operational_event_cache_prototype.received_events", decode_one)
    cache = EventDecoderCache(config=config, timezones=zones, max_entries=2)
    assert cache.decode(rows, "live") == expected
    assert len(calls) == 3
    assert cache.decode(rows, "live") == expected
    assert len(calls) == 4
    assert len(cache._entries) == 2
