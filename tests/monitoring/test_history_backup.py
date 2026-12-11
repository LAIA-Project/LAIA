"""Synthetic coordinated recovery, WAL capture and fail-closed publication."""
from contextlib import ExitStack, closing
from datetime import datetime, timedelta, timezone
import json
import sqlite3
from time import monotonic
import zipfile

import pytest

from laia_flights.checkpoint import canonical, digest, file_digest
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring import history_backup
from laia_flights.monitoring.history_backup import (
    FILES, create_history_backup, plan_history_schema_change, restore_history_backup, verify_history_backup,
)
from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.history_reconciliation import (
    capture_history_receipts, reconcile_history_receipts,
)
from laia_flights.monitoring.store import MonitoringStore
from laia_flights.serving.history import HistoryServing
from tests.serving.test_history_api import record, row, serving as serving


HISTORY_PROBABILITY_FIELDS = (
    "HISTORY_P_ON_TIME",
    "HISTORY_P_MODERATE_DELAY",
    "HISTORY_P_SEVERE_DELAY",
)


def probability_distribution(features):
    probabilities = tuple(features[field] for field in HISTORY_PROBABILITY_FIELDS)
    assert all(0 <= probability <= 1 for probability in probabilities)
    assert sum(probabilities) == pytest.approx(1)
    return probabilities


def _label(serving):
    _, _, clock, _, client = serving
    assert client.post("/classify", json=dict(mode="live", request_id="backup",
                                             instances=[row(2)])).status_code == 200
    clock[0] += timedelta(hours=4)
    assert client.post("/labels", json=dict(mode="live", request_id="backup",
                                           labels=["severe_delay"], outcomes=[{}])).status_code == 200


def test_coordinated_wal_capture_restores_pending_replay_and_remediation(serving, tmp_path, monkeypatch):
    predictor, history, clock, monitor, client = serving
    paths = [monitor.path, *(store.path for store in history.stores.values())]
    with ExitStack() as stack:
        for path in paths:
            db = stack.enter_context(closing(sqlite3.connect(path)))
            db.execute("PRAGMA wal_autocheckpoint=0")
            db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
        record(history, row(4), clock[0] - timedelta(seconds=1), label="on_time")
        for mode, rows in (("live", [row(2), row(3), row(4)]), ("sandbox", [row(9)])):
            assert client.post("/classify", json=dict(mode=mode, request_id=mode,
                                                     instances=rows)).status_code == 200
        clock[0] += timedelta(hours=4)
        original_ack = monitor.update_history_event

        def fail_first_ack(sequence, **kwargs):
            if sequence == 1 and kwargs["state"] == "applied":
                raise OSError("synthetic crash after history commit")
            return original_ack(sequence, **kwargs)

        with monkeypatch.context() as patched:
            patched.setattr(monitor, "update_history_event", fail_first_ack)
            for mode, count in (("live", 3), ("sandbox", 1)):
                assert client.post("/labels", json=dict(
                    mode=mode, request_id=mode, labels=["severe_delay"] * count,
                    outcomes=[{}] * count)).status_code == 200
        blocked = monitor.history_outbox_events(state="blocked")[0]
        audit = monitor.remediate_history_event(
            blocked["sequence"], operation_id="recovery", actor="synthetic-operator",
            reason="recheck unchanged conflict", requested_at=clock[0] + timedelta(seconds=1))
        assert monitor.history_outbox_status() == {"pending": 2, "blocked": 1, "applied": 2}
        assert all(path.with_name(path.name + "-wal").stat().st_size > 0 for path in paths)
        original_backup = history_backup.backup_database

        def check_locks(path, destination, **kwargs):
            for source in paths:
                with closing(sqlite3.connect(source, timeout=0)) as reader:
                    assert reader.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] > 0
                    with pytest.raises(sqlite3.OperationalError, match="locked"):
                        reader.execute("BEGIN IMMEDIATE")
            return original_backup(path, destination, **kwargs)

        monkeypatch.setattr(history_backup, "backup_database", check_locks)
        archive = tmp_path / "recovery.zip"
        result = create_history_backup(monitor, history, predictor.config, archive)
        assert archive.stat().st_mode & 0o777 == 0o600
        for path in paths:
            with closing(sqlite3.connect(path)) as db:
                assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    pin = result["sha256"]
    assert verify_history_backup(archive, expected_sha256=pin) == result["manifest"]
    destination = tmp_path / "restored"
    restored = restore_history_backup(archive, destination, expected_sha256=pin)
    assert json.loads((destination / "restore.json").read_text()) == restored
    assert destination.stat().st_mode & 0o777 == 0o700
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in destination.iterdir())
    recovered_monitor = MonitoringStore(destination / FILES["monitor"], create=False)
    recovered_stores = {mode: HistoryEventStore(destination / FILES[mode], namespace=mode, create=False)
                        for mode in ("live", "sandbox")}
    assert recovered_monitor.history_outbox_status() == monitor.history_outbox_status()
    for mode, store in recovered_stores.items():
        assert store.replay() == history.stores[mode].replay()
    recovered_context = HistoryServing(recovered_stores, history.timezones, model_binding=history.model_binding,
                                       seed_sha256=history.seed_sha256)
    cutoff = datetime(2023, 3, 3, 10, tzinfo=timezone.utc)
    target = dict(row(99), FL_DATE="2023-03-03")
    for mode in recovered_stores:
        expected = history.enrich([target], mode, predictor.config, cutoff)
        probability_distribution(expected[0][0])
        assert recovered_context.enrich([target], mode, predictor.config, cutoff) == expected
    ingestor = HistoryIngestor(recovered_monitor, recovered_stores, history.timezones)
    assert ingestor.replay_pending() == {"applied": 1, "blocked": 1, "retry": 0}
    assert recovered_monitor.history_outbox_status() == {"pending": 0, "blocked": 2, "applied": 3}
    assert len(recovered_stores["live"].replay()) == 3
    assert recovered_monitor.remediate_history_event(
        blocked["sequence"], operation_id="recovery", actor="synthetic-operator",
        reason="recheck unchanged conflict", requested_at=cutoff) == audit
    with pytest.raises(FileExistsError):
        create_history_backup(monitor, history, predictor.config, archive)
    with pytest.raises(FileExistsError):
        restore_history_backup(archive, destination, expected_sha256=pin)


