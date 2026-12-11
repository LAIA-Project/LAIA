"""Use the monitoring database as the durable operational history source."""
from datetime import date
from copy import deepcopy
import hashlib
import json

from laia_flights.monitoring.identity import extract_flight_identity
from laia_flights.features import fingerprint
from laia_flights.monitoring.store import (
    FEATURES, LEADERBOARD_MODES, MonitoringStore, parse_source_request_id, utc_timestamp,
)
from laia_operational.ledger import _INPUT_FIELDS, _encoded, _filtered
from laia_operational.ingestion import received_events


class OperationalMonitoringStore:
    """Keep predictions, callback history and monitoring in one database."""

    def __init__(self, monitor, *, config, timezones):
        if not isinstance(monitor, MonitoringStore):
            raise ValueError("An initialized monitoring store is required")
        if monitor.history_outbox_enabled():
            raise ValueError("Operational serving requires a monitoring store without the legacy history outbox")
        self.monitor = monitor
        self.config = deepcopy(config)
        self.timezones = timezones
        with monitor._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            tables = {row["name"] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name IN "
                "('operational_requests', 'operational_metadata', 'operational_events')"
            )}
            if ("operational_requests" in tables
                    and db.execute("SELECT 1 FROM operational_requests LIMIT 1").fetchone()
                    and tables != {"operational_requests", "operational_metadata", "operational_events"}):
                raise ValueError("Existing operational history requires an explicit index migration")
            db.execute("""CREATE TABLE IF NOT EXISTS operational_requests (
                request_id TEXT PRIMARY KEY REFERENCES requests(request_id) ON DELETE CASCADE, digest TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS operational_metadata (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), config_sha256 TEXT NOT NULL,
                timezone_sha256 TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS operational_events (
                prediction_id TEXT PRIMARY KEY REFERENCES predictions(prediction_id) ON DELETE CASCADE,
                arrival_at TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS operational_events_arrival ON operational_events(arrival_at)")
            metadata = db.execute(
                "SELECT config_sha256, timezone_sha256 FROM operational_metadata WHERE singleton=1"
            ).fetchone()
            identity = (fingerprint(config), timezones.sha256)
            if metadata is None:
                if db.execute("SELECT 1 FROM operational_requests LIMIT 1").fetchone():
                    raise ValueError("Existing operational history requires an explicit index migration")
                db.execute("INSERT INTO operational_metadata VALUES (1, ?, ?)", identity)
            elif tuple(metadata) != identity:
                raise ValueError("Operational database configuration or timezone mapping differs")

    @staticmethod
    def _request_id(mode, source_id):
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        source_id = parse_source_request_id(source_id)
        request_id = "operational-" + hashlib.sha256(_encoded([mode, source_id]).encode()).hexdigest()
        return request_id, source_id

    @classmethod
    def _identity(cls, mode, source_id, instances):
        request_id, source_id = cls._request_id(mode, source_id)
        if not isinstance(instances, list) or not instances:
            raise ValueError("A nonempty instance list is required")
        selected = [_filtered(row, _INPUT_FIELDS) for row in instances]
        digest = hashlib.sha256(_encoded(selected).encode()).hexdigest()
        return request_id, source_id, selected, digest

    @staticmethod
    def _existing(db, request_id, digest, count):
        existing = db.execute(
            "SELECT digest FROM operational_requests WHERE request_id=?", (request_id,)
        ).fetchone()
        if existing is None:
            return None
        if existing["digest"] != digest:
            raise ValueError("Request ID conflicts with existing flight inputs")
        rows = db.execute(
            "SELECT row_index, predicted_class FROM predictions WHERE request_id=? ORDER BY row_index", (request_id,)
        ).fetchall()
        if [row["row_index"] for row in rows] != list(range(count)):
            raise ValueError("Stored operational request has incomplete predictions")
        return [row["predicted_class"] for row in rows]

    def existing(self, mode, source_id, instances):
        request_id, _, selected, digest = self._identity(mode, source_id, instances)
        with self.monitor._connection() as db:
            return self._existing(db, request_id, digest, len(selected))

    def record_request(self, mode, source_id, instances, classifications, received_at, *,
                       model_version, config_sha256, latency_ms, fallback):
        request_id, source_id, selected, digest = self._identity(mode, source_id, instances)
        records, identities = [], []
        for row in selected:
            records.append({key: value for key, value in row.items() if key in FEATURES and value is not None})
            try:
                identities.append(extract_flight_identity(row, required=True))
            except ValueError:
                identities.append(None)
        values, predictions, _ = self.monitor._prepare_request(
            request_id=request_id, occurred_at=received_at, model_version=model_version,
            config_sha256=config_sha256, status_code=200, latency_ms=latency_ms,
            records=records, classifications=classifications, flight_identities=identities,
            mode=mode, source_request_id=source_id, fallback=fallback,
        )
        with self.monitor._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            saved = self._existing(db, request_id, digest, len(selected))
            if saved is not None:
                return {"inserted": False, "classifications": saved}
            self.monitor._insert_request(db, values, predictions)
            db.execute("INSERT INTO operational_requests VALUES (?, ?)", (request_id, digest))
        return {"inserted": True, "classifications": list(classifications)}

    def record_outcomes(self, mode, source_id, received_at, classes, outcomes):
        """Store valid callback positions with monitoring events in one transaction."""
        request_id, _ = self._request_id(mode, source_id)
        receipt = utc_timestamp(received_at)
        if not isinstance(classes, list) or not isinstance(outcomes, list) or len(classes) != len(outcomes):
            raise ValueError("Aligned callback positions are required")
        counts = {"matched": 0, "inserted": 0, "duplicates": 0, "conflicts": 0,
                  "unmatched": 0, "history_indexed": 0, "history_excluded": 0}
        with self.monitor._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            request = db.execute(
                "SELECT batch_size FROM requests r JOIN operational_requests o USING(request_id) "
                "WHERE r.request_id=? AND r.occurred_at<=?", (request_id, receipt),
            ).fetchone()
            eligible = sum(label is not None for label in classes)
            if request is None:
                counts["unmatched"] = eligible
                return counts
            if request["batch_size"] != len(classes):
                counts["conflicts"] = eligible
                return counts
            predictions = db.execute(
                "SELECT prediction_id, row_index, features, flight_identity FROM predictions "
                "WHERE request_id=? ORDER BY row_index",
                (request_id,),
            ).fetchall()
            if [prediction["row_index"] for prediction in predictions] != list(range(len(classes))):
                raise ValueError("Stored operational request has incomplete predictions")
            for prediction in predictions:
                index = prediction["row_index"]
                label, outcome = classes[index], outcomes[index]
                if label is None:
                    continue
                counts["matched"] += 1
                try:
                    inserted = self.monitor._insert_label(
                        db, prediction["prediction_id"], label, receipt, outcome,
                    )
                except ValueError:
                    counts["conflicts"] += 1
                    continue
                if inserted:
                    db.execute("INSERT OR IGNORE INTO label_events (prediction_id) VALUES (?)",
                               (prediction["prediction_id"],))
                    identity = prediction["flight_identity"]
                    if identity is None:
                        counts["history_excluded"] += 1
                    else:
                        instance = json.loads(prediction["features"])
                        instance.update(json.loads(identity))
                        arrivals, _, _ = received_events([{
                            "instance": instance, "outcome": json.loads(outcome),
                            "label": label, "received_at": receipt,
                        }], mode, self.config, self.timezones)
                        if arrivals:
                            db.execute(
                                "INSERT INTO operational_events VALUES (?, ?) "
                                "ON CONFLICT(prediction_id) DO UPDATE SET arrival_at=excluded.arrival_at",
                                (prediction["prediction_id"], utc_timestamp(arrivals[0].arrival.arrived_at)),
                            )
                            counts["history_indexed"] += 1
                        else:
                            counts["history_excluded"] += 1
                counts["inserted" if inserted else "duplicates"] += 1
        return counts

    def received_history(self, mode, flight_date, received_before, *, max_rows,
                         earliest_event_at=None, latest_event_at=None):
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        if type(flight_date) is not date or type(max_rows) is not int or max_rows < 1:
            raise ValueError("A flight date and positive history-row limit are required")
        receipt = utc_timestamp(received_before)
        lower = utc_timestamp(earliest_event_at) if earliest_event_at is not None else "0001-01-01"
        upper = utc_timestamp(latest_event_at) if latest_event_at is not None else "9999-12-31"
        if lower >= upper:
            raise ValueError("Event-time bounds must be increasing")
        with self.monitor._connection() as db:
            rows = db.execute("""
                SELECT r.source_request_id, p.row_index, p.features, p.flight_identity,
                       l.classification, l.outcome, l.available_at
                FROM operational_events e INDEXED BY operational_events_arrival
                CROSS JOIN labels l ON l.prediction_id=e.prediction_id
                JOIN predictions p USING(prediction_id)
                JOIN requests r USING(request_id)
                JOIN operational_requests o ON o.request_id = r.request_id
                WHERE r.mode=? AND l.available_at<? AND p.flight_identity IS NOT NULL
                  AND json_extract(p.features, '$.FL_DATE')<?
                  AND e.arrival_at>=? AND e.arrival_at<?
                ORDER BY l.available_at, r.sequence, p.row_index LIMIT ?
            """, (mode, receipt, flight_date.isoformat(), lower, upper, max_rows + 1)).fetchall()
        if len(rows) > max_rows:
            raise ValueError("Received history exceeds the configured row limit")
        result = []
        for row in rows:
            instance = json.loads(row["features"])
            instance.update(json.loads(row["flight_identity"]))
            result.append({
                "request_id": row["source_request_id"], "position": row["row_index"],
                "instance": instance, "label": row["classification"],
                "outcome": json.loads(row["outcome"]) if row["outcome"] is not None else {},
                "received_at": row["available_at"],
            })
        return result
