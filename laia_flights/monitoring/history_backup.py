"""Coordinated, checksum-pinned SQLite backups; never activate restored stores."""
from contextlib import ExitStack, closing
from copy import deepcopy
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic
import zipfile

from laia_flights.checkpoint import canonical, digest, file_digest
from laia_flights.features import validate_config
from laia_flights.features.history_events import (
    SCHEMA_VERSION as HISTORY_SCHEMA, check_history_schema, read_seed_metadata,
)
from laia_flights.monitoring.store import (
    SCHEMA_VERSION, backup_database, check_history_outbox_schema, check_schema, utc_timestamp,
)

FILES = {"monitor": "monitor.sqlite3", "live": "live.sqlite3", "sandbox": "sandbox.sqlite3"}


def _new_path(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Recovery destination already exists: {path}")
    if not path.parent.is_dir() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("An existing non-symlink parent directory is required")
    return path


def _readonly(path):
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True))


def _sync(path):
    with path.open("rb") as stream:
        os.fsync(stream.fileno())


def _sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _write(path, data):
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _check_audits(db):
    if db.execute("""
        SELECT 1 FROM history_remediations a
        LEFT JOIN history_outbox o ON o.sequence=a.original_sequence
        LEFT JOIN history_outbox r ON r.sequence=a.replacement_sequence
        WHERE o.sequence IS NULL OR r.sequence IS NULL OR o.state!='blocked'
          OR r.mode IS NOT o.mode OR r.classification IS NOT o.classification
          OR r.flight_identity IS NOT o.flight_identity OR r.features IS NOT o.features
          OR r.outcome_context IS NOT o.outcome_context OR r.received_at IS NOT a.requested_at
          OR o.received_at IS NULL OR a.requested_at<o.received_at
        LIMIT 1
    """).fetchone() is not None:
        raise ValueError("Backup remediation audit is inconsistent")


def _publish(directory, destination, marker):
    destination.mkdir(mode=0o700)
    for name in FILES.values():
        _sync(directory / name)
        os.link(directory / name, destination / name)
    _sync_directory(destination)
    os.link(directory / marker, destination / marker)
    _sync_directory(destination)
    _sync_directory(destination.parent)


def _validate(directory, manifest):
    if (not isinstance(manifest, dict) or manifest.get("version") != 1
            or manifest.get("kind") != "coordinated_history_backup"
            or set(manifest["files"]) != set(FILES.values())
            or set(manifest["seed_sha256"]) != {"live", "sandbox"}):
        raise ValueError("Invalid coordinated backup manifest")
    validate_config(manifest["configuration"])
    binding = manifest["model_binding"]
    if digest(manifest["configuration"]) != binding["model_configuration_sha256"]:
        raise ValueError("Backup model configuration mismatch")
    for mode, name in FILES.items():
        path = directory / name
        expected = manifest["files"][name]
        if path.stat().st_size != expected["bytes"] or file_digest(path) != expected["sha256"]:
            raise ValueError("Backup database checksum or size mismatch")
        with _readonly(path) as db:
            if (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                    or db.execute("PRAGMA foreign_key_check").fetchone() is not None
                    or db.execute("PRAGMA user_version").fetchone()[0] != (
                        SCHEMA_VERSION if mode == "monitor" else HISTORY_SCHEMA)):
                raise ValueError("Backup database failed schema or integrity validation")
            if mode != "monitor":
                check_history_schema(db, mode)
                metadata = read_seed_metadata(db)
                if (metadata.get("kind") != "activated_seed" or metadata.get("namespace") != mode
                        or metadata.get("availability_policy") != "seed_activation"
                        or metadata["model"] != binding
                        or metadata["source"]["identity"] != binding["history_identity"]
                        or metadata["seed_sha256"] != manifest["seed_sha256"][mode]
                        or db.execute("SELECT namespace FROM history_store_metadata").fetchall() != [(mode,)]
                        or utc_timestamp(metadata["activated_at"]) > utc_timestamp(manifest["captured_at"])):
                    raise ValueError("Backup history release or namespace mismatch")
            else:
                check_schema(db)
                check_history_outbox_schema(db)
    with _readonly(directory / FILES["monitor"]) as db:
        for mode in ("live", "sandbox"):
            db.execute(f"ATTACH DATABASE ? AS {mode}",
                       ((directory / FILES[mode]).resolve().as_uri() + "?mode=ro",))
            if db.execute(f"""
                SELECT 1 FROM history_outbox o LEFT JOIN {mode}.receipts r ON r.event_id=o.event_id
                WHERE o.state='applied' AND o.mode=? AND
                  (r.event_id IS NULL OR r.flight_identity IS NOT o.flight_identity
                   OR r.label IS NOT o.classification OR r.available_at IS NOT o.received_at
                   OR r.scheduled_local IS NOT o.scheduled_local) LIMIT 1
            """, (mode,)).fetchone() is not None:
                raise ValueError("Applied monitoring receipt is missing or inconsistent in history")
        if db.execute("""
            SELECT 1 FROM history_outbox WHERE state='applied' AND mode NOT IN ('live', 'sandbox') LIMIT 1
        """).fetchone() is not None:
            raise ValueError("Invalid backup outbox namespace")
        _check_audits(db)