@pytest.mark.parametrize("damage", ["archive_hash", "file_hash", "namespace", "schema", "receipt", "audit", "binding",
                                   "member", "monitor_table", "producer"])
def test_recovery_rejects_corruption_before_publishing(serving, tmp_path, damage):
    predictor, history, _, monitor, _ = serving
    _label(serving)
    archive = tmp_path / "good.zip"
    result = create_history_backup(monitor, history, predictor.config, archive)
    with zipfile.ZipFile(archive) as bundle:
        contents = {name: bundle.read(name) for name in bundle.namelist()}
    manifest = json.loads(contents["manifest.json"])
    if damage in {"namespace", "schema", "receipt", "audit", "binding", "file_hash", "monitor_table", "producer"}:
        name = FILES["monitor" if damage in {"audit", "monitor_table", "producer"} else "live"]
        edited = tmp_path / "edited.db"
        edited.write_bytes(contents[name])
        with closing(sqlite3.connect(edited)) as db, db:
            if damage == "namespace":
                db.execute("UPDATE history_store_metadata SET namespace='sandbox'")
            elif damage == "schema":
                db.execute("PRAGMA user_version=999")
            elif damage == "receipt":
                db.execute("DELETE FROM receipts")
            elif damage == "audit":
                db.execute("INSERT INTO history_remediations VALUES ('dangling', 99, 100, 'now', 'test', 'test')")
            elif damage == "monitor_table":
                db.execute("DROP TABLE checkpoints")
            elif damage == "producer":
                db.execute("DELETE FROM history_outbox_metadata")
            elif damage == "binding":
                value = json.loads(db.execute("SELECT metadata FROM history_seed_metadata").fetchone()[0])
                value["model"]["model_sha256"] = "0" * 64
                db.execute("UPDATE history_seed_metadata SET metadata=?, sha256=?", (canonical(value), digest(value)))
            else:
                db.execute("CREATE TABLE unexpected(value)")
        contents[name] = edited.read_bytes()
        if damage != "file_hash":
            manifest["files"][name] = dict(sha256=file_digest(edited), bytes=edited.stat().st_size)
    elif damage == "member":
        contents["../escape"] = b"not allowed"
    contents["manifest.json"] = canonical(manifest).encode()
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w", compression=zipfile.ZIP_STORED) as bundle:
        for name, value in contents.items():
            bundle.writestr(name, value)
    pin = "0" * 64 if damage == "archive_hash" else file_digest(bad)
    with pytest.raises(ValueError):
        restore_history_backup(bad, tmp_path / "destination", expected_sha256=pin)
    assert not (tmp_path / "destination").exists()
    assert not (tmp_path / "escape").exists()
    assert verify_history_backup(archive, expected_sha256=result["sha256"]) == result["manifest"]


