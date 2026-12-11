import hashlib
import io
import json
import sqlite3
from datetime import date

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.features.historical_rates import NaturalHistoryStore
from laia_operational.bts import prepare_bts_row
from scripts.training import prepare_operational_features as prepare
from scripts.training import recover_operational_replay as recovery


def row(day, number, delay="0", cancelled="0"):
    return {
        "FlightDate": f"2022-01-{day:02d}", "Reporting_Airline": "AA",
        "Flight_Number_Reporting_Airline": str(number), "Origin": "JFK", "Dest": "LAX",
        "CRSDepTime": "0800", "CRSArrTime": "1100", "CRSElapsedTime": "180",
        "Distance": "1000", "ArrDelay": delay, "Cancelled": cancelled, "Diverted": "0",
        "DepDelay": "0", "ActualElapsedTime": "120", "ArrTime": "0700",
    }


def fixture(tmp_path, monkeypatch):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    config = load_config()
    monkeypatch.setattr(prepare, "START", date(2022, 1, 1))
    monkeypatch.setattr(prepare, "END", date(2022, 1, 4))
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE flights (identity TEXT, raw TEXT, scheduled_departure INTEGER)")
    entries = [row(1, 1, "70"), row(3, 2), row(3, 3, cancelled="1")]
    identities = []
    for raw in entries:
        item = prepare_bts_row(raw, config, zones, history_start=prepare.START, history_end=prepare.END)
        flight = item.schedule
        identities.append(flight.identity)
        db.execute("INSERT INTO flights VALUES (?, ?, ?)",
                   (flight.identity, json.dumps(raw), NaturalHistoryStore._us(flight.scheduled_at)))
    return db, config, zones, identities


def test_materialize_uses_history_and_all_request_schedules(tmp_path, monkeypatch):
    db, config, zones, identities = fixture(tmp_path, monkeypatch)
    streams = [io.StringIO() for _ in range(4)]
    counts = prepare.materialize(db, config, zones, {identities[1]: 3}, streams,
                                 max_source_rows=10, max_history_rows=10)
    data = json.loads(streams[3].getvalue())
    assert data[0] == identities[1]
    assert data[4]["prior_route_severe_delay"] == 1
    assert data[4]["origin_scheduled_departures"] == 2
    assert counts["outcome_cancelled"] == 1
    db.close()


def test_materialize_fails_when_row_budget_is_exceeded(tmp_path, monkeypatch):
    db, config, zones, identities = fixture(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="source-row limit"):
        prepare.materialize(db, config, zones, {identities[1]: 3}, [io.StringIO() for _ in range(4)],
                            max_source_rows=1, max_history_rows=10)
    db.close()


def test_coverage_scenarios_keep_the_same_validation_targets(tmp_path, monkeypatch):
    db, config, zones, identities = fixture(tmp_path, monkeypatch)
    streams = [io.StringIO() for _ in range(4)]
    coverage = {n: io.StringIO() for n in (10, 50, 100)}
    counts = prepare.materialize(
        db, config, zones, {identities[1]: 3}, streams,
        max_source_rows=10, max_history_rows=10,
        coverage_streams=coverage, coverage_days={date(2022, 1, 3)},
    )
    assert [counts[f"coverage_{n}"] for n in (10, 50, 100)] == [1, 1, 1]
    assert [json.loads(coverage[n].getvalue())[0] for n in (10, 50, 100)] == [identities[1]] * 3
    assert json.loads(coverage[100].getvalue()) == json.loads(streams[3].getvalue())
    db.close()


def test_recovery_matches_replay_with_late_history_and_missing_suffix(tmp_path, monkeypatch):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    zones_path = tmp_path / "airports.csv"
    zones_path.write_bytes(source)
    zones = load_airport_timezones(zones_path, expected_sha256=hashlib.sha256(source).hexdigest())
    config = load_config()
    monkeypatch.setattr(prepare, "START", date(2022, 1, 1))
    monkeypatch.setattr(prepare, "END", date(2022, 2, 12))
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE flights (identity TEXT, raw TEXT, scheduled_departure INTEGER, actual_arrival INTEGER)")
    late = row(1, 1, "70")
    late["DepDelay"] = "50000"
    late["ArrTime"] = "0020"
    first, second = row(1, 2), row(1, 3)
    first["FlightDate"] = second["FlightDate"] = "2022-02-10"
    membership = {}
    for raw in (late, first, second):
        item = prepare_bts_row(raw, config, zones, history_start=prepare.START, history_end=prepare.END)
        assert item.history is not None
        flight = item.schedule
        db.execute("INSERT INTO flights VALUES (?, ?, ?, ?)",
                   (flight.identity, json.dumps(raw), NaturalHistoryStore._us(flight.scheduled_at),
                    NaturalHistoryStore._us(item.history.arrival.arrived_at)))
        if raw is not late:
            membership[flight.identity] = 3
    streams = [io.StringIO() for _ in range(4)]
    coverage = {n: io.StringIO() for n in recovery.PERCENTS}
    prepare.materialize(db, config, zones, membership, streams,
                        max_source_rows=10, max_history_rows=10,
                        coverage_streams=coverage, coverage_days={date(2022, 2, 10)})
    original = [stream.getvalue().splitlines() for stream in streams]
    original += [coverage[n].getvalue().splitlines() for n in recovery.PERCENTS]
    for index, name in enumerate(
        [f"partition-{n}.jsonl" for n in range(4)] + [f"coverage-{n}.jsonl" for n in recovery.PERCENTS]
    ):
        lines = original[index][:-1] if original[index] else []
        (tmp_path / name).write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    history = recovery._history_at(db, date(2022, 2, 10), config, zones, 10)
    assert len(history) == 1
    rebuilt, checked = recovery.recover(db, config, zones, membership, tmp_path,
                                        max_source_rows=10, max_history_rows=10,
                                        coverage_days={date(2022, 2, 10)})
    assert rebuilt == [[json.loads(line) for line in group] for group in original]
    assert checked == {"3": 1, "4": 1, "5": 1, "6": 1}
    db.close()


def test_recovery_rejects_truncated_partial_record(tmp_path):
    path = tmp_path / "partial.jsonl"
    path.write_text('["incomplete"', encoding="utf-8")
    with pytest.raises(ValueError, match="Incomplete trailing record"):
        recovery._read_partial(path, {"incomplete"})
