"""Reconcile a pinned surviving ledger into older histories; never activate stores."""
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic

from laia_flights.checkpoint import canonical, file_digest
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring.history_backup import (
    FILES, _check_audits, _new_path, _publish, _readonly, _sync, _sync_directory,
    _unpack, _validate, _write,
)
from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.store import (
    CLASSES, HISTORY_OUTBOX_TABLES, MODES, SCHEMA_VERSION, MonitoringStore,
    backup_database, check_history_outbox_schema, check_schema, utc_timestamp,
)
from laia_flights.serving.history import HistoryServing


def _existing(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("An existing non-symlink monitoring database is required")
    return path


def _monitor_summary(path):
    with _readonly(path) as db:
        if (check_schema(db) != SCHEMA_VERSION
                or db.execute("PRAGMA journal_mode").fetchone()[0] != "delete"
                or db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                or db.execute("PRAGMA foreign_key_check").fetchone() is not None):
            raise ValueError("Receipt snapshot must be an intact standalone monitoring database")
        check_history_outbox_schema(db)
        _check_audits(db)
        for mode, label, received, scheduled, source, state, reason in db.execute(
                "SELECT mode, classification, received_at, scheduled_local, timezone_source, state, reason "
                "FROM history_outbox"):
            if (mode not in MODES or label not in CLASSES or state not in {"pending", "blocked", "applied"}
                    or (mode not in {"live", "sandbox"} and state != "blocked")
                    or (scheduled is None) != (source is None)
                    or (state == "applied" and scheduled is None)
                    or (received is None and (state != "blocked" or reason != "pre_activation_receipt_time_unknown"))
                    or (received is not None and received != utc_timestamp(received))):
                raise ValueError("Invalid receipt snapshot event")
        return dict(
            producer_id=db.execute("SELECT producer_id FROM history_outbox_metadata").fetchone()[0],
            highwater=db.execute("SELECT COALESCE(MAX(sequence), 0) FROM history_outbox").fetchone()[0],
            counts={state: count for state, count in db.execute(
                "SELECT state, COUNT(*) FROM history_outbox GROUP BY state")})


def capture_history_receipts(source, destination, *, max_seconds=5):
    """Capture a consistent online ledger snapshot, not an assurance of final cutover."""
    source, destination = _existing(source), _new_path(destination)
    if (type(max_seconds) not in (int, float) or not math.isfinite(max_seconds)
            or not 0 < max_seconds <= 300):
        raise ValueError("Receipt snapshot copy budget must be positive and at most 300 seconds")
    with TemporaryDirectory(prefix=".history-receipts-", dir=destination.parent) as temp:
        snapshot = Path(temp) / "monitor.sqlite3"
        backup_database(source, snapshot, deadline=monotonic() + max_seconds)
        summary = _monitor_summary(snapshot)
        _sync(snapshot)
        checksum = file_digest(snapshot)
        os.link(snapshot, destination)
        _sync_directory(destination.parent)
    return dict(sha256=checksum, **summary, completed_at=utc_timestamp(datetime.now(timezone.utc)),
                post_snapshot_receipts_included=False, activation_permitted=False)


def _copy_receipts(source, destination, expected_sha256):
    source = _existing(source)
    if not isinstance(expected_sha256, str) or re.fullmatch(r"[a-f0-9]{64}", expected_sha256) is None:
        raise ValueError("A trusted receipt snapshot SHA-256 is required")
    _write(destination, b"")
    with source.open("rb") as reader, destination.open("wb") as writer:
        shutil.copyfileobj(reader, writer, length=1024 * 1024)
    if file_digest(destination) != expected_sha256:
        raise ValueError("Receipt snapshot checksum mismatch")
    return _monitor_summary(destination)


def _check_lineage(newer, older):
    immutable = set(HISTORY_OUTBOX_TABLES["history_outbox"].split()) - {
        "state", "reason", "received_at", "scheduled_local", "timezone_source"}
    same = " OR ".join(f"o.{name} IS NOT n.{name}" for name in sorted(immutable))
    with _readonly(newer) as db:
        db.execute("ATTACH DATABASE ? AS older", (older.resolve().as_uri() + "?mode=ro",))
        if db.execute("""
            SELECT 1 FROM history_outbox_metadata n, older.history_outbox_metadata o
            WHERE n.producer_id IS NOT o.producer_id
        """).fetchone() is not None:
            raise ValueError("Receipt snapshot producer differs from backup")
        if db.execute(f"""
            SELECT 1 FROM older.history_outbox o LEFT JOIN history_outbox n USING(sequence)
            WHERE n.sequence IS NULL OR {same}
              OR (o.received_at IS NOT NULL AND o.received_at IS NOT n.received_at)
              OR (o.scheduled_local IS NOT NULL AND
                  (o.scheduled_local IS NOT n.scheduled_local OR o.timezone_source IS NOT n.timezone_source))
              OR (o.state='applied' AND n.state!='applied')
              OR (o.state='blocked' AND
                  NOT (o.reason IS 'pre_activation_receipt_time_unknown' AND o.received_at IS NULL
                       AND n.received_at IS NOT NULL) AND
                  (o.state IS NOT n.state OR o.reason IS NOT n.reason))
            LIMIT 1
        """).fetchone() is not None:
            raise ValueError("Receipt snapshot is missing or contradicts backup receipts")
        fields = HISTORY_OUTBOX_TABLES["history_remediations"].split()
        different = " OR ".join(f"o.{name} IS NOT n.{name}" for name in fields)
        if db.execute(f"""
            SELECT 1 FROM older.history_remediations o
            LEFT JOIN history_remediations n USING(operation_id)
            WHERE n.operation_id IS NULL OR {different} LIMIT 1
        """).fetchone() is not None:
            raise ValueError("Receipt snapshot is missing or contradicts backup audits")


def reconcile_history_receipts(archive, receipts, destination, *, expected_sha256,
                               receipts_sha256, timezones, max_events=10000):
    """Stage old histories plus the surviving ledger; completion never permits activation."""
    destination = _new_path(destination)
    if type(max_events) is not int or not 1 <= max_events <= 100000:
        raise ValueError("Reconciliation replay budget must be between 1 and 100000 events")
    with TemporaryDirectory(prefix=".history-reconcile-", dir=destination.parent) as temp:
        directory = Path(temp)
        manifest = _unpack(archive, directory, expected_sha256)
        snapshot = directory / "surviving.sqlite3"
        summary = _copy_receipts(receipts, snapshot, receipts_sha256)
        _check_lineage(snapshot, directory / FILES["monitor"])
        shutil.copyfile(snapshot, directory / FILES["monitor"])
        monitor = MonitoringStore(directory / FILES["monitor"], create=False)
        stores = {mode: HistoryEventStore(directory / FILES[mode], namespace=mode, create=False)
                  for mode in ("live", "sandbox")}
        config = manifest["configuration"]
        history = HistoryServing(stores, timezones, model_binding=manifest["model_binding"],
                                 seed_sha256=manifest["seed_sha256"])
        history.check_ready(config, datetime.now(timezone.utc))
        with closing(sqlite3.connect(monitor.path)) as db, db:
            for mode in stores:
                db.execute(f"ATTACH DATABASE ? AS {mode}", (str(stores[mode].path),))
                db.execute(f"""
                    UPDATE history_outbox SET state='pending', reason=NULL
                    WHERE state='applied' AND mode=? AND NOT EXISTS
                        (SELECT 1 FROM {mode}.receipts r WHERE r.event_id=history_outbox.event_id)
                """, (mode,))
            replay_count = db.execute("SELECT COUNT(*) FROM history_outbox WHERE state='pending'").fetchone()[0]
            if replay_count > max_events:
                raise ValueError("Reconciliation replay budget exceeded; no destination published")
        ingestor = HistoryIngestor(
            monitor, stores, timezones, initialize_outbox=False,
            history_validator=lambda mode, db: history._verify(db, mode, config, datetime.now(timezone.utc)))
        totals = dict(applied=0, blocked=0, retry=0)
        for _ in range((replay_count + 999) // 1000):
            with _readonly(monitor.path) as db:
                db.row_factory = sqlite3.Row
                db.execute("ATTACH DATABASE ? AS surviving", (snapshot.resolve().as_uri() + "?mode=ro",))
                # Restore accepted truth first; within it, admit the earliest receipt first.
                events = db.execute("""
                    SELECT r.* FROM history_outbox r JOIN surviving.history_outbox s USING(event_id)
                    WHERE r.state='pending'
                    ORDER BY CASE s.state WHEN 'applied' THEN 0 ELSE 1 END, r.received_at, r.sequence
                    LIMIT 1000
                """).fetchall()
            counts = ingestor._replay_events([dict(event) for event in events])
            for key, value in counts.items():
                totals[key] += value
            if counts["retry"]:
                raise OSError("Reconciliation storage failure; no destination published")
        with _readonly(monitor.path) as db:
            db.execute("ATTACH DATABASE ? AS surviving", (snapshot.resolve().as_uri() + "?mode=ro",))
            if db.execute("""
                SELECT 1 FROM surviving.history_outbox s JOIN history_outbox r USING(event_id)
                WHERE s.state='applied' AND r.state!='applied' LIMIT 1
            """).fetchone() is not None:
                raise ValueError("Previously applied receipts could not be reconstructed")
        if monitor.history_outbox_status()["pending"]:
            raise ValueError("Reconciliation left pending receipts; no destination published")
        reconciled = deepcopy(manifest)
        reconciled["captured_at"] = utc_timestamp(datetime.now(timezone.utc))
        reconciled["files"] = {
            name: dict(sha256=file_digest(directory / name), bytes=(directory / name).stat().st_size)
            for name in FILES.values()}
        _validate(directory, reconciled)
        result = dict(version=1, kind="history_receipt_reconciliation", backup_sha256=expected_sha256,
                      receipts_sha256=receipts_sha256, source_snapshot=summary, replayed=totals,
                      final_counts=monitor.history_outbox_status(), manifest=reconciled,
                      activation_permitted=False, post_snapshot_receipts_reconciled=False)
        _write(directory / "reconciliation.json", canonical(result).encode())
        _publish(directory, destination, "reconciliation.json")
    return result