@pytest.mark.parametrize("failure", ["lock", "copy"])
def test_failed_capture_is_bounded_releases_all_locks_and_publishes_nothing(
        serving, tmp_path, monkeypatch, failure):
    predictor, history, _, monitor, _ = serving
    paths = sorted([monitor.path, *(store.path for store in history.stores.values())])
    with closing(sqlite3.connect(paths[-1])) as blocker:
        if failure == "lock":
            blocker.execute("BEGIN IMMEDIATE")
        else:
            original = history_backup.backup_database

            def expired(path, output, **kwargs):
                original(path, output, **kwargs)
                raise TimeoutError("synthetic deadline during capture")

            monkeypatch.setattr(history_backup, "backup_database", expired)
        start = monotonic()
        with pytest.raises((TimeoutError, sqlite3.OperationalError)):
            create_history_backup(monitor, history, predictor.config, tmp_path / "failed.zip",
                                  max_pause_seconds=0.05)
        assert monotonic() - start < 2
        blocker.rollback()
    assert not (tmp_path / "failed.zip").exists()
    assert not list(tmp_path.glob(".history-backup-*"))
    for path in paths:
        with closing(sqlite3.connect(path, timeout=0)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.rollback()


def test_interrupted_restore_has_no_completion_marker_and_never_overwrites(serving, tmp_path, monkeypatch):
    predictor, history, _, monitor, _ = serving
    archive = tmp_path / "good.zip"
    pin = create_history_backup(monitor, history, predictor.config, archive)["sha256"]
    destination = tmp_path / "incomplete"
    original = history_backup.os.link

    def fail_link(source, target):
        if target.name == FILES["live"]:
            raise OSError("synthetic restore I/O failure")
        return original(source, target)

    with monkeypatch.context() as patched:
        patched.setattr(history_backup.os, "link", fail_link)
        with pytest.raises(OSError, match="synthetic restore"):
            restore_history_backup(archive, destination, expected_sha256=pin)
    assert (destination / FILES["monitor"]).is_file()
    assert not (destination / "restore.json").exists()
    with pytest.raises(FileExistsError):
        restore_history_backup(archive, destination, expected_sha256=pin)
    assert verify_history_backup(archive, expected_sha256=pin)


def test_existing_only_open_never_initializes_missing_or_empty_databases(tmp_path):
    missing = tmp_path / "missing.db"
    for constructor in (lambda: MonitoringStore(missing, create=False),
                        lambda: HistoryEventStore(missing, namespace="live", create=False)):
        with pytest.raises(sqlite3.OperationalError):
            constructor()
        assert not missing.exists()
    missing.touch()
    for constructor in (lambda: MonitoringStore(missing, create=False),
                        lambda: HistoryEventStore(missing, namespace="live", create=False)):
        with pytest.raises(ValueError, match="initialized"):
            constructor()
        with closing(sqlite3.connect(missing)) as db:
            assert db.execute("SELECT name FROM sqlite_master").fetchall() == []


def test_schema_plan_is_read_only_and_preserves_post_backup_receipts(serving, tmp_path):
    predictor, history, clock, monitor, client = serving
    for number in (2, 3):
        assert client.post("/classify", json=dict(mode="live", request_id=str(number),
                                                 instances=[row(number)])).status_code == 200
    clock[0] += timedelta(hours=4)
    assert client.post("/labels", json=dict(mode="live", request_id="2", labels=["on_time"],
                                           outcomes=[{}])).status_code == 200
    archive = tmp_path / "pinned.zip"
    result = create_history_backup(monitor, history, predictor.config, archive)
    clock[0] += timedelta(hours=1)
    assert client.post("/labels", json=dict(mode="live", request_id="3", labels=["severe_delay"],
                                           outcomes=[{}])).status_code == 200
    before = history.stores["live"].replay()
    assert len(before) == 2
    destination = tmp_path / "planned"
    report = plan_history_schema_change(archive, destination, expected_sha256=result["sha256"])
    assert report == dict(
        status="compatible_no_migration", migration_required=False, store_writes_performed=False,
        activation_permitted=False, backup_sha256=result["sha256"],
        source_schemas={"monitor": 4, "live": 2, "sandbox": 2},
        target_schemas={"monitor": 4, "live": 2, "sandbox": 2}, destination=str(destination),
        model_binding=history.model_binding, rollback_requires_post_backup_receipt_reconciliation=True)
    assert not destination.exists()
    assert history.stores["live"].replay() == before
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 0, "applied": 2}


