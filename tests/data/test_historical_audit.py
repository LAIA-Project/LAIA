"""Natural-history audits retain exclusion and identity evidence."""
from datetime import datetime, timezone

import pytest

from laia_flights.data.historical_audit import audit_development_history
from laia_flights.features import load_config


def row(day="2022-01-03", number="1", **changes):
    item = {
        "FlightDate": day, "Reporting_Airline": "AA", "Flight_Number_Reporting_Airline": number,
        "Origin": "JFK", "Dest": "LAX", "CRSDepTime": "0800", "CRSElapsedTime": "180",
        "Cancelled": "0", "Diverted": "0", "ArrDelay": "0", "ArrTime": "0700", "DepDelay": "0",
        "ActualElapsedTime": "120",
    }
    item.update(changes)
    return item


def audit(rows):
    return audit_development_history(
        rows, config=load_config(),
        origin_timezones={"JFK": "America/New_York", "LAX": "America/Los_Angeles"},
        windows=[{"train_start": "2022-01-01", "train_end": "2022-02-01"}],
        fit_times=[datetime(2022, 1, 3, 15, tzinfo=timezone.utc),
                   datetime(2023, 1, 1, tzinfo=timezone.utc)],
    )


def test_counts_invalid_timing_and_duplicate_history_without_imputing():
    original = row()
    result = audit([
        original, dict(original), row(ArrDelay="70"), row(number="2", Cancelled="1"),
        row(number="3", ActualElapsedTime="0"), row(number="4", FlightDate="not-a-date"),
    ])
    counts = result["counts"]
    assert counts["rows"] == 6
    assert counts["valid_history_rows"] == 3
    assert counts["unique_history_identities"] == 1
    assert counts["duplicate_same_history"] == 1
    assert counts["duplicate_conflicting_history"] == 1
    assert counts["cancelled"] == 1
    assert counts["invalid_date"] == 1
    assert counts["invalid_history"] == 1
    assert result["invalid_history_reasons"]["Actual elapsed duration must be positive"] == 1
    assert counts["window_0_label_unavailable_at_fit"] == 3
    assert counts["final_available_at_fit"] == 3


def test_audit_withholds_validation_and_rejects_q4_before_outcome_access():
    class GuardedRow(dict):
        def __getitem__(self, key):
            if key != "FlightDate":
                raise AssertionError(f"Accessed withheld data: {key}")
            return super().__getitem__(key)

    assert audit([GuardedRow(row("2023-01-01"))])["counts"]["outside_training_dates"] == 1
    with pytest.raises(ValueError, match="exclude Q4"):
        audit([GuardedRow(row("2023-10-01"))])


def test_audit_reports_ambiguous_dst_and_missing_origin_zone():
    result = audit([
        row("2022-11-06", "1", CRSDepTime="0130"),
        row("2022-01-03", "2", Origin="ZZZ"),
    ])
    assert result["counts"]["invalid_history"] == 2
    assert result["invalid_history_reasons"]["Ambiguous departure requires valid scheduled arrival and duration"] == 1
    assert result["invalid_history_reasons"]["Missing timezone for origin ZZZ"] == 1


def test_audit_accepts_uniquely_resolved_ambiguous_departure():
    result = audit_development_history(
        [row("2022-11-06", Origin="LAS", Dest="IAH", CRSDepTime="0100",
             CRSArrTime="0453", CRSElapsedTime="173", ArrTime="0400")],
        config=load_config(), origin_timezones={"LAS": "America/Los_Angeles", "IAH": "America/Chicago"},
        windows=[], fit_times=[datetime(2023, 1, 1, tzinfo=timezone.utc)],
    )
    assert result["counts"]["valid_history_rows"] == 1
    assert result["counts"]["final_available_at_fit"] == 1
    assert result["invalid_history_reasons"] == {}


def test_audit_rejects_naive_fit_time():
    with pytest.raises(ValueError, match="timezone-aware"):
        audit_development_history([], config=load_config(), origin_timezones={}, windows=[],
                                  fit_times=[datetime(2023, 1, 1)])
