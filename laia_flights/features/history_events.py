"""Isolated SQLite prototype for durable, point-in-time flight label events."""
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3

from laia_flights.features.historical_rates import (
    CLASSES,
    Flight,
    NaturalHistoryStore,
    _check_target_identity,
)
from laia_flights.monitoring.identity import extract_flight_identity, flight_key
from laia_flights.monitoring.store import SchemaCompatibilityError, _text, require_columns, utc_timestamp

SCHEMA_VERSION = 2
NAMESPACES = frozenset({"simulation", "live", "sandbox"})
HISTORY_TABLES = {
    "history_store_metadata": "namespace",
    "history": "identity available_us scheduled_us origin destination weekday month time_bucket label "
               "departure_minutes predicted_duration",
    "receipts": "sequence event_id identity flight_identity scheduled_local label available_at outcome_at provenance",
}


def check_history_schema(db, namespace):
    """Require the current layout and namespace; never migrate or downgrade."""
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise SchemaCompatibilityError(
            "Unsupported or non-history database schema; an initialized history database is required; "
            "automatic migration/downgrade is not supported")
    require_columns(db, HISTORY_TABLES)
    if [tuple(row) for row in db.execute("SELECT namespace FROM history_store_metadata")] != [(namespace,)]:
        raise SchemaCompatibilityError("History database namespace does not match")


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def read_seed_metadata(db):
    """Verify the immutable release metadata within the caller's read snapshot."""
    rows = db.execute("SELECT metadata, sha256 FROM history_seed_metadata").fetchall()
    if len(rows) != 1 or hashlib.sha256(rows[0][0].encode()).hexdigest() != rows[0][1]:
        raise ValueError("History seed metadata failed integrity verification")
    value = json.loads(rows[0][0])
    if not isinstance(value, dict) or value.get("version") != 1:
        raise ValueError("Unsupported history seed metadata")
    return value


