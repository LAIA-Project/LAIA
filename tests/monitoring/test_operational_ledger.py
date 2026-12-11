import sqlite3
from datetime import date, datetime, timedelta, timezone

import pytest

from laia_operational.ledger import OperationalLedger


def test_request_and_callback_retries_preserve_positions_and_original_predictions(tmp_path):
    ledger = OperationalLedger(tmp_path / "ledger.sqlite")
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    rows = [{"FL_DATE": "2024-01-08", "ORIGIN": "JFK", "TAIL_NUM": None},
            {"FL_DATE": "2024-01-08", "ORIGIN": "LAX"}]
    original = ["on_time", "severe_delay"]
    assert ledger.record_request("live", "request", rows, original, now)["inserted"]
    retried = ledger.record_request("live", "request", rows, ["moderate_delay"] * 2, now)
    assert retried == {"inserted": False, "classifications": original}
    outcomes = [{"ARR_DELAY": -11.0, "DEP_DELAY": -5.0, "WEATHER_DELAY": None},
                {"ARR_DELAY": 88.0, "DEP_DELAY": 97.0}]
    assert ledger.record_outcomes("live", "request", original, outcomes, now) == {
        "inserted": 2, "duplicates": 0,
    }
    assert ledger.record_outcomes("live", "request", original, outcomes, now + timedelta(hours=1)) == {
        "inserted": 0, "duplicates": 2,
    }
    with sqlite3.connect(ledger.path) as db:
        rows = db.execute(
            "SELECT p.position, p.features, o.outcome, o.received_at FROM predictions p "
            "JOIN outcomes o USING (mode, source_id, position) ORDER BY p.position"
        ).fetchall()
    assert [row[0] for row in rows] == [0, 1]
    assert "TAIL_NUM" not in rows[0][1]
    assert "WEATHER_DELAY" not in rows[0][2]
    assert rows[0][3] == "2026-12-10T00:00:00.000000Z"


def test_conflicting_callbacks_are_atomic_and_modes_are_isolated(tmp_path):
    ledger = OperationalLedger(tmp_path / "ledger.sqlite")
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    rows = [{"FL_DATE": "2024-01-08"}, {"FL_DATE": "2024-01-09"}]
    ledger.record_request("live", "same-id", rows, ["on_time"] * 2, now)
    ledger.record_request("sandbox", "same-id", rows, ["severe_delay"] * 2, now)
    ledger.record_outcomes("live", "same-id", ["on_time"] * 2, [{}, {}], now)
    with pytest.raises(ValueError, match="conflicts"):
        ledger.record_outcomes("live", "same-id", ["on_time", "severe_delay"], [{}, {}], now)
    with sqlite3.connect(ledger.path) as db:
        assert db.execute("SELECT COUNT(*) FROM outcomes WHERE mode='sandbox'").fetchone()[0] == 0
        assert db.execute("SELECT classification FROM outcomes ORDER BY position").fetchall() == [
            ("on_time",), ("on_time",),
        ]
    assert ledger.record_outcomes("sandbox", "same-id", ["severe_delay"] * 2, [{}, {}], now)["inserted"] == 2


def test_unmatched_and_inconsistent_requests_are_rejected(tmp_path):
    ledger = OperationalLedger(tmp_path / "ledger.sqlite")
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    ledger.record_request("live", "id", [{"ORIGIN": "JFK"}], ["on_time"], now)
    with pytest.raises(ValueError, match="conflicts"):
        ledger.record_request("live", "id", [{"ORIGIN": "LAX"}], ["on_time"], now)
    with pytest.raises(ValueError, match="does not match"):
        ledger.record_outcomes("sandbox", "id", ["on_time"], [{}], now)
    with pytest.raises(ValueError, match="aligned"):
        ledger.record_outcomes("live", "id", ["on_time"], [], now)
    with pytest.raises(ValueError, match="conflicts with arrival"):
        ledger.record_outcomes("live", "id", ["on_time"], [{"ARR_DELAY": 60}], now)
    with pytest.raises(ValueError, match="finite"):
        ledger.record_outcomes("live", "id", ["on_time"], [{"ARR_DELAY": float("nan")}], now)
    with pytest.raises(ValueError, match="finite"):
        ledger.record_outcomes("live", "id", ["on_time"], [{"ARR_DELAY": 10**400}], now)


def test_received_history_filters_mode_date_and_strict_receipt_and_fails_on_overflow(tmp_path):
    ledger = OperationalLedger(tmp_path / "ledger.sqlite")
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    rows = [{"FL_DATE": "2024-01-07"}, {"FL_DATE": "2024-01-08"}]
    for mode in ("live", "sandbox"):
        ledger.record_request(mode, "id", rows, ["on_time"] * 2, now - timedelta(seconds=2))
        ledger.record_outcomes(mode, "id", ["on_time"] * 2, [{}, {}], now - timedelta(seconds=1))
    result = ledger.received_history("live", date(2024, 1, 8), now, max_rows=1)
    assert len(result) == 1
    assert result[0]["instance"]["FL_DATE"] == "2024-01-07"
    assert ledger.received_history("live", date(2024, 1, 8), now - timedelta(seconds=1), max_rows=1) == []
    with pytest.raises(ValueError, match="exceeds"):
        ledger.received_history("live", date(2024, 1, 9), now, max_rows=1)