@pytest.mark.parametrize("rejection", ["downgrade", "future", "checksum", "existing"])
def test_schema_admission_never_invents_migrations_or_reuses_destinations(serving, tmp_path, rejection):
    predictor, history, _, monitor, _ = serving
    archive, destination = tmp_path / "backup.zip", tmp_path / "destination"
    pin = create_history_backup(monitor, history, predictor.config, archive)["sha256"]
    options = dict(expected_sha256=pin)
    if rejection == "downgrade":
        options["monitor_version"] = 3
    elif rejection == "future":
        options["history_version"] = 3
    elif rejection == "checksum":
        options["expected_sha256"] = "0" * 64
    else:
        destination.mkdir()
    with pytest.raises((ValueError, FileExistsError)):
        plan_history_schema_change(archive, destination, **options)
    if rejection == "existing":
        assert destination.exists() and list(destination.iterdir()) == []
    else:
        assert not destination.exists()


@pytest.fixture
def reconciliation(serving, tmp_path, monkeypatch):
    predictor, history, clock, monitor, client = serving
    record(history, row(5), clock[0] - timedelta(hours=1), label="on_time")
    for number in range(2, 8):
        assert client.post("/classify", json=dict(
            mode="sandbox" if number == 4 else "live", request_id=str(number),
            instances=[row(number)])).status_code == 200

    def label(number):
        return client.post("/labels", json=dict(
            mode="sandbox" if number == 4 else "live", request_id=str(number),
            labels=["severe_delay"], outcomes=[{}]))

    clock[0] += timedelta(hours=1)
    assert label(2).status_code == 200
    archive = tmp_path / "old.zip"
    pin = create_history_backup(monitor, history, predictor.config, archive)["sha256"]
    clock[0] += timedelta(hours=1)
    for number in (3, 4, 5):
        assert label(number).status_code == 200
    blocked = monitor.history_outbox_events(state="blocked")[0]
    monitor.remediate_history_event(
        blocked["sequence"], operation_id="post-backup-retry", actor="synthetic-operator",
        reason="verify retained conflict", requested_at=clock[0] + timedelta(seconds=1))
    with monkeypatch.context() as patched:
        def offline(*_args, **_kwargs):
            raise OSError("synthetic pending write")
        patched.setattr(history.stores["live"], "record", offline)
        assert label(6).status_code == 200
    snapshot = tmp_path / "receipts.sqlite3"
    captured = capture_history_receipts(monitor.path, snapshot)
    options = dict(expected_sha256=pin, receipts_sha256=captured["sha256"], timezones=history.timezones)
    return serving, archive, snapshot, options, captured, label


