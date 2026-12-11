"""Explicitly operate model-bound history replay and audited blocked-event retries."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
from threading import Event

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.features.history_events import HistoryEventStore, SCHEMA_VERSION as HISTORY_SCHEMA
from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.history_replay import HistoryReplayWorker
from laia_flights.monitoring.store import MonitoringStore, SCHEMA_VERSION
from laia_flights.serving.history import HistoryServing
from scripts.training.history_seed import verify_history_release


def _existing(path):
    if path.is_symlink() or not path.is_file() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("An existing non-symlink regular file is required")
    return path


def _open_release(args):
    features = load_config(args.features)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
    monitor_path = _existing(args.monitor_db)
    paths = {mode: _existing(getattr(args, mode + "_history")) for mode in ("live", "sandbox")}
    if len({path.resolve() for path in (monitor_path, *paths.values())}) != 3:
        raise ValueError("Monitoring, live and sandbox databases must be distinct")
    stores = {mode: HistoryEventStore(path, namespace=mode, create=False) for mode, path in paths.items()}
    pins = {mode: getattr(args, mode + "_seed_sha256") for mode in stores}
    releases = {mode: verify_history_release(
        store, args.bundle, args.model, features, expected_seed_sha256=pins[mode])
        for mode, store in stores.items()}
    binding = releases["live"]["model"]
    if releases["sandbox"]["model"] != binding:
        raise ValueError("Replay stores must match the same verified model release")
    manifest = json.loads((args.bundle / "manifest.json").read_text())
    finalist = next(item for item in manifest["finalists"] if item["model"] == args.model)
    config = next(item["configuration"] for item in finalist["members"]
                  if item["seed"] == binding["seed"])
    context = HistoryServing(stores, zones, model_binding=binding, seed_sha256=pins)
    context.check_ready(config, datetime.now(timezone.utc))
    monitor = MonitoringStore(monitor_path, create=False)
    return monitor, context, config


def _open_ingestor(args):
    monitor, context, config = _open_release(args)
    return HistoryIngestor(
        monitor, context.stores, context.timezones,
        history_validator=lambda mode, db: context._verify(db, mode, config, datetime.now(timezone.utc)))


def _run_worker(worker):
    stop = Event()
    handlers = {sig: signal.signal(sig, lambda *_: stop.set()) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        worker.run(stop)
    finally:
        for sig, handler in handlers.items():
            signal.signal(sig, handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    replay = commands.add_parser("replay", help="Recover immediately, then poll until stopped")
    retry = commands.add_parser("remediate", help="Create an audited retry at current UTC receipt time")
    status = commands.add_parser("status", help="Inspect queue counts and bounded blocked-event diagnostics")
    backup = commands.add_parser("backup", help="Capture all three databases with a bounded writer pause")
    verify = commands.add_parser("verify-backup", help="Validate a checksum-pinned recovery archive")
    restore = commands.add_parser("restore-backup", help="Restore only into a new directory; never activate")
    schema = commands.add_parser("schema-plan", help="Read-only schema admission; no migration or activation")
    capture = commands.add_parser("capture-receipts", help="Snapshot surviving monitoring receipts; no final cutover")
    reconcile = commands.add_parser("reconcile-receipts", help="Recover old histories with a pinned surviving ledger")
    for command in (replay, retry, status, backup, capture):
        command.add_argument("--monitor-db", type=Path, required=True)
    for command in (replay, backup):
        for mode in ("live", "sandbox"):
            command.add_argument("--" + mode + "-history", type=Path, required=True)
            command.add_argument("--" + mode + "-seed-sha256", required=True)
        command.add_argument("--bundle", type=Path, required=True)
        command.add_argument("--model", required=True)
        command.add_argument("--features", type=Path, default=Path("configs/flight_features.json"))
        command.add_argument("--airport-timezones", type=Path, required=True)
        command.add_argument("--airport-source-sha256", required=True)
    replay.add_argument("--batch-size", type=int, default=100)
    replay.add_argument("--max-batches", type=int, default=10)
    replay.add_argument("--interval-seconds", type=float, default=5)
    replay.add_argument("--once", action="store_true", help="One bounded tick, not an unbounded drain")
    retry.add_argument("--sequence", type=int, required=True)
    retry.add_argument("--operation-id", required=True)
    retry.add_argument("--actor", required=True)
    retry.add_argument("--reason", required=True)
    status.add_argument("--after-sequence", type=int, default=0)
    status.add_argument("--limit", type=int, default=100)
    backup.add_argument("--output", type=Path, required=True)
    backup.add_argument("--max-pause-seconds", type=float, default=5)
    for command in (verify, restore, schema):
        command.add_argument("--backup", type=Path, required=True)
        command.add_argument("--backup-sha256", required=True)
    restore.add_argument("--output", type=Path, required=True)
    schema.add_argument("--destination", type=Path, required=True)
    schema.add_argument("--monitor-schema", type=int, default=SCHEMA_VERSION)
    schema.add_argument("--history-schema", type=int, default=HISTORY_SCHEMA)
    capture.add_argument("--output", type=Path, required=True)
    capture.add_argument("--max-seconds", type=float, default=5)
    reconcile.add_argument("--backup", type=Path, required=True)
    reconcile.add_argument("--backup-sha256", required=True)
    reconcile.add_argument("--receipts", type=Path, required=True)
    reconcile.add_argument("--receipts-sha256", required=True)
    reconcile.add_argument("--airport-timezones", type=Path, required=True)
    reconcile.add_argument("--airport-source-sha256", required=True)
    reconcile.add_argument("--output", type=Path, required=True)
    reconcile.add_argument("--max-events", type=int, default=10000)
    args = parser.parse_args()
    if args.operation in {"capture-receipts", "reconcile-receipts"}:
        from laia_flights.monitoring.history_reconciliation import (
            capture_history_receipts, reconcile_history_receipts,
        )
        if args.operation == "capture-receipts":
            result = capture_history_receipts(args.monitor_db, args.output, max_seconds=args.max_seconds)
        else:
            zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
            result = reconcile_history_receipts(
                args.backup, args.receipts, args.output, expected_sha256=args.backup_sha256,
                receipts_sha256=args.receipts_sha256, timezones=zones, max_events=args.max_events)
        print(json.dumps(result, indent=2))
        return 0
    if args.operation in {"backup", "verify-backup", "restore-backup", "schema-plan"}:
        from laia_flights.monitoring.history_backup import (
            create_history_backup, plan_history_schema_change, restore_history_backup, verify_history_backup,
        )
        if args.operation == "backup":
            monitor, context, config = _open_release(args)
            result = create_history_backup(monitor, context, config, args.output,
                                           max_pause_seconds=args.max_pause_seconds)
        elif args.operation == "verify-backup":
            result = verify_history_backup(args.backup, expected_sha256=args.backup_sha256)
        elif args.operation == "schema-plan":
            result = plan_history_schema_change(
                args.backup, args.destination, expected_sha256=args.backup_sha256,
                monitor_version=args.monitor_schema, history_version=args.history_schema)
        else:
            result = restore_history_backup(args.backup, args.output, expected_sha256=args.backup_sha256)
        print(json.dumps(result, indent=2))
        return 0
    if args.operation == "replay":
        worker = HistoryReplayWorker(_open_ingestor(args), batch_size=args.batch_size,
                                     max_batches=args.max_batches, interval_seconds=args.interval_seconds)
        if args.once:
            result = worker.tick()
            print(json.dumps(result, indent=2))
            return 1 if result["retry"] else 2 if result["blocked"] else 0
        _run_worker(worker)
        return 0
    monitor = MonitoringStore(_existing(args.monitor_db), create=False)
    if not monitor.history_outbox_enabled():
        raise ValueError("History outbox is not enabled")
    if args.operation == "remediate":
        result = monitor.remediate_history_event(
            args.sequence, operation_id=args.operation_id, actor=args.actor,
            reason=args.reason, requested_at=datetime.now(timezone.utc))
    else:
        fields = ("sequence", "event_id", "mode", "reason", "received_at")
        result = dict(counts=monitor.history_outbox_status(),
                      blocked_counts_include_retained_originals=True,
                      blocked=[{key: event[key] for key in fields} for event in monitor.history_outbox_events(
                          state="blocked", after_sequence=args.after_sequence, limit=args.limit)])
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
