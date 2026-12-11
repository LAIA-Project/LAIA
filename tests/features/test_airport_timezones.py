"""Pinned airport mapping and development-only origin coverage."""
from datetime import date
import hashlib

import pytest

from laia_flights.data.airport_timezones import audit_origin_coverage, load_airport_timezones
from laia_flights.data.historical_rates import prepare_history_row
from laia_flights.features import load_config


def source(tmp_path, content):
    path = tmp_path / "airports.csv"
    data = content.encode()
    path.write_bytes(data)
    return path, hashlib.sha256(data).hexdigest()


def test_loads_verified_mapping_without_empty_iata_entries(tmp_path):
    path, digest = source(tmp_path, "iata,tz\nJFK,America/New_York\n,America/Chicago\n")
    result = load_airport_timezones(path, expected_sha256=digest)
    assert result.sha256 == digest
    assert dict(result.zones) == {"JFK": "America/New_York"}
    with pytest.raises(TypeError):
        result.zones["JFK"] = "UTC"
    with pytest.raises(ValueError, match="SHA-256"):
        load_airport_timezones(path, expected_sha256="0" * 64)


def test_loaded_mapping_can_resolve_historical_arrival(tmp_path):
    path, digest = source(tmp_path, "iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n")
    zones = load_airport_timezones(path, expected_sha256=digest)
    row = {
        "FlightDate": "2022-01-03", "Reporting_Airline": "AA",
        "Flight_Number_Reporting_Airline": "123", "Origin": "JFK", "Dest": "LAX",
        "CRSDepTime": "2330", "CRSElapsedTime": "180", "Cancelled": "0", "Diverted": "0",
        "ArrDelay": "60", "DepDelay": "30", "ActualElapsedTime": "120", "ArrTime": "2300",
    }
    result = prepare_history_row(row, config=load_config(), origin_timezones=zones.zones,
                                 history_start=date(2022, 1, 1), history_end=date(2023, 10, 1))
    assert result.available_at.isoformat() == "2022-01-04T07:00:00+00:00"


@pytest.mark.parametrize(("content", "message"), [
    ("iata,tz\nJFK,America/New_York\nJFK,America/New_York\n", "Duplicate IATA"),
    ("iata,tz\nJFK,invalid/zone\n", "Invalid timezone"),
    ("iata,tz\nJFK,\n", "timezone"),
    ("iata,tz\n123,UTC\n", "IATA"),
    ("iata,tz\nJFK\n", "Malformed"),
    ("iata,tz\nJFK,UTC,extra\n", "Malformed"),
    ("iata,iata,tz\nJFK,JFK,UTC\n", "duplicate columns"),
])
def test_rejects_bad_source_rows(tmp_path, content, message):
    path, digest = source(tmp_path, content)
    with pytest.raises(ValueError, match=message):
        load_airport_timezones(path, expected_sha256=digest)


def test_audit_counts_origin_coverage_and_never_reads_protected_fields():
    class GuardedRow(dict):
        def __getitem__(self, key):
            if key not in {"FlightDate", "Origin"}:
                raise AssertionError(f"Outcome accessed: {key}")
            if self.get("FlightDate") == "2023-10-01" and key != "FlightDate":
                raise AssertionError("Protected row accessed")
            return super().__getitem__(key)

    rows = [
        GuardedRow(FlightDate="2022-01-01", Origin="JFK", ArrDelay="60"),
        GuardedRow(FlightDate="2022-01-02", Origin="ZZZ"),
        GuardedRow(FlightDate="2022-01-03", Origin="??"),
        GuardedRow(FlightDate="2023-10-01", Origin="JFK"),
        GuardedRow(FlightDate="bad", Origin="JFK"),
    ]
    result = audit_origin_coverage(rows, zones={"JFK": "America/New_York"},
                                   start=date(2022, 1, 1), end=date(2023, 10, 1),
                                   config=load_config())
    assert (result.total_rows, result.development_rows, result.outside_rows,
            result.invalid_date_rows, result.invalid_origin_rows, result.mapped_rows) == (5, 3, 1, 1, 1, 1)
    assert dict(result.unmapped_origins) == {"ZZZ": 1}
    assert result.mapped_origins == ("JFK",)
    with pytest.raises(ValueError, match="development"):
        audit_origin_coverage([], zones={}, start=date(2022, 1, 1), end=date(2024, 1, 1),
                              config=load_config())