def test_reconciliation_preserves_new_receipts_audits_cutoffs_and_snapshot_boundary(
        reconciliation, tmp_path):
    serving, archive, snapshot, options, captured, label = reconciliation
    predictor, history, clock, monitor, _ = serving
    snapshot_bytes = snapshot.read_bytes()
    clock[0] += timedelta(hours=1)
    assert label(7).status_code == 200
    sources = [monitor.path, *(store.path for store in history.stores.values()), archive, snapshot]
    before = {path: file_digest(path) for path in sources}
    destination = tmp_path / "reconciled"
    result = reconcile_history_receipts(archive, snapshot, destination, **options)
    assert {path: file_digest(path) for path in sources} == before
    assert snapshot.read_bytes() == snapshot_bytes
    assert result["activation_permitted"] is False
    assert result["post_snapshot_receipts_reconciled"] is False
    assert result["source_snapshot"]["highwater"] == captured["highwater"] < monitor.history_outbox_highwater()
    assert result["replayed"] == dict(applied=3, blocked=1, retry=0)
    assert result["final_counts"] == dict(applied=4, blocked=2, pending=0)
    assert json.loads((destination / "reconciliation.json").read_text()) == result
    assert not (destination / "restore.json").exists()
    recovered_monitor = MonitoringStore(destination / FILES["monitor"], create=False)
    recovered = {mode: HistoryEventStore(destination / FILES[mode], namespace=mode, create=False)
                 for mode in ("live", "sandbox")}
    assert {item["flight_identity"]["OP_CARRIER_FL_NUM"] for item in recovered["live"].replay()} == {
        "2", "3", "5", "6"}
    assert [item["flight_identity"]["OP_CARRIER_FL_NUM"] for item in recovered["sandbox"].replay()] == ["4"]
    with closing(sqlite3.connect(snapshot)) as original, closing(sqlite3.connect(recovered_monitor.path)) as restored:
        assert original.execute("SELECT * FROM history_remediations").fetchall() == restored.execute(
            "SELECT * FROM history_remediations").fetchall()
        assert original.execute("SELECT COUNT(*) FROM predictions").fetchone() == restored.execute(
            "SELECT COUNT(*) FROM predictions").fetchone()
        assert original.execute("SELECT COUNT(*) FROM labels").fetchone() == restored.execute(
            "SELECT COUNT(*) FROM labels").fetchone()
    context = HistoryServing(recovered, history.timezones, model_binding=history.model_binding,
                             seed_sha256=history.seed_sha256)
    cutoff = datetime(2023, 3, 2, 12, tzinfo=timezone.utc)
    target = dict(row(99), FL_DATE="2023-03-03")
    distributions = [
        probability_distribution(context.enrich([target], "live", predictor.config, at)[0][0])
        for at in (cutoff, cutoff + timedelta(microseconds=1))
    ]
    assert distributions[0] != distributions[1]
    with pytest.raises(FileExistsError):
        reconcile_history_receipts(archive, snapshot, destination, **options)


@pytest.mark.parametrize("damage", ["pin", "producer", "receipt", "missing", "audit", "regression", "budget", "timezone"])
def test_reconciliation_rejects_untrusted_or_divergent_sources_before_publication(
        reconciliation, tmp_path, damage):
    _, archive, snapshot, options, _, _ = reconciliation
    if damage == "pin":
        options["receipts_sha256"] = "0" * 64
    elif damage == "budget":
        options["max_events"] = 1
    elif damage == "timezone":
        from laia_flights.data.airport_timezones import AirportTimezones
        options["timezones"] = AirportTimezones("0" * 64, dict(options["timezones"].zones))
    else:
        with closing(sqlite3.connect(snapshot)) as db, db:
            if damage == "producer":
                db.execute("UPDATE history_outbox_metadata SET producer_id='different'")
            elif damage == "receipt":
                db.execute("UPDATE history_outbox SET classification='on_time' WHERE sequence=1")
            elif damage == "missing":
                db.execute("DELETE FROM history_outbox WHERE sequence=1")
            elif damage == "regression":
                db.execute("UPDATE history_outbox SET state='pending' WHERE sequence=1")
            else:
                db.execute("UPDATE history_remediations SET original_sequence=999")
        options["receipts_sha256"] = file_digest(snapshot)
    with pytest.raises(ValueError):
        reconcile_history_receipts(archive, snapshot, tmp_path / "rejected", **options)
    assert not (tmp_path / "rejected").exists()


def test_reconciliation_refuses_contradictory_previously_applied_label_and_storage_failure(
        reconciliation, tmp_path, monkeypatch):
    _, archive, snapshot, options, _, _ = reconciliation
    with closing(sqlite3.connect(snapshot)) as db, db:
        db.execute("""UPDATE history_outbox SET flight_identity=(SELECT flight_identity FROM history_outbox
                      WHERE source_request_id='5'), features=(SELECT features FROM history_outbox
                      WHERE source_request_id='5') WHERE source_request_id='3'""")
    options["receipts_sha256"] = file_digest(snapshot)
    with pytest.raises(ValueError, match="Previously applied"):
        reconcile_history_receipts(archive, snapshot, tmp_path / "conflicting", **options)
    assert not (tmp_path / "conflicting").exists()
    monkeypatch.setattr(HistoryEventStore, "record",
                        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("synthetic outage")))
    with pytest.raises(OSError, match="storage failure"):
        reconcile_history_receipts(archive, snapshot, tmp_path / "offline", **options)
    assert not (tmp_path / "offline").exists()


