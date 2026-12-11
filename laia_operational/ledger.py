"""Durable, mode-isolated request and delayed-outcome ledger."""
from contextlib import closing
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from laia_flights.monitoring.store import (
    CLASSES, LEADERBOARD_MODES, parse_source_request_id, require_columns, utc_timestamp,
)


_INPUT_FIELDS = frozenset({
    "FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM", "ORIGIN", "DEST",
    "CRS_DEP_TIME", "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE",
})
_OUTCOME_FIELDS = frozenset({"DEP_TIME", "DEP_DELAY", "ARR_TIME", "ARR_DELAY", "ACTUAL_ELAPSED_TIME"})


def _encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _filtered(record, fields):
    if not isinstance(record, dict):
        raise ValueError("Expected an object for each flight and outcome")
    return {key: record[key] for key in fields if key in record}


def _mode(mode):
    if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
        raise ValueError("Expected live or sandbox mode")
    return mode


class OperationalLedger:
    """Keep ordered prediction inputs and outcomes in one transactional database."""

    def __init__(self, path):
        self.path = Path(path)
        if self.path.is_symlink() or not self.path.parent.is_dir():
            raise ValueError("Ledger requires a non-symlink path in an existing directory")
        with closing(self._connect()) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            objects = db.execute(
                "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
            ).fetchone()
            if version == 0 and objects is None:
                db.executescript("""
                    BEGIN;
                    CREATE TABLE requests (
                        mode TEXT NOT NULL, source_id TEXT NOT NULL, digest TEXT NOT NULL,
                        received_at TEXT NOT NULL, PRIMARY KEY (mode, source_id)
                    );
                    CREATE TABLE predictions (
                        mode TEXT NOT NULL, source_id TEXT NOT NULL, position INTEGER NOT NULL,
                        features TEXT NOT NULL, classification TEXT NOT NULL,
                        PRIMARY KEY (mode, source_id, position),
                        FOREIGN KEY (mode, source_id) REFERENCES requests(mode, source_id)
                    );
                    CREATE TABLE outcomes (
                        mode TEXT NOT NULL, source_id TEXT NOT NULL, position INTEGER NOT NULL,
                        classification TEXT NOT NULL, outcome TEXT NOT NULL, received_at TEXT NOT NULL,
                        PRIMARY KEY (mode, source_id, position),
                        FOREIGN KEY (mode, source_id, position)
                            REFERENCES predictions(mode, source_id, position)
                    );
                    PRAGMA user_version = 1;
                    COMMIT;
                """)
            elif version != 1:
                raise ValueError("Incompatible operational ledger schema")
            require_columns(db, {
                "requests": "mode source_id digest received_at",
                "predictions": "mode source_id position features classification",
                "outcomes": "mode source_id position classification outcome received_at",
            })

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def record_request(self, mode, source_id, instances, classifications, received_at):
        mode, source_id, received_at = _mode(mode), parse_source_request_id(source_id), utc_timestamp(received_at)
        if (not isinstance(instances, list) or not instances or len(instances) > 2000
                or not isinstance(classifications, list) or len(instances) != len(classifications)
                or any(not isinstance(value, str) or value not in CLASSES for value in classifications)):
            raise ValueError("Expected aligned flight instances and classifications")
        features = [_encoded(_filtered(row, _INPUT_FIELDS)) for row in instances]
        digest = hashlib.sha256(_encoded(features).encode("utf-8")).hexdigest()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT digest FROM requests WHERE mode=? AND source_id=?", (mode, source_id)
            ).fetchone()
            if existing is not None:
                if existing[0] != digest:
                    raise ValueError("Request ID conflicts with existing flight inputs")
                saved = db.execute(
                    "SELECT classification FROM predictions WHERE mode=? AND source_id=? ORDER BY position",
                    (mode, source_id),
                ).fetchall()
                if len(saved) != len(features):
                    raise ValueError("Stored request has incomplete predictions")
                return {"inserted": False, "classifications": [row[0] for row in saved]}
            db.execute("INSERT INTO requests VALUES (?, ?, ?, ?)", (mode, source_id, digest, received_at))
            db.executemany("INSERT INTO predictions VALUES (?, ?, ?, ?, ?)", (
                (mode, source_id, i, feature, classification)
                for i, (feature, classification) in enumerate(zip(features, classifications, strict=True))
            ))
        return {"inserted": True, "classifications": list(classifications)}

    def record_outcomes(self, mode, source_id, labels, outcomes, received_at):
        mode, source_id, received_at = _mode(mode), parse_source_request_id(source_id), utc_timestamp(received_at)
        if (not isinstance(labels, list) or not isinstance(outcomes, list)
                or len(labels) != len(outcomes) or not labels
                or any(not isinstance(value, str) or value not in CLASSES for value in labels)):
            raise ValueError("Expected aligned labels and outcome objects")
        selected = [_filtered(row, _OUTCOME_FIELDS) for row in outcomes]
        for label, outcome in zip(labels, selected, strict=True):
            delay = outcome.get("ARR_DELAY")
            if delay is not None:
                try:
                    finite = type(delay) in (int, float) and math.isfinite(delay)
                except OverflowError:
                    finite = False
                if not finite:
                    raise ValueError("Arrival delay must be a finite number or null")
                derived = "on_time" if delay < 15 else "moderate_delay" if delay < 60 else "severe_delay"
                if label != derived:
                    raise ValueError("Label conflicts with arrival delay")
        encoded = [_encoded(row) for row in selected]
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute(
                "SELECT COUNT(*) FROM predictions WHERE mode=? AND source_id=?", (mode, source_id)
            ).fetchone()[0]
            if not count or count != len(labels):
                raise ValueError("Callback does not match the stored request")
            inserted = duplicates = 0
            for i, (label, outcome) in enumerate(zip(labels, encoded, strict=True)):
                previous = db.execute(
                    "SELECT classification, outcome FROM outcomes WHERE mode=? AND source_id=? AND position=?",
                    (mode, source_id, i),
                ).fetchone()
                if previous is not None:
                    if previous != (label, outcome):
                        raise ValueError("Callback conflicts with an existing outcome")
                    duplicates += 1
                    continue
                db.execute("INSERT INTO outcomes VALUES (?, ?, ?, ?, ?, ?)",
                           (mode, source_id, i, label, outcome, received_at))
                inserted += 1
        return {"inserted": inserted, "duplicates": duplicates}

    def received_history(self, mode, flight_date, received_before, *, max_rows,
                         earliest_event_at=None, latest_event_at=None):
        """Return earlier-date callbacks received strictly before the request.

        A limit is mandatory: an overflow is an error, never a partial history.
        Flight-event-time checks remain the feature calculator's responsibility;
        this unindexed ledger does not apply the optional event-time bounds.
        """
        mode, received_before = _mode(mode), utc_timestamp(received_before)
        if type(flight_date) is not date or type(max_rows) is not int or max_rows < 1:
            raise ValueError("A flight date and positive history-row limit are required")
        query = """
            SELECT p.source_id, p.position, p.features, o.classification, o.outcome, o.received_at
            FROM outcomes o JOIN predictions p
              ON p.mode = o.mode AND p.source_id = o.source_id AND p.position = o.position
            WHERE o.mode = ? AND o.received_at < ? AND json_extract(p.features, '$.FL_DATE') < ?
            ORDER BY o.received_at, p.source_id, p.position LIMIT ?
        """
        with closing(self._connect()) as db:
            rows = db.execute(query, (mode, received_before, flight_date.isoformat(), max_rows + 1)).fetchall()
        if len(rows) > max_rows:
            raise ValueError("Received history exceeds the configured row limit")
        return [
            {"request_id": source_id, "position": position, "instance": json.loads(features),
             "label": label, "outcome": json.loads(outcome), "received_at": received_at}
            for source_id, position, features, label, outcome, received_at in rows
        ]