def create_history_backup(monitor, history, config, destination, *, max_pause_seconds=5):
    """Lock all writers during capture, release before integrity checks and packaging."""
    destination = _new_path(destination)
    if (type(max_pause_seconds) not in (int, float) or not math.isfinite(max_pause_seconds)
            or not 0 < max_pause_seconds <= 300):
        raise ValueError("Backup write-pause budget must be positive and at most 300 seconds")
    paths = {"monitor": monitor.path, **{mode: store.path for mode, store in history.stores.items()}}
    if set(paths) != set(FILES) or any(
            path.is_symlink() or not path.is_file() or any(parent.is_symlink() for parent in path.parents)
            for path in paths.values()):
        raise ValueError("Three existing regular database paths are required")
    if len({(path.stat().st_dev, path.stat().st_ino) for path in paths.values()}) != 3:
        raise ValueError("Coordinated backup requires three distinct databases")
    binding, seeds, config = deepcopy((history.model_binding, history.seed_sha256, config))
    with TemporaryDirectory(prefix=".history-backup-", dir=destination.parent) as temp:
        directory = Path(temp)
        deadline = monotonic() + max_pause_seconds
        with ExitStack() as stack:
            for path in sorted(paths.values(), key=lambda value: str(value.resolve())):
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise TimeoutError("Coordinated backup write-pause budget expired")
                db = stack.enter_context(closing(sqlite3.connect(
                    path.resolve().as_uri() + "?mode=rw", uri=True, timeout=remaining)))
                stack.enter_context(db)
                db.execute("BEGIN IMMEDIATE")
            captured = utc_timestamp(datetime.now(timezone.utc))
            for mode, path in paths.items():
                backup_database(path, directory / FILES[mode], deadline=deadline)
                if monotonic() >= deadline:
                    raise TimeoutError("Coordinated backup write-pause budget expired")
        manifest = dict(version=1, kind="coordinated_history_backup", captured_at=captured,
                        model_binding=binding, seed_sha256=seeds,
                        configuration=config,
                        files={name: dict(sha256=file_digest(directory / name),
                                          bytes=(directory / name).stat().st_size)
                               for name in FILES.values()})
        _validate(directory, manifest)
        archive = directory / "backup.zip"
        _write(archive, b"")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as bundle:
            for name in FILES.values():
                bundle.write(directory / name, name)
            bundle.writestr("manifest.json", canonical(manifest))
        _sync(archive)
        os.link(archive, destination)
        _sync_directory(destination.parent)
    return dict(sha256=file_digest(destination), manifest=manifest)


def _unpack(archive, directory, expected_sha256):
    archive = Path(archive)
    if (not isinstance(expected_sha256, str) or re.fullmatch(r"[a-f0-9]{64}", expected_sha256) is None
            or archive.is_symlink() or not archive.is_file() or file_digest(archive) != expected_sha256):
        raise ValueError("Backup archive checksum mismatch")
    with zipfile.ZipFile(archive) as bundle:
        entries = bundle.infolist()
        if (len(entries) != 4 or {item.filename for item in entries} != {*FILES.values(), "manifest.json"}
                or any(item.compress_type != zipfile.ZIP_STORED for item in entries)):
            raise ValueError("Backup must contain exactly the four uncompressed recovery files")
        for name in (*FILES.values(), "manifest.json"):
            with bundle.open(name) as source:
                descriptor = os.open(directory / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                with os.fdopen(descriptor, "wb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
        manifest = json.loads((directory / "manifest.json").read_text())
    if file_digest(archive) != expected_sha256:
        raise ValueError("Backup archive changed during verification")
    _validate(directory, manifest)
    return manifest


def verify_history_backup(archive, *, expected_sha256):
    """Validate a pinned backup without changing source databases or publishing a restore."""
    with TemporaryDirectory(prefix="laia-history-verify-") as temp:
        manifest = _unpack(archive, Path(temp), expected_sha256)
    return manifest


def plan_history_schema_change(archive, destination, *, expected_sha256,
                               monitor_version=SCHEMA_VERSION, history_version=HISTORY_SCHEMA):
    """Admit current-schema recovery only; no hypothetical migrators or destructive downgrade."""
    destination = _new_path(destination)
    targets = {"monitor": monitor_version, "live": history_version, "sandbox": history_version}
    current = {"monitor": SCHEMA_VERSION, "live": HISTORY_SCHEMA, "sandbox": HISTORY_SCHEMA}
    if any(type(value) is not int or value < 1 for value in targets.values()):
        raise ValueError("Schema targets must be positive integers")
    if any(targets[name] < current[name] for name in current):
        raise ValueError("Destructive schema downgrade is not supported; retain post-backup receipts")
    if targets != current:
        raise ValueError("No migration implementation exists for the requested schema versions")
    manifest = verify_history_backup(archive, expected_sha256=expected_sha256)
    return dict(status="compatible_no_migration", migration_required=False, store_writes_performed=False,
                activation_permitted=False, backup_sha256=expected_sha256,
                source_schemas=current, target_schemas=targets, destination=str(destination),
                model_binding=manifest["model_binding"],
                rollback_requires_post_backup_receipt_reconciliation=True)


def restore_history_backup(archive, destination, *, expected_sha256):
    """Restore to an exclusive new directory; restore.json is the completion marker."""
    destination = _new_path(destination)
    with TemporaryDirectory(prefix=".history-restore-", dir=destination.parent) as temp:
        directory = Path(temp)
        manifest = _unpack(archive, directory, expected_sha256)
        result = dict(version=1, backup_sha256=expected_sha256, manifest=manifest)
        _write(directory / "restore.json", canonical(result).encode())
        _publish(directory, destination, "restore.json")
    return result
