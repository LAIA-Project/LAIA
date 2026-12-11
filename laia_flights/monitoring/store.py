"""Durable prediction and outcome ledger and producer delivery cursors."""
from collections import Counter
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
import sqlite3


CLASSES = ("on_time", "moderate_delay", "severe_delay")
LEADERBOARD_MODES = ("live", "sandbox")
MODES = (*LEADERBOARD_MODES, "manual")
SCHEMA_VERSION = 4
LIVE_RETENTION_SECONDS = 30 * 86400
SANDBOX_RETENTION_SECONDS = 86400
FEATURES = frozenset({"FL_DATE", "OP_UNIQUE_CARRIER", "ORIGIN", "DEST",
                      "CRS_DEP_TIME", "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE"})


class ReinitializationRequired(ValueError):
    """The ledger needs a fresh database for this runtime."""


def check_schema(connection):
    """Accept only v4 or a fresh database with no user objects."""
    version, populated = connection.execute("""
        SELECT user_version, EXISTS(SELECT 1 FROM sqlite_master WHERE name NOT GLOB 'sqlite_*')
        FROM pragma_user_version
    """).fetchone()
    if version == SCHEMA_VERSION or (version == 0 and not populated):
        return version
    raise ReinitializationRequired(f"Monitoring database requires reinitialization (expected v{SCHEMA_VERSION} or an empty database)")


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
            or (maximum is not None and len(value) > maximum)
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"Invalid {name}")
    return value


def parse_source_request_id(value):
    """Validate the external evaluator's opaque correlation ID."""
    return _text(value, "source request ID")


def encode_outcome(outcome):
    return json.dumps(outcome, sort_keys=True, separators=(",", ":"), allow_nan=False)


def backup_database(path, backup):
    """Save a SQLite snapshot to a fresh destination, including committed WAL data."""
    backup = Path(backup)
    backup.parent.mkdir(parents=True, exist_ok=True)
    with backup.open("xb"):
        pass
    try:
        with (closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as source,
              closing(sqlite3.connect(backup)) as target):
            source.backup(target)
    except Exception:
        backup.unlink()
        raise


