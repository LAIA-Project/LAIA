"""Audit natural-population BTS history without inspecting protected outcomes."""
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from contextlib import closing
from datetime import date, datetime, timezone
import hashlib
import json
import sqlite3

from laia_flights.data import canonical_row, severity
from laia_flights.data.historical_rates import prepare_history_row


def audit_development_history(
    rows: Iterable[dict[str, str]],
    *,
    config: dict,
    origin_timezones: Mapping[str, str],
    windows: Sequence[dict],
    fit_times: Sequence[datetime],
) -> dict:
    """Count eligible history, timing errors, duplicates and fit exclusions.

    Fit times include one per local-date training window and a final fit.
    No validation or Q4 outcome fields are inspected.
    """
    if len(fit_times) != len(windows) + 1:
        raise ValueError("Expected one fit time per window and one final fit time")
    if any(not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None
           for value in fit_times):
        raise ValueError("Fit times must be timezone-aware")
    cutoffs = [value.astimezone(timezone.utc) for value in fit_times]
    start = date.fromisoformat(config["splits"]["train"]["start"])
    end = date.fromisoformat(config["splits"]["train"]["end"])
    protected = date.fromisoformat(config["splits"]["test"]["start"])
    counts: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    with closing(sqlite3.connect("")) as db:
        db.execute("CREATE TABLE flights (identity BLOB PRIMARY KEY, history BLOB NOT NULL) WITHOUT ROWID")
        for raw in rows:
            counts["rows"] += 1
            names = [name for name in ("FL_DATE", "FlightDate") if name in raw]
            if len(names) != 1:
                counts["invalid_date"] += 1
                continue
            raw_day = raw[names[0]]
            try:
                day = date.fromisoformat(raw_day)
            except (TypeError, ValueError):
                counts["invalid_date"] += 1
                continue
            if day.isoformat() != raw_day:
                counts["invalid_date"] += 1
                continue
            if day >= protected:
                raise ValueError("Development history audit must exclude Q4/test dates")
            if not start <= day < end:
                counts["outside_training_dates"] += 1
                continue
            try:
                canonical = canonical_row(raw, config)
            except ValueError as exc:
                counts["invalid_aliases"] += 1
                errors[str(exc)] += 1
                continue
            label, reason = severity(canonical)
            if reason:
                counts[reason] += 1
                continue
            try:
                item = prepare_history_row(
                    raw, config=config, origin_timezones=origin_timezones,
                    history_start=start, history_end=end,
                )
            except ValueError as exc:
                counts["invalid_history"] += 1
                errors[str(exc)] += 1
                continue
            counts["valid_history_rows"] += 1
            counts[f"class_{item.label}"] += 1
            scheduled = item.flight.scheduled_at.astimezone(timezone.utc)
            available = item.available_at.astimezone(timezone.utc)
            signature = hashlib.sha256(json.dumps(
                [item.label, item.outcome_at.isoformat(), item.available_at.isoformat()],
                separators=(",", ":"), allow_nan=False,
            ).encode()).digest()
            identity = bytes.fromhex(item.flight.identity)
            inserted = db.execute("INSERT OR IGNORE INTO flights VALUES (?, ?)", (identity, signature))
            if inserted.rowcount == 0:
                existing = db.execute("SELECT history FROM flights WHERE identity = ?", (identity,)).fetchone()
                if existing[0] == signature:
                    counts["duplicate_same_history"] += 1
                else:
                    counts["duplicate_conflicting_history"] += 1
            else:
                counts["unique_history_identities"] += 1
            for index, window in enumerate(windows):
                if window["train_start"] <= raw_day < window["train_end"]:
                    if scheduled >= cutoffs[index]:
                        counts[f"window_{index}_departure_at_or_after_fit"] += 1
                    elif available >= cutoffs[index]:
                        counts[f"window_{index}_label_unavailable_at_fit"] += 1
                    else:
                        counts[f"window_{index}_available_at_fit"] += 1
            if scheduled >= cutoffs[-1]:
                counts["final_departure_at_or_after_fit"] += 1
            elif available >= cutoffs[-1]:
                counts["final_label_unavailable_at_fit"] += 1
            else:
                counts["final_available_at_fit"] += 1
        page_count = db.execute("PRAGMA page_count").fetchone()[0]
        page_size = db.execute("PRAGMA page_size").fetchone()[0]
    return {"counts": dict(counts), "invalid_history_reasons": dict(errors),
            "temporary_index_bytes": page_count * page_size}