def test_receipt_capture_includes_committed_wal_and_does_not_initialize_missing_sources(serving, tmp_path):
    _, _, _, monitor, _ = serving
    with closing(sqlite3.connect(monitor.path)) as keeper:
        keeper.execute("PRAGMA journal_mode=WAL")
        keeper.execute("PRAGMA wal_autocheckpoint=0")
        keeper.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
        _label(serving)
        snapshot = tmp_path / "wal-receipts.sqlite3"
        result = capture_history_receipts(monitor.path, snapshot)
        assert result["counts"]["applied"] == 1
        with closing(sqlite3.connect(snapshot)) as restored:
            assert restored.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
            assert restored.execute("SELECT COUNT(*) FROM labels").fetchone()[0] == 1
        assert snapshot.stat().st_mode & 0o777 == 0o600
        assert keeper.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    with pytest.raises(ValueError):
        capture_history_receipts(tmp_path / "missing", tmp_path / "not-created")
    assert not (tmp_path / "missing").exists()


@pytest.mark.parametrize("kind", ["applied-out-of-order", "pending-conflict"])
def test_reconciliation_restores_accepted_truth_before_pending_and_in_availability_order(
        reconciliation, tmp_path, kind):
    serving, archive, snapshot, options, _, _ = reconciliation
    with closing(sqlite3.connect(snapshot)) as db, db:
        db.execute("""UPDATE history_outbox SET
                      flight_identity=(SELECT flight_identity FROM history_outbox WHERE source_request_id='3'),
                      features=(SELECT features FROM history_outbox WHERE source_request_id='3'),
                      received_at='2023-03-02T11:30:00.000000Z', state=?, classification=?
                      WHERE source_request_id='6'""",
                   ("applied" if kind == "applied-out-of-order" else "pending",
                    "severe_delay" if kind == "applied-out-of-order" else "on_time"))
    options["receipts_sha256"] = file_digest(snapshot)
    destination = tmp_path / "ordered"
    result = reconcile_history_receipts(archive, snapshot, destination, **options)
    monitor = MonitoringStore(destination / FILES["monitor"], create=False)
    accepted = {event["source_request_id"] for event in monitor.history_outbox_events(state="applied")}
    assert {"2", "3", "4"} <= accepted
    assert ("6" in accepted) == (kind == "applied-out-of-order")
    live = HistoryEventStore(destination / FILES["live"], namespace="live", create=False)
    receipts = [event for event in live.replay() if event["flight_identity"]["OP_CARRIER_FL_NUM"] == "3"]
    assert all(event["label"] == "severe_delay" for event in receipts)
    assert min(event["available_at"] for event in receipts) == (
        "2023-03-02T11:30:00.000000Z" if kind == "applied-out-of-order" else "2023-03-02T12:00:00.000000Z")
    assert result["final_counts"]["pending"] == 0


def test_reconciliation_preserves_previously_recorded_audit_without_rewriting_actor(reconciliation, tmp_path):
    serving, _, snapshot, options, _, _ = reconciliation
    predictor, history, _, monitor, _ = serving
    archive = tmp_path / "with-audit.zip"
    options["expected_sha256"] = create_history_backup(monitor, history, predictor.config, archive)["sha256"]
    with closing(sqlite3.connect(snapshot)) as db, db:
        db.execute("UPDATE history_remediations SET actor='rewritten-actor'")
    options["receipts_sha256"] = file_digest(snapshot)
    with pytest.raises(ValueError, match="contradicts backup audits"):
        reconcile_history_receipts(archive, snapshot, tmp_path / "rewritten", **options)
    assert not (tmp_path / "rewritten").exists()


def test_reconciliation_uses_verified_private_snapshot_if_caller_source_changes(
        reconciliation, tmp_path, monkeypatch):
    from laia_flights.monitoring import history_reconciliation

    _, archive, snapshot, options, captured, _ = reconciliation
    check = history_reconciliation._check_lineage

    def replace_caller_source(newer, older):
        check(newer, older)
        snapshot.write_bytes(b"changed after verified private copy")

    monkeypatch.setattr(history_reconciliation, "_check_lineage", replace_caller_source)
    result = reconcile_history_receipts(archive, snapshot, tmp_path / "private-copy", **options)
    assert result["receipts_sha256"] == captured["sha256"]
    assert result["final_counts"] == dict(applied=4, blocked=2, pending=0)
