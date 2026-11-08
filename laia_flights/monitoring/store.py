"""Durable local prediction/label ledger, independent of a running model.

Only canonical pre-departure fields are retained. Request bodies, unused BTS
columns and credentials never enter this database. Labels are immutable and
their availability time is kept separately from the prediction time.
"""
from contextlib import contextmanager
from datetime import date, datetime, timezone
import json
import math
from pathlib import Path
import sqlite3


CLASSES = ("on_time", "moderate_delay", "severe_delay")
FEATURES = frozenset({"FL_DATE", "OP_UNIQUE_CARRIER", "ORIGIN", "DEST",
                      "CRS_DEP_TIME", "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE"})


def utc_timestamp(value):
    """Return fixed-width UTC ISO text; reject missing or naive timestamps.

    Fixed microseconds make text comparison agree with chronological order.
    A timezone-aware datetime or ISO string with an explicit offset is required.
    """
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
        except ValueError as exc:
            raise ValueError("Expected an ISO timestamp with an explicit UTC offset") from exc
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Expected a timezone-aware timestamp")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _text(value, name, maximum=256):
    if (not isinstance(value, str) or not value or value != value.strip()
            or len(value) > maximum or any(ord(c) < 32 for c in value)):
        raise ValueError(f"Invalid {name}")
    return value


def _features(record):
    if not isinstance(record, dict):
        raise ValueError("Each prediction record must be an object")
    result = {}
    for name in FEATURES.intersection(record):
        value = record[name]
        if name in {"CRS_DEP_TIME", "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE"}:
            try:
                valid = type(value) in {int, float} and math.isfinite(value)
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f"Invalid numeric feature {name}")
            if name in {"CRS_DEP_TIME", "CRS_ARR_TIME"}:
                if int(value) != value or not 0 <= value <= 2359 or int(value) % 100 >= 60:
                    raise ValueError(f"Invalid scheduled clock {name}")
            elif value < 0 or (name == "CRS_ELAPSED_TIME" and value == 0):
                raise ValueError(f"Invalid feature range {name}")
        else:
            value = _text(value, name)
            if name == "FL_DATE":
                try:
                    valid_date = date.fromisoformat(value)
                except ValueError as exc:
                    raise ValueError("Invalid FL_DATE") from exc
                if valid_date.isoformat() != value:
                    raise ValueError("Expected FL_DATE in YYYY-MM-DD format")
        result[name] = value
    return result