class HistoryEventStore:
    """One durable, namespace-bound store; not connected to the serving API."""

    def __init__(self, path, *, namespace, create=True):
        if namespace not in NAMESPACES:
            raise ValueError("Invalid history namespace")
        if not str(path) or str(path) == ":memory:" or str(path).startswith("file:"):
            raise ValueError("A filesystem database path is required")
        self.path = Path(path)
        if self.path.is_symlink() or not self.path.parent.is_dir():
            raise ValueError("A non-symlink database path with an existing parent is required")
        self.namespace = namespace
        with self._connection(create=create) as db:
            db.execute("BEGIN IMMEDIATE" if create else "BEGIN")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            populated = db.execute(
                "SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE name NOT GLOB 'sqlite_*')"
            ).fetchone()[0]
            if version == 0 and not populated:
                if not create:
                    raise ValueError("An initialized history database is required")
                db.execute("CREATE TABLE history_store_metadata (namespace TEXT NOT NULL)")
                db.execute("INSERT INTO history_store_metadata VALUES (?)", (namespace,))
                db.execute("""CREATE TABLE history (
                    identity TEXT PRIMARY KEY, available_us INTEGER NOT NULL,
                    scheduled_us INTEGER NOT NULL, origin TEXT NOT NULL,
                    destination TEXT NOT NULL, weekday INTEGER NOT NULL,
                    month INTEGER NOT NULL, time_bucket INTEGER NOT NULL, label TEXT NOT NULL,
                    departure_minutes INTEGER NOT NULL, predicted_duration REAL NOT NULL
                ) WITHOUT ROWID""")
                db.execute("CREATE INDEX history_available ON history(available_us)")
                db.execute("CREATE INDEX history_route ON history(origin, destination)")
                db.execute("""CREATE TABLE receipts (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
                    identity TEXT NOT NULL REFERENCES history(identity),
                    flight_identity TEXT NOT NULL, scheduled_local TEXT NOT NULL,
                    label TEXT NOT NULL, available_at TEXT NOT NULL, outcome_at TEXT,
                    provenance TEXT NOT NULL
                )""")
                db.execute("CREATE INDEX receipts_identity ON receipts(identity, sequence)")
                db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            elif version != SCHEMA_VERSION:
                raise SchemaCompatibilityError("Unsupported or non-history database schema; no automatic migration/downgrade")
            check_history_schema(db, namespace)
        if create:
            with self._connection() as db:
                db.execute("PRAGMA journal_mode=WAL")

    @contextmanager
    def _connection(self, *, create=False):
        if self.path.is_symlink():
            raise OSError("History database cannot be a symbolic link")
        target = self.path if create else self.path.resolve().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(target, timeout=10, uri=not create)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                if not create:
                    check_history_schema(db, self.namespace)
                yield db

    def record(self, identity, flight, label, available_at, *, event_id, provenance, outcome_at=None,
               verify_snapshot=None):
        """Record one receipt; replayed deliveries never change its first availability."""
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            check_history_schema(db, self.namespace)
            if verify_snapshot is not None:
                verify_snapshot(db)
            return self._record(db, identity, flight, label, available_at, event_id=event_id,
                                provenance=provenance, outcome_at=outcome_at)

    def record_batch(self, events):
        """Stream a batch in one transaction; any invalid event rolls back the batch."""
        counts = Counter()
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            check_history_schema(db, self.namespace)
            for event in events:
                counts[self._record(db, **event)] += 1
        return dict(counts)

    def _record(self, db, identity, flight, label, available_at, *, event_id, provenance, outcome_at=None):
        identity = extract_flight_identity(identity, required=True)
        key = flight_key(identity)
        if not isinstance(flight, Flight) or flight.identity != key:
            raise ValueError("Flight identity does not match the scheduled flight")
        if flight.predicted_duration is None:
            raise ValueError("Scheduled flight duration is required for history probabilities")
        if (identity["ORIGIN"] != flight.origin or identity["DEST"] != flight.destination
                or identity["FL_DATE"] != flight.day.isoformat()
                or identity["CRS_DEP_TIME"] != flight.scheduled_at.hour * 100 + flight.scheduled_at.minute):
            raise ValueError("Flight identity conflicts with scheduled context")
        if not isinstance(label, str) or label not in CLASSES:
            raise ValueError("Invalid historical label")
        event_id = _text(event_id, "event ID")
        provenance = _text(provenance, "provenance")
        available = utc_timestamp(available_at)
        outcome = None if outcome_at is None else utc_timestamp(outcome_at)
        if outcome is not None and outcome > available:
            raise ValueError("Label availability cannot precede the outcome")
        identity_json = _canonical(identity)
        scheduled_local = flight.scheduled_at.isoformat()
        available_us = NaturalHistoryStore._us(datetime.fromisoformat(available.replace("Z", "+00:00")))
        scheduled_us = NaturalHistoryStore._us(flight.scheduled_at)
        event = db.execute(
            """SELECT receipts.*, history.predicted_duration
               FROM receipts JOIN history USING(identity) WHERE event_id=?""", (event_id,)
        ).fetchone()
        if event is not None:
            if (event["identity"] != key or event["flight_identity"] != identity_json
                    or event["scheduled_local"] != scheduled_local or event["label"] != label
                    or event["outcome_at"] != outcome or event["provenance"] != provenance
                    or event["predicted_duration"] != flight.predicted_duration
                    or available < event["available_at"]):
                raise ValueError("Conflicting history event retry")
            return "duplicate"
        previous = db.execute(
            """SELECT receipts.*, history.predicted_duration
               FROM receipts JOIN history USING(identity)
               WHERE receipts.identity=? ORDER BY receipts.sequence LIMIT 1""", (key,)
        ).fetchone()
        if previous is not None:
            if (previous["flight_identity"] != identity_json
                    or previous["scheduled_local"] != scheduled_local or previous["label"] != label
                    or previous["outcome_at"] != outcome or available < previous["available_at"]):
                raise ValueError("Conflicting historical flight outcome")
            if previous["predicted_duration"] != flight.predicted_duration:
                raise ValueError("Conflicting scheduled flight duration")
            result = "duplicate"
        else:
            db.execute(
                "INSERT INTO history VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (key, available_us, scheduled_us, flight.origin, flight.destination,
                 flight.day.isoweekday(), flight.day.month, flight.time_bucket, label,
                 flight.departure_minutes, flight.predicted_duration),
            )
            result = "inserted"
        db.execute(
            """INSERT INTO receipts (event_id, identity, flight_identity, scheduled_local, label,
                                      available_at, outcome_at, provenance)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (event_id, key, identity_json, scheduled_local, label, available, outcome, provenance),
        )
        return result

    def replay(self, *, after_sequence=0, limit=1000):
        """Read a bounded batch of accepted events in durable insertion order."""
        if type(after_sequence) is not int or after_sequence < 0:
            raise ValueError("Replay sequence must be a nonnegative integer")
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Replay limit must be between 1 and 10000")
        with self._connection() as db:
            rows = db.execute(
                "SELECT * FROM receipts WHERE sequence > ? ORDER BY sequence LIMIT ?",
                (after_sequence, limit),
            ).fetchall()
        return [dict(row, flight_identity=json.loads(row["flight_identity"])) for row in rows]

    def estimate(self, target, *, cutoff, group, alpha, min_support):
        """Use the shared historical-rate implementation against a stable read snapshot."""
        if not isinstance(target, Flight):
            raise ValueError("A target flight is required")
        with NaturalHistoryStore._open_readonly(
                self.path, availability_source=self.namespace) as store:
            store._db.execute("BEGIN")
            check_history_schema(store._db, self.namespace)
            self._check_target(store, target)
            return store.estimate(target, cutoff=cutoff, group=group, alpha=alpha, min_support=min_support)

    @staticmethod
    def _check_target(store, target):
        row = store._db.execute(
            """SELECT r.flight_identity, r.scheduled_local, h.predicted_duration
               FROM receipts r JOIN history h USING(identity)
               WHERE r.identity=? ORDER BY r.sequence LIMIT 1""", (target.identity,)
        ).fetchone()
        if row is not None:
            identity = json.loads(row[0])
            previous = Flight(target.identity, identity["ORIGIN"], identity["DEST"],
                              datetime.fromisoformat(row[1]), row[2])
            _check_target_identity(target, previous)

    def batch_model_features(
        self, requests, *, sigma_time=60.0, sigma_duration=20.0, m=10.0,
        verify_snapshot=None,
    ):
        """Return model inputs in request order from one consistent history snapshot."""
        if not isinstance(requests, list):
            raise ValueError("Historical requests must be a list")
        if any(not isinstance(request, tuple) or len(request) != 2
               or not isinstance(request[0], Flight) for request in requests):
            raise ValueError("Each historical request requires a flight and cutoff")
        with NaturalHistoryStore._open_readonly(
                self.path, availability_source=self.namespace) as store:
            store._db.execute("BEGIN")
            check_history_schema(store._db, self.namespace)
            if verify_snapshot is not None:
                verify_snapshot(store._db)
            for target, _ in requests:
                self._check_target(store, target)
            values = store.batch_probabilities(
                requests, sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
            names = ("HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY")
            return [dict(zip(names, item, strict=True)) if item is not None else {}
                    for item in values]
