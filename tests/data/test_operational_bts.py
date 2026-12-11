import hashlib
from datetime import date

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_operational.bts import prepare_bts_row


def row():
    return {
        "FlightDate": "2022-01-03", "Reporting_Airline": "AA",
        "Flight_Number_Reporting_Airline": "1", "Origin": "JFK", "Dest": "LAX",
        "CRSDepTime": "0800", "CRSArrTime": "1100", "CRSElapsedTime": "180",
        "Distance": "1000", "ArrDelay": "70", "Cancelled": "0", "Diverted": "0",
        "DepDelay": "0", "ActualElapsedTime": "120", "ArrTime": "0700",
    }


def prepare(raw, tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    return prepare_bts_row(raw, load_config(), zones,
                           history_start=date(2022, 1, 1), history_end=date(2023, 10, 1))


def test_eligible_row_builds_shared_operational_history(tmp_path):
    prepared = prepare(row(), tmp_path)
    assert prepared.exclusion is None
    assert prepared.schedule == prepared.history.target.flight
    assert prepared.history.arrival.label == "severe_delay"
    assert prepared.history.base_features


def test_cancelled_flight_remains_a_schedule_but_not_history(tmp_path):
    raw = row()
    raw["Cancelled"] = "1"
    prepared = prepare(raw, tmp_path)
    assert prepared.schedule is not None
    assert prepared.history is None
    assert prepared.exclusion == "outcome_cancelled"


def test_local_replay_rejects_q4(tmp_path):
    raw = row()
    raw["FlightDate"] = "2023-10-01"
    with pytest.raises(ValueError, match="outside the permitted history interval"):
        prepare(raw, tmp_path)
