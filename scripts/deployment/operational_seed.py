"""Use a verified historical seed without inserting synthetic monitoring events."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from flask import jsonify, request
from laia_flights.features import fingerprint
from laia_flights.monitoring.store import utc_timestamp
from laia_operational.monitoring import OperationalMonitoringStore
from scripts.deployment.release import file_sha256


class SeededOperationalStore(OperationalMonitoringStore):
    """Combine a separately verified seed with received operational callbacks."""

    def __init__(self, monitor, *, config, timezones, seed, expected_sha256,
                 trusted_report_sha256, activated_at=None):
        seed = Path(seed)
        if (seed.is_symlink() or not seed.is_file()
                or not isinstance(expected_sha256, str)
                or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None
                or file_sha256(seed) != expected_sha256):
            raise ValueError("History seed checksum mismatch")
        with closing(sqlite3.connect(seed.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("History seed database failed integrity check")
            row = db.execute("SELECT metadata FROM seed_metadata").fetchone()
            if row is None:
                raise ValueError("History seed metadata is missing")
            metadata = json.loads(row[0])
        if (metadata.get("version") != 1
                or metadata.get("kind") != "simulated_bts_operational_seed"
                or metadata.get("feature_config_sha256") != fingerprint(config)
                or metadata.get("airport_timezone_sha256") != timezones.sha256
                or metadata.get("trusted_report_sha256") != trusted_report_sha256):
            raise ValueError("History seed does not match the candidate")
        cutoff = datetime.fromisoformat(metadata["as_of"].replace("Z", "+00:00"))
        if cutoff.tzinfo is None or cutoff.utcoffset() is None:
            raise ValueError("History seed cutoff requires a timezone")
        if cutoff.utcoffset().total_seconds() != 0 or cutoff.time().isoformat() != "00:00:00":
            raise ValueError("History seed cutoff must be UTC midnight")
        if file_sha256(seed) != expected_sha256:
            raise ValueError("History seed changed during verification")
        super().__init__(monitor, config=config, timezones=timezones)
        self.seed_path = seed.resolve()
        self.seed_sha256 = expected_sha256
        self.seed_cutoff = cutoff.date()
        activation = utc_timestamp(activated_at or datetime.now(timezone.utc))
        if activation < utc_timestamp(cutoff):
            raise ValueError("History seed cannot activate before its cutoff")
        with monitor._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS operational_seed_activation (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                seed_sha256 TEXT NOT NULL, activated_at TEXT NOT NULL
            )""")
            saved = db.execute("SELECT seed_sha256, activated_at FROM operational_seed_activation").fetchone()
            if saved is None:
                db.execute("INSERT INTO operational_seed_activation VALUES (1, ?, ?)",
                           (expected_sha256, activation))
                self.seed_activated_at = activation
            else:
                if saved["seed_sha256"] != expected_sha256:
                    raise ValueError("Existing operational database is bound to another history seed")
                if activated_at is not None and saved["activated_at"] != activation:
                    raise ValueError("History seed activation time differs")
                self.seed_activated_at = saved["activated_at"]

    def received_history(self, mode, flight_date, received_before, *, max_rows,
                         earliest_event_at=None, latest_event_at=None):
        rows = super().received_history(
            mode, flight_date, received_before, max_rows=max_rows,
            earliest_event_at=earliest_event_at, latest_event_at=latest_event_at,
        )
        if mode != "live" or self.seed_activated_at >= utc_timestamp(received_before):
            return rows
        if flight_date < self.seed_cutoff:
            raise ValueError("Request predates the history seed cutoff")
        lower = utc_timestamp(earliest_event_at) if earliest_event_at is not None else "0001-01-01"
        upper = utc_timestamp(latest_event_at) if latest_event_at is not None else "9999-12-31"
        if file_sha256(self.seed_path) != self.seed_sha256:
            raise ValueError("History seed checksum mismatch")
        with closing(sqlite3.connect(self.seed_path.as_uri() + "?mode=ro", uri=True)) as db:
            seeded = db.execute(
                "SELECT instance, outcome, label FROM events WHERE arrival_at>=? AND arrival_at<? "
                "AND flight_date<? ORDER BY arrival_at, identity LIMIT ?",
                (lower, upper, flight_date.isoformat(), max_rows + 1),
            ).fetchall()
        if file_sha256(self.seed_path) != self.seed_sha256:
            raise ValueError("History seed changed during history lookup")
        if len(rows) + len(seeded) > max_rows:
            raise ValueError("Received history exceeds the configured row limit")
        rows.extend({"request_id": "verified-seed", "position": index,
                     "instance": json.loads(instance), "outcome": json.loads(outcome),
                     "label": label, "received_at": self.seed_activated_at}
                    for index, (instance, outcome, label) in enumerate(seeded))
        return rows


def require_unseeded_store(monitor):
    """Prevent accidentally restarting a seeded database without its seed."""
    with monitor._connection() as db:
        table = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='operational_seed_activation'"
        ).fetchone()
        if table and db.execute("SELECT 1 FROM operational_seed_activation LIMIT 1").fetchone():
            raise ValueError("Existing operational database requires its configured history seed")


def install_seed_cutoff_guard(app, cutoff, config):
    """Prevent mixed-date batches from using a seed created after a target date."""
    @app.before_request
    def validate_seed_cutoff():
        if request.method != "POST" or request.path != "/classify":
            return None
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or payload.get("mode") != "live":
            return None
        instances = payload.get("instances")
        if not isinstance(instances, list):
            return None
        for instance in instances:
            if not isinstance(instance, dict):
                continue
            names = ("FL_DATE", *config["fields"]["FL_DATE"].get("aliases", ()))
            for name in names:
                day = instance.get(name)
                if not isinstance(day, str):
                    continue
                try:
                    parsed = datetime.fromisoformat(day).date()
                except ValueError:
                    continue
                if parsed < cutoff:
                    return jsonify(error="history_seed_after_flight_date"), 400
        return None