class MonitoringStore:
    """SQLite store with one connection and transaction per operation.

    An exact retry is idempotent. Conflicting retries and label corrections are
    rejected instead of silently rewriting the evidence used in past reports.
    """

    CLASSES = CLASSES

    def __init__(self, path):
        if not str(path) or str(path) == ":memory:" or str(path).startswith("file:"):
            raise ValueError("A filesystem database path is required")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            # Only the current schema is supported. Every commissioned ledger
            # started at version 3; a future schema change needs an explicit,
            # coordinated migration with writers stopped and a consistent backup.
            if version not in {0, 3}:
                raise ValueError("Unsupported monitoring database schema")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS requests (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL UNIQUE,
                    occurred_at TEXT NOT NULL,
                    model_version TEXT NOT NULL,
                    config_sha256 TEXT NOT NULL,
                    status_code INTEGER NOT NULL,
                    latency_ms REAL NOT NULL,
                    batch_size INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES requests(request_id),
                    row_index INTEGER NOT NULL,
                    features TEXT NOT NULL,
                    predicted_class TEXT NOT NULL,
                    flight_identity TEXT,
                    flight_key TEXT,
                    UNIQUE(request_id, row_index)
                );
                CREATE TABLE IF NOT EXISTS labels (
                    prediction_id TEXT PRIMARY KEY REFERENCES predictions(prediction_id),
                    classification TEXT NOT NULL,
                    available_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS requests_observation
                    ON requests(occurred_at, model_version);
                CREATE INDEX IF NOT EXISTS predictions_flight_key
                    ON predictions(flight_key);
                CREATE TABLE IF NOT EXISTS checkpoints (
                    name TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL
                );
                PRAGMA user_version=3;
            """)

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(str(self.path), timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def check_writable(self):
        """Exercise a real bounded write, so readiness detects a full/read-only disk.

        This one-row probe is not an inference event and cannot affect reports,
        request counters, label histories or shipping checkpoints.
        """
        with self._connection() as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS health_probe (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), checked_at TEXT NOT NULL)""")
            connection.execute("""INSERT INTO health_probe VALUES (1, ?)
                ON CONFLICT(singleton) DO UPDATE SET checked_at=excluded.checked_at""",
                (utc_timestamp(datetime.now(timezone.utc)),))

    @staticmethod
    def _prepare_request(*, request_id, occurred_at, model_version, config_sha256,
                         status_code, latency_ms, records=None, classifications=None,
                         flight_identities=None):
        request_id = _text(request_id, "request_id", 128)
        occurred_at = utc_timestamp(occurred_at)
        model_version = _text(model_version, "model_version")
        config_sha256 = _text(config_sha256, "config_sha256")
        if type(status_code) is not int or not 100 <= status_code <= 599:
            raise ValueError("Invalid HTTP status code")
        try:
            valid_latency = type(latency_ms) in {int, float} and math.isfinite(latency_ms)
        except OverflowError:
            valid_latency = False
        if not valid_latency or latency_ms < 0:
            raise ValueError("Latency must be a finite nonnegative number")
        if records is None and classifications is None:
            records, classifications = [], []
        if (not isinstance(records, list) or not isinstance(classifications, list)
                or len(records) != len(classifications)):
            raise ValueError("Aligned record and classification lists are required")
        if records and not 200 <= status_code < 300:
            raise ValueError("Failed requests cannot contain successful predictions")
        if any(not isinstance(label, str) or label not in CLASSES for label in classifications):
            raise ValueError("Invalid predicted classification")
        serialized = [json.dumps(_features(row), sort_keys=True, separators=(",", ":"),
                                 allow_nan=False) for row in records]
        if flight_identities is None:
            flight_identities = [None] * len(records)
        if not isinstance(flight_identities, list) or len(flight_identities) != len(records):
            raise ValueError("Flight identities must align with successful predictions")
        from laia_flights.monitoring.identity import extract_flight_identity, flight_key
        metadata = []
        for record, identity in zip(records, flight_identities):
            if identity is None:
                metadata.append((None, None))
                continue
            canonical = extract_flight_identity(identity, required=True)
            for field, value in _features(record).items():
                if field in canonical and canonical[field] != value:
                    raise ValueError("Flight identity conflicts with prediction inputs")
            metadata.append((json.dumps(canonical, sort_keys=True, separators=(",", ":")),
                             flight_key(canonical)))
        ids = [f"{request_id}:{i}" for i in range(len(records))]
        request_values = (request_id, occurred_at, model_version, config_sha256,
                          status_code, float(latency_ms), len(records))
        prediction_values = [(identity, request_id, i, features, label, *meta)
                             for i, (identity, features, label, meta)
                             in enumerate(zip(ids, serialized, classifications, metadata))]
        return request_values, prediction_values, ids

    @staticmethod
    def _insert_request(connection, request_values, prediction_values):
        previous = connection.execute(
            "SELECT request_id, occurred_at, model_version, config_sha256, status_code, latency_ms, batch_size "
            "FROM requests WHERE request_id=?", (request_values[0],)).fetchone()
        if previous is not None:
            previous_predictions = connection.execute(
                "SELECT * FROM predictions WHERE request_id=? ORDER BY row_index",
                (request_values[0],)).fetchall()
            if tuple(previous) != request_values or [tuple(p) for p in previous_predictions] != prediction_values:
                raise ValueError("Conflicting request_id retry")
            return False
        connection.execute("INSERT INTO requests "
                           "(request_id, occurred_at, model_version, config_sha256, status_code, latency_ms, batch_size) "
                           "VALUES (?, ?, ?, ?, ?, ?, ?)", request_values)
        connection.executemany("INSERT INTO predictions "
                               "(prediction_id, request_id, row_index, features, predicted_class, flight_identity, flight_key) "
                               "VALUES (?, ?, ?, ?, ?, ?, ?)", prediction_values)
        return True

    def record_request(self, *, request_id, occurred_at, model_version, config_sha256,
                       status_code, latency_ms, records=None, classifications=None,
                       flight_identities=None):
        """Atomically retain one request and its successful ordered predictions.

        IDs are ``request_id:row_index``. An unsuccessful request cannot carry
        successful predictions; request count remains separate from flight count.
        """
        request_values, prediction_values, ids = self._prepare_request(
            request_id=request_id, occurred_at=occurred_at, model_version=model_version,
            config_sha256=config_sha256, status_code=status_code, latency_ms=latency_ms,
            records=records, classifications=classifications, flight_identities=flight_identities)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            self._insert_request(connection, request_values, prediction_values)
        return ids

    @staticmethod
    def _sequence(value):
        if type(value) is not int or not 0 <= value <= 9223372036854775807:
            raise ValueError("Sequence must be a nonnegative SQLite integer")
        return value

    @staticmethod
    def _known_sequence(connection, sequence):
        if sequence and connection.execute(
                "SELECT 1 FROM requests WHERE sequence=?", (sequence,)).fetchone() is None:
            raise ValueError("Unknown local sequence")

    def export_requests(self, after_sequence=0, limit=100):
        """Return ordered producer events, including unsuccessful requests.

        Consumers acknowledge the producer sequence only after the receiver has
        committed the full batch. Retries retain request/prediction identities.
        """
        after_sequence = self._sequence(after_sequence)
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Export limit must be between 1 and 10000")
        with self._connection() as connection:
            connection.execute("BEGIN")
            self._known_sequence(connection, after_sequence)
            events = []
            for row in connection.execute(
                    "SELECT * FROM requests WHERE sequence>? ORDER BY sequence LIMIT ?",
                    (after_sequence, limit)):
                event = dict(row)
                event.pop("batch_size")
                predictions = connection.execute(
                    "SELECT features, predicted_class, flight_identity FROM predictions WHERE request_id=? ORDER BY row_index",
                    (row["request_id"],)).fetchall()
                event["records"] = [json.loads(p["features"]) for p in predictions]
                event["classifications"] = [p["predicted_class"] for p in predictions]
                identities = [json.loads(p["flight_identity"]) if p["flight_identity"] is not None else None
                              for p in predictions]
                if any(identity is not None for identity in identities):
                    event["flight_identities"] = identities
                events.append(event)
        return events

    def import_requests(self, events):
        """Commit a complete shipping batch, or reject it without partial imports.

        A source sequence is producer-local and is not reused in the receiving
        database. Exact retries are acknowledged without duplicate evidence.
        """
        if not isinstance(events, list):
            raise ValueError("Expected a list of request events")
        expected = {"request_id", "occurred_at", "model_version", "config_sha256",
                    "status_code", "latency_ms", "records", "classifications"}
        prepared = []
        for event in events:
            if not isinstance(event, dict) or set(event) - {"sequence", "flight_identities"} != expected:
                raise ValueError("Invalid request event fields")
            if "sequence" in event:
                if self._sequence(event["sequence"]) == 0:
                    raise ValueError("Producer event sequence must be positive")
            prepared.append(self._prepare_request(**{key: event[key] for key in expected},
                                                  flight_identities=event.get("flight_identities")))
        inserted = duplicates = 0
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            for request_values, prediction_values, _ids in prepared:
                if self._insert_request(connection, request_values, prediction_values):
                    inserted += 1
                else:
                    duplicates += 1
        return {"inserted": inserted, "duplicates": duplicates}

    def get_checkpoint(self, name):
        """Read a durable producer cursor; an unconfigured consumer starts at zero."""
        name = _text(name, "checkpoint name", 128)
        with self._connection() as connection:
            row = connection.execute("SELECT sequence FROM checkpoints WHERE name=?", (name,)).fetchone()
        return row[0] if row is not None else 0

    def set_checkpoint(self, name, sequence):
        """Acknowledge an existing local sequence without permitting cursor rewind."""
        name = _text(name, "checkpoint name", 128)
        sequence = self._sequence(sequence)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            self._known_sequence(connection, sequence)
            previous = connection.execute("SELECT sequence FROM checkpoints WHERE name=?", (name,)).fetchone()
            if previous is not None and sequence < previous[0]:
                raise ValueError("Checkpoint cannot move backwards")
            connection.execute("INSERT INTO checkpoints VALUES (?, ?) ON CONFLICT(name) "
                               "DO UPDATE SET sequence=excluded.sequence", (name, sequence))

    def queue_status(self, checkpoint_name):
        """Measure unacknowledged event backlog without reading prediction bodies."""
        name = _text(checkpoint_name, "checkpoint name", 128)
        with self._connection() as connection:
            connection.execute("BEGIN")
            row = connection.execute("SELECT sequence FROM checkpoints WHERE name=?", (name,)).fetchone()
            checkpoint = row[0] if row is not None else 0
            last_sequence = connection.execute("SELECT COALESCE(MAX(sequence), 0) FROM requests").fetchone()[0]
            pending = connection.execute(
                "SELECT COUNT(*), MIN(occurred_at) FROM requests WHERE sequence>?", (checkpoint,)).fetchone()
        return {"checkpoint": checkpoint, "last_sequence": last_sequence,
                "pending_count": pending[0], "oldest_pending_at": pending[1]}

    def import_labels(self, rows):
        """Import labels atomically, preserving label availability and retry safety."""
        if not isinstance(rows, list):
            raise ValueError("Expected a list of label objects")
        prepared = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"prediction_id", "classification", "available_at"}:
                raise ValueError("Labels require prediction_id, classification and available_at only")
            identity = _text(row["prediction_id"], "prediction_id", 256)
            if not isinstance(row["classification"], str) or row["classification"] not in CLASSES:
                raise ValueError("Invalid true classification")
            prepared.append((identity, row["classification"], utc_timestamp(row["available_at"])))
        inserted = duplicates = 0
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            for identity, label, available_at in prepared:
                if self._insert_label(connection, identity, label, available_at):
                    inserted += 1
                else:
                    duplicates += 1
        return {"inserted": inserted, "duplicates": duplicates}

    @staticmethod
    def _insert_label(connection, identity, label, available_at):
        prediction = connection.execute(
            "SELECT r.occurred_at FROM predictions p JOIN requests r USING(request_id) "
            "WHERE p.prediction_id=?", (identity,)).fetchone()
        if prediction is None:
            raise ValueError("Unknown prediction_id")
        if available_at < prediction["occurred_at"]:
            raise ValueError("A label cannot be available before its prediction")
        previous = connection.execute("SELECT classification, available_at FROM labels WHERE prediction_id=?",
                                      (identity,)).fetchone()
        if previous is not None:
            # Labels are immutable evidence. A later republication of the same
            # truth (cumulative release, re-import with a new publication time)
            # is a duplicate that keeps the first recorded availability. A
            # different class, or an earlier (backdated) availability, would
            # rewrite what past reports could see and is rejected.
            if previous["classification"] != label or available_at < previous["available_at"]:
                raise ValueError("Conflicting label retry")
            return False
        connection.execute("INSERT INTO labels VALUES (?, ?, ?)", (identity, label, available_at))
        return True

    def import_flight_labels(self, rows, *, model_version=None, require_all_matched=False):
        """Join released outcomes to exact, complete flight identities atomically.

        A physical flight can have several predictions, including different
        model versions. Its outcome labels every matching prediction made before
        the outcome became available. No nearest-time or partial-key guess is
        permitted, and records lacking an original flight number are not guessed.

        Released files normally contain many flights this service never
        predicted. Such outcomes are skipped and counted as unmatched_flights,
        rather than rejecting every other label. require_all_matched=True
        restores the strict mode for curated files. Malformed rows and
        conflicting truth still reject the complete import.
        """
        from laia_flights.monitoring.identity import extract_flight_identity, flight_key
        if not isinstance(rows, list):
            raise ValueError("Expected a list of flight label objects")
        if type(require_all_matched) is not bool:
            raise ValueError("require_all_matched must be a boolean")
        if model_version is not None:
            model_version = _text(model_version, "model_version")
        prepared = {}
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"flight_identity", "classification", "available_at"}:
                raise ValueError("Flight labels require identity, classification and availability")
            identity = extract_flight_identity(row["flight_identity"], required=True)
            if not isinstance(row["classification"], str) or row["classification"] not in CLASSES:
                raise ValueError("Invalid true classification")
            key = flight_key(identity)
            value = (row["classification"], utc_timestamp(row["available_at"]))
            if key in prepared and prepared[key] != value:
                raise ValueError("Conflicting labels for the same flight")
            prepared[key] = value
        inserted = duplicates = matched = unmatched = 0
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            for key, (label, available_at) in prepared.items():
                query = ("SELECT p.prediction_id FROM predictions p JOIN requests r USING(request_id) "
                         "WHERE p.flight_key=? AND r.occurred_at<=?")
                values = [key, available_at]
                if model_version is not None:
                    query += " AND r.model_version=?"
                    values.append(model_version)
                predictions = connection.execute(query + " ORDER BY p.prediction_id", values).fetchall()
                if not predictions:
                    if require_all_matched:
                        raise ValueError("No matching prediction before label availability; "
                                         "flight identity may be unknown")
                    unmatched += 1
                    continue
                matched += len(predictions)
                for prediction in predictions:
                    if self._insert_label(connection, prediction["prediction_id"], label, available_at):
                        inserted += 1
                    else:
                        duplicates += 1
        return {"matched_flights": len(prepared) - unmatched, "unmatched_flights": unmatched,
                "matched_predictions": matched, "inserted": inserted, "duplicates": duplicates}

    def snapshot(self, *, start=None, end=None, as_of=None, model_version=None):
        """Return a consistent [start, end) observation window as known at as_of.

        Predictions after as_of are hidden. A future label is represented by
        null until its availability time, rather than being treated as incorrect.
        """
        as_of = utc_timestamp(as_of if as_of is not None else datetime.now(timezone.utc))
        start = utc_timestamp(start) if start is not None else None
        end = utc_timestamp(end) if end is not None else None
        if start is not None and end is not None and start >= end:
            raise ValueError("Window start must precede end")
        if model_version is not None:
            model_version = _text(model_version, "model_version")
        clauses, parameters = ["occurred_at <= ?"], [as_of]
        if start is not None:
            clauses.append("occurred_at >= ?")
            parameters.append(start)
        if end is not None:
            clauses.append("occurred_at < ?")
            parameters.append(end)
        if model_version is not None:
            clauses.append("model_version = ?")
            parameters.append(model_version)
        where = " AND ".join(clauses)
        with self._connection() as connection:
            connection.execute("BEGIN")
            requests = [dict(row) for row in connection.execute(
                f"SELECT * FROM requests WHERE {where} ORDER BY occurred_at, request_id", parameters)]
            predictions = []
            for row in connection.execute(
                    "SELECT p.*, r.occurred_at, r.model_version, r.config_sha256, "
                    "l.classification, l.available_at FROM predictions p "
                    f"JOIN (SELECT * FROM requests WHERE {where}) r USING(request_id) "
                    "LEFT JOIN labels l USING(prediction_id) "
                    "ORDER BY r.occurred_at, p.request_id, p.row_index", parameters):
                visible = row["available_at"] is not None and row["available_at"] <= as_of
                predictions.append({
                    "prediction_id": row["prediction_id"], "request_id": row["request_id"],
                    "occurred_at": row["occurred_at"], "model_version": row["model_version"],
                    "config_sha256": row["config_sha256"], "features": json.loads(row["features"]),
                    "flight_identity": json.loads(row["flight_identity"]) if row["flight_identity"] else None,
                    "flight_key": row["flight_key"],
                    "predicted_class": row["predicted_class"],
                    "label": row["classification"] if visible else None,
                    "label_available_at": row["available_at"] if visible else None,
                })
        return {"requests": requests, "predictions": predictions}