def retention_cutoffs(now, live_seconds=LIVE_RETENTION_SECONDS, sandbox_seconds=SANDBOX_RETENTION_SECONDS):
    live = utc_timestamp(now - timedelta(seconds=live_seconds))
    return {"live": live, "manual": live, "sandbox": utc_timestamp(now - timedelta(seconds=sandbox_seconds))}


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
            value = _text(value, name, maximum=None)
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
    """SQLite store with one connection and transaction per operation."""

    CLASSES = CLASSES

    def __init__(self, path):
        if not str(path) or str(path) == ":memory:" or str(path).startswith("file:"):
            raise ValueError("A filesystem database path is required")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            if check_schema(connection) == SCHEMA_VERSION:
                return
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript(f"""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS requests (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL UNIQUE,
                    occurred_at TEXT NOT NULL,
                    model_version TEXT NOT NULL,
                    config_sha256 TEXT NOT NULL,
                    status_code INTEGER NOT NULL,
                    latency_ms REAL NOT NULL,
                    batch_size INTEGER NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'manual',
                    source_request_id TEXT
                );
                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES requests(request_id),
                    row_index INTEGER NOT NULL,
                    features TEXT NOT NULL,
                    predicted_class TEXT NOT NULL,
                    flight_identity TEXT,
                    flight_key TEXT,
                    fallback INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(request_id, row_index)
                );
                CREATE TABLE IF NOT EXISTS labels (
                    prediction_id TEXT PRIMARY KEY REFERENCES predictions(prediction_id),
                    classification TEXT NOT NULL,
                    available_at TEXT NOT NULL,
                    outcome TEXT
                );
                CREATE INDEX IF NOT EXISTS requests_observation
                    ON requests(occurred_at, model_version);
                CREATE INDEX IF NOT EXISTS requests_source ON requests(mode, source_request_id);
                CREATE INDEX IF NOT EXISTS requests_mode_observation ON requests(mode, occurred_at);
                CREATE INDEX IF NOT EXISTS predictions_flight_key
                    ON predictions(flight_key);
                CREATE INDEX IF NOT EXISTS labels_availability ON labels(available_at);
                CREATE TABLE IF NOT EXISTS checkpoints (
                    name TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS label_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    prediction_id TEXT NOT NULL UNIQUE REFERENCES labels(prediction_id)
                );
                PRAGMA user_version={SCHEMA_VERSION};
                COMMIT;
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
                         flight_identities=None, mode="manual", source_request_id=None, fallback=None,
                         validated=False):
        if records is None and classifications is None:
            records, classifications = [], []
        if not validated:
            request_id = _text(request_id, "request_id", 128)
            occurred_at = utc_timestamp(occurred_at)
            model_version = _text(model_version, "model_version")
            config_sha256 = _text(config_sha256, "config_sha256")
            if mode not in MODES:
                raise ValueError("Invalid monitoring mode")
            if source_request_id is not None:
                source_request_id = parse_source_request_id(source_request_id)
            if type(status_code) is not int or not 100 <= status_code <= 599:
                raise ValueError("Invalid HTTP status code")
            try:
                valid_latency = type(latency_ms) in {int, float} and math.isfinite(latency_ms)
            except OverflowError:
                valid_latency = False
            if not valid_latency or latency_ms < 0:
                raise ValueError("Latency must be a finite nonnegative number")
            if (not isinstance(records, list) or not isinstance(classifications, list)
                    or len(records) != len(classifications)):
                raise ValueError("Aligned record and classification lists are required")
            if records and not 200 <= status_code < 300:
                raise ValueError("Failed requests cannot contain successful predictions")
            if any(label not in CLASSES for label in classifications):
                raise ValueError("Invalid predicted classification")
            if fallback is not None and (not isinstance(fallback, list) or len(fallback) != len(records)
                                         or any(type(flag) is not bool for flag in fallback)):
                raise ValueError("Fallback flags must align with successful predictions")
            if flight_identities is not None and (not isinstance(flight_identities, list)
                                                  or len(flight_identities) != len(records)):
                raise ValueError("Flight identities must align with successful predictions")
            records = [_features(row) for row in records]
        serialized = [json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) for row in records]
        if flight_identities is None:
            flight_identities = [None] * len(records)
        if fallback is None:
            fallback = [False] * len(records)
        from laia_flights.monitoring.identity import extract_flight_identity, flight_key
        metadata = []
        for record, identity in zip(records, flight_identities):
            if identity is None:
                metadata.append((None, None))
                continue
            canonical = identity if validated else extract_flight_identity(identity, required=True)
            if not validated and any(field in canonical and canonical[field] != value
                                     for field, value in record.items()):
                raise ValueError("Flight identity conflicts with prediction inputs")
            metadata.append((json.dumps(canonical, sort_keys=True, separators=(",", ":")),
                             flight_key(canonical)))
        ids = [f"{request_id}:{i}" for i in range(len(records))]
        request_values = (request_id, occurred_at, model_version, config_sha256,
                          status_code, float(latency_ms), len(records), mode, source_request_id)
        prediction_values = [(identity, request_id, i, features, label, *meta, int(is_fallback))
                             for i, (identity, features, label, meta, is_fallback)
                             in enumerate(zip(ids, serialized, classifications, metadata, fallback))]
        return request_values, prediction_values, ids

    @staticmethod
    def _insert_request(connection, request_values, prediction_values):
        previous = connection.execute(
            "SELECT request_id, occurred_at, model_version, config_sha256, status_code, latency_ms, batch_size, "
            "mode, source_request_id "
            "FROM requests WHERE request_id=?", (request_values[0],)).fetchone()
        if previous is not None:
            previous_predictions = connection.execute(
                "SELECT * FROM predictions WHERE request_id=? ORDER BY row_index",
                (request_values[0],)).fetchall()
            if tuple(previous) != request_values or [tuple(p) for p in previous_predictions] != prediction_values:
                raise ValueError("Conflicting request_id retry")
            return False
        connection.execute("INSERT INTO requests "
                           "(request_id, occurred_at, model_version, config_sha256, status_code, latency_ms, batch_size, "
                           "mode, source_request_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", request_values)
        connection.executemany("INSERT INTO predictions "
                               "(prediction_id, request_id, row_index, features, predicted_class, flight_identity, flight_key, fallback) "
                               "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", prediction_values)
        return True

    def record_request(self, *, request_id, occurred_at, model_version, config_sha256,
                       status_code, latency_ms, records=None, classifications=None,
                       flight_identities=None, mode="manual", source_request_id=None, fallback=None,
                       validated=False):
        """Atomically retain one request and its ordered predictions."""
        request_values, prediction_values, ids = self._prepare_request(
            request_id=request_id, occurred_at=occurred_at, model_version=model_version,
            config_sha256=config_sha256, status_code=status_code, latency_ms=latency_ms,
            records=records, classifications=classifications, flight_identities=flight_identities,
            mode=mode, source_request_id=source_request_id, fallback=fallback, validated=validated)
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
    def _last_sequence(connection, table):
        row = connection.execute("SELECT seq FROM sqlite_sequence WHERE name=?", (table,)).fetchone()
        return row[0] if row is not None else 0

    @classmethod
    def _known_sequence(cls, connection, table, sequence):
        if sequence > cls._last_sequence(connection, table):
            raise ValueError("Unknown local sequence")

    def export_requests(self, after_sequence=0, limit=100):
        """Return a page of producer events in delivery order."""
        return list(self.iter_requests(after_sequence, limit))

    def iter_requests(self, after_sequence=0, limit=100):
        """Read requests one at a time so the shipper can bound memory by payload size."""
        after_sequence = self._sequence(after_sequence)
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Export limit must be between 1 and 10000")
        with self._connection() as connection:
            connection.execute("BEGIN")
            self._known_sequence(connection, "requests", after_sequence)
            for row in connection.execute(
                    "SELECT * FROM requests WHERE sequence>? ORDER BY sequence LIMIT ?",
                    (after_sequence, limit)):
                event = dict(row)
                event.pop("batch_size")
                predictions = connection.execute(
                    "SELECT features, predicted_class, flight_identity, fallback FROM predictions "
                    "WHERE request_id=? ORDER BY row_index",
                    (row["request_id"],)).fetchall()
                event["records"] = [json.loads(p["features"]) for p in predictions]
                event["classifications"] = [p["predicted_class"] for p in predictions]
                identities = [json.loads(p["flight_identity"]) if p["flight_identity"] is not None else None
                              for p in predictions]
                if any(identity is not None for identity in identities):
                    event["flight_identities"] = identities
                if any(p["fallback"] for p in predictions):
                    event["fallback"] = [bool(p["fallback"]) for p in predictions]
                yield event

    def iter_labels(self, after_sequence, request_checkpoint, limit):
        """Export the next labels whose parent requests have been acknowledged."""
        with self._connection() as connection:
            self._known_sequence(connection, "label_events", after_sequence)
            for row in connection.execute("""
                SELECT e.sequence, l.*, r.sequence AS request_sequence, r.mode, r.occurred_at
                FROM label_events e JOIN labels l USING(prediction_id)
                JOIN predictions p USING(prediction_id) JOIN requests r USING(request_id)
                WHERE e.sequence>? ORDER BY e.sequence LIMIT ?
            """, (after_sequence, limit)):
                if row["request_sequence"] > request_checkpoint:
                    break  # Skipping this row would acknowledge a label we never sent.
                event = dict(row)
                event.pop("request_sequence")
                event["outcome"] = json.loads(row["outcome"])
                yield event

    def import_requests(self, events, *, labels=None, expired_before=None):
        """Validate producer wire records and import requests before labels in one transaction."""
        if not isinstance(events, list):
            raise ValueError("Expected a list of request events")
        expected = {"request_id", "occurred_at", "model_version", "config_sha256",
                    "status_code", "latency_ms", "records", "classifications"}
        optional = {"flight_identities", "mode", "source_request_id", "fallback"}
        prepared = []
        for event in events:
            if not isinstance(event, dict) or set(event) - optional - {"sequence"} != expected:
                raise ValueError("Invalid request event fields")
            if "sequence" in event:
                if self._sequence(event["sequence"]) == 0:
                    raise ValueError("Producer event sequence must be positive")
            prepared.append(self._prepare_request(**{key: event[key] for key in event.keys() - {"sequence"}}))
        prepared_labels = []
        for event in labels or ():
            if (not isinstance(event, dict) or set(event) - {"sequence"} !=
                    {"prediction_id", "classification", "available_at", "outcome", "mode", "occurred_at"}
                    or event["classification"] not in CLASSES or event["mode"] not in LEADERBOARD_MODES
                    or not isinstance(event["outcome"], dict)):
                raise ValueError("Invalid label event")
            occurred = utc_timestamp(event["occurred_at"])
            available = utc_timestamp(event["available_at"])
            if available < occurred:
                raise ValueError("A label cannot be available before its prediction")
            prepared_labels.append((_text(event["prediction_id"], "prediction_id"), event["classification"],
                                    available, encode_outcome(event["outcome"]), event["mode"], occurred))
        inserted = duplicates = 0
        label_counts = {"inserted": 0, "duplicates": 0, "expired": 0, "conflicts": 0}
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            for request_values, prediction_values, _ids in prepared:
                if self._insert_request(connection, request_values, prediction_values):
                    inserted += 1
                else:
                    duplicates += 1
            for identity, classification, available, outcome, mode, occurred in prepared_labels:
                prediction = self._label_prediction(connection, identity)
                if (prediction is None and expired_before is not None and occurred < expired_before[mode]):
                    label_counts["expired"] += 1
                    continue
                if prediction is None or (prediction["mode"], prediction["occurred_at"]) != (mode, occurred):
                    raise ValueError("Label doesn't match a stored prediction")
                try:
                    changed = self._insert_label(connection, identity, classification, available, outcome)
                except ValueError:
                    label_counts["conflicts"] += 1
                    continue
                label_counts["inserted" if changed else "duplicates"] += 1
        counts = {"inserted": inserted, "duplicates": duplicates}
        return counts if labels is None else {**counts, "labels": label_counts}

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
            self._known_sequence(connection, "label_events" if name.endswith(":labels") else "requests", sequence)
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
            checkpoints = self._delivery_checkpoints(connection, name)
            last_sequence = self._last_sequence(connection, "requests")
            pending = connection.execute(
                "SELECT COUNT(*), MIN(occurred_at) FROM requests WHERE sequence>?", (checkpoints[0],)).fetchone()
            labels = connection.execute(
                "SELECT COUNT(*), MIN(l.available_at) FROM label_events e JOIN labels l USING(prediction_id) "
                "WHERE e.sequence>?", (checkpoints[1],)).fetchone()
        oldest = min((value for value in (pending[1], labels[1]) if value is not None), default=None)
        return {"checkpoint": checkpoints[0], "last_sequence": last_sequence,
                "pending_count": pending[0] + labels[0], "oldest_pending_at": oldest}

    @staticmethod
    def _delivery_checkpoints(connection, name):
        values = dict(connection.execute("SELECT name, sequence FROM checkpoints WHERE name IN (?, ?)",
                                         (name, name + ":labels")))
        return values.get(name, 0), values.get(name + ":labels", 0)

    def prune(self, cutoffs, *, checkpoint_name=None):
        """Remove expired requests in bounded transactions, protecting the producer outbox."""
        deleted = 0
        while True:
            with self._connection() as connection:
                connection.execute("BEGIN IMMEDIATE")
                where = " OR ".join("(r.mode=? AND r.occurred_at<?)" for _ in cutoffs)
                parameters = [value for rule in cutoffs.items() for value in rule]
                if checkpoint_name is not None:
                    where = (f"({where}) AND r.sequence<=? AND NOT EXISTS ("
                             "SELECT 1 FROM predictions p JOIN label_events e USING(prediction_id) "
                             "WHERE p.request_id=r.request_id AND e.sequence>?)")
                    parameters.extend(self._delivery_checkpoints(connection, checkpoint_name))
                ids = [row[0] for row in connection.execute(
                    f"SELECT r.request_id FROM requests r WHERE {where} LIMIT 32", parameters)]
                if not ids:
                    return deleted
                request_filter = "request_id IN (" + ",".join("?" for _ in ids) + ")"
                for table in ("label_events", "labels"):
                    connection.execute(f"DELETE FROM {table} WHERE prediction_id IN "
                                       f"(SELECT prediction_id FROM predictions WHERE {request_filter})", ids)
                connection.execute(f"DELETE FROM predictions WHERE {request_filter}", ids)
                connection.execute(f"DELETE FROM requests WHERE {request_filter}", ids)
                deleted += len(ids)

    def record_outcomes(self, mode, source_id, received_at, classes, outcomes):
        """Apply a leaderboard callback by position and queue each new label atomically.

        None marks a skipped position. Attempts of a different size are conflicts, not partially labelled.
        """
        matched_positions = set()
        counts = {"matched": 0, "inserted": 0, "duplicates": 0, "conflicts": 0}
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            matches = connection.execute("""
                SELECT p.prediction_id, p.row_index, r.batch_size FROM requests r JOIN predictions p USING(request_id)
                WHERE r.mode=? AND r.source_request_id=? AND r.occurred_at<=?
                ORDER BY r.sequence, p.row_index
            """, (mode, source_id, received_at)).fetchall()
            outbox = []
            for identity, index, batch_size in matches:
                if batch_size == len(classes) and classes[index] is None:
                    continue
                counts["matched"] += 1
                if batch_size != len(classes):
                    counts["conflicts"] += 1
                    continue
                matched_positions.add(index)
                try:
                    changed = self._insert_label(connection, identity, classes[index], received_at, outcomes[index])
                except ValueError:
                    counts["conflicts"] += 1
                    continue
                counts["inserted" if changed else "duplicates"] += 1
                if changed:
                    outbox.append((identity,))
            connection.executemany("INSERT INTO label_events (prediction_id) VALUES (?)", outbox)
        return {**counts, "unmatched": len(classes) - classes.count(None) - len(matched_positions)}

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
                prediction = self._label_prediction(connection, identity)
                if prediction is None:
                    raise ValueError("Unknown prediction_id")
                if available_at < prediction["occurred_at"]:
                    raise ValueError("A label cannot be available before its prediction")
                if self._insert_label(connection, identity, label, available_at):
                    inserted += 1
                else:
                    duplicates += 1
        return {"inserted": inserted, "duplicates": duplicates}

    @staticmethod
    def _label_prediction(connection, identity):
        return connection.execute(
            "SELECT r.occurred_at, r.mode FROM predictions p JOIN requests r USING(request_id) "
            "WHERE p.prediction_id=?", (identity,)).fetchone()

    @staticmethod
    def _insert_label(connection, identity, label, available_at, outcome=None):
        previous = connection.execute("SELECT classification, available_at, outcome FROM labels WHERE prediction_id=?",
                                      (identity,)).fetchone()
        if previous is not None:
            if (previous["classification"] != label
                    or (outcome is None and available_at < previous["available_at"])
                    or (outcome is not None and previous["outcome"] not in (None, outcome))):
                raise ValueError("Conflicting label retry")
            if outcome is not None and previous["outcome"] is None:
                connection.execute("UPDATE labels SET outcome=? WHERE prediction_id=?", (outcome, identity))
                return True
            return False
        connection.execute("INSERT INTO labels VALUES (?, ?, ?, ?)", (identity, label, available_at, outcome))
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

    def label_delays(self, *, received_since, observed_before, as_of, mode, model_version=None):
        """Measure recent receipts, including labels for predictions outside the model window."""
        query = """
            SELECT l.available_at, r.occurred_at FROM labels l JOIN predictions p USING(prediction_id)
            JOIN requests r USING(request_id)
            WHERE l.available_at>=? AND l.available_at<=? AND r.occurred_at<? AND r.mode=?
        """
        parameters = [received_since, as_of, observed_before, mode]
        if model_version is not None:
            query += " AND r.model_version=?"
            parameters.append(model_version)
        with self._connection() as connection:
            return [(datetime.fromisoformat(available[:-1]) - datetime.fromisoformat(observed[:-1])).total_seconds()
                    for available, observed in connection.execute(query, parameters)]

    def flight_date_counts(self, *, mode, as_of=None, model_version=None):
        """Count retained predictions by flight date, predicted class and the label known at as_of.

        Rows are streamed and counted here instead of grouped by SQLite: a GROUP BY over the whole
        retention period sorts every row in a temporary file, which outgrew the 64 MB /tmp of the
        production container. Only one counter per distinct group stays in memory.
        """
        if mode not in MODES:
            raise ValueError("Invalid monitoring mode")
        as_of = utc_timestamp(as_of if as_of is not None else datetime.now(timezone.utc))
        clauses, parameters = ["r.mode = ?", "r.occurred_at <= ?"], [mode, as_of]
        if model_version is not None:
            clauses.append("r.model_version = ?")
            parameters.append(_text(model_version, "model_version"))
        query = ("SELECT r.model_version, r.config_sha256, json_extract(p.features, '$.FL_DATE'), p.predicted_class, "
                 "CASE WHEN l.available_at <= ? THEN l.classification END FROM requests r "
                 "JOIN predictions p USING(request_id) LEFT JOIN labels l USING(prediction_id) WHERE "
                 + " AND ".join(clauses))
        with self._connection() as connection:
            counts = Counter(tuple(row) for row in connection.execute(query, [as_of, *parameters]))
        keys = ("model_version", "config_sha256", "flight_date", "predicted_class", "label")
        return [dict(zip(keys, group), count=count) for group, count in counts.items()]

    def snapshot(self, *, start=None, end=None, as_of=None, model_version=None, mode=None, details=True):
        """Read a consistent observation window with only labels known at as_of."""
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
        if mode is not None:
            clauses.append("mode = ?")
            parameters.append(mode)
        where = " AND ".join(clauses)
        with self._connection() as connection:
            connection.execute("BEGIN")
            requests = [dict(row) for row in connection.execute(
                f"SELECT * FROM requests WHERE {where} ORDER BY occurred_at, request_id", parameters)]
            observations = {row["request_id"]: row for row in requests}
            predictions = []
            detail_fields = ", p.prediction_id, p.row_index, p.flight_identity, p.flight_key, l.outcome" if details else ""
            order = " ORDER BY r.occurred_at, p.request_id, p.row_index" if details else ""
            for row in connection.execute(
                    "SELECT p.request_id, p.features, p.predicted_class, p.fallback, "
                    "l.classification, l.available_at" + detail_fields + " FROM predictions p "
                    f"JOIN (SELECT * FROM requests WHERE {where}) r USING(request_id) "
                    "LEFT JOIN labels l USING(prediction_id)" + order, parameters):
                visible = row["available_at"] is not None and row["available_at"] <= as_of
                observed = observations[row["request_id"]]
                prediction = {
                    "occurred_at": observed["occurred_at"], "model_version": observed["model_version"],
                    "config_sha256": observed["config_sha256"], "features": json.loads(row["features"]),
                    "predicted_class": row["predicted_class"], "fallback": bool(row["fallback"]),
                    "label": row["classification"] if visible else None,
                    "label_available_at": row["available_at"] if visible else None,
                }
                if details:
                    prediction.update(prediction_id=row["prediction_id"], request_id=observed["request_id"],
                                      source_request_id=observed["source_request_id"],
                                      row_index=row["row_index"], mode=observed["mode"],
                                      flight_identity=json.loads(row["flight_identity"]) if row["flight_identity"] else None,
                                      flight_key=row["flight_key"],
                                      outcome=json.loads(row["outcome"]) if visible and row["outcome"] else None)
                predictions.append(prediction)
        return {"requests": requests, "predictions": predictions}
