"""Verify durable evidence and delayed-label behavior using no project models."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
import math
import sqlite3

import pytest

from laia_flights.monitoring.store import MonitoringStore, retention_cutoffs, utc_timestamp


TIME = "2023-01-01T12:00:00Z"
LATER = "2023-01-02T12:00:00Z"
ROW = {"FL_DATE": "2023-01-01", "OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK",
       "DEST": "LAX", "CRS_DEP_TIME": 800, "CRS_ELAPSED_TIME": 350, "DISTANCE": 2475}


def record(store, identity="request", **changes):
    values = dict(request_id=identity, occurred_at=TIME, model_version="model-v1",
                  config_sha256="config-sha", status_code=200, latency_ms=2.5,
                  records=[ROW, ROW], classifications=["on_time", "severe_delay"])
    values.update(changes)
    return store.record_request(**values)


def label(identity, classification="on_time", available_at=LATER):
    return dict(prediction_id=identity, classification=classification, available_at=available_at)


def test_store_survives_reopen_separates_requests_and_predictions_and_drops_unused_inputs(tmp_path):
    path = tmp_path / "monitor.db"
    store = MonitoringStore(path)
    ids = record(store, records=[dict(ROW, ARR_DELAY=99, password="never-retain"), ROW])
    assert ids == ["request:0", "request:1"]
    data = MonitoringStore(path).snapshot(as_of=LATER)
    assert len(data["requests"]) == 1
    assert data["requests"][0]["batch_size"] == 2
    assert len(data["predictions"]) == 2
    assert [p["prediction_id"] for p in data["predictions"]] == ids
    assert data["predictions"][0]["features"] == ROW
    assert all(p["label"] is None for p in data["predictions"])
    # Inspect the stored JSON too: filtering is a persistence boundary, not just display filtering.
    with store._connection() as connection:
        serialized = connection.execute("SELECT features FROM predictions").fetchone()[0]
    assert "password" not in serialized and "ARR_DELAY" not in serialized


def test_exact_request_retries_are_idempotent_but_conflicts_do_not_overwrite(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    assert record(store) == record(store)
    with pytest.raises(ValueError, match="Conflicting"):
        record(store, latency_ms=3)
    assert len(store.snapshot(as_of=LATER)["requests"]) == 1


def test_delayed_out_of_order_and_duplicate_labels_use_availability_time(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    ids = record(store)
    rows = [label(ids[1], "severe_delay"), label(ids[0])]
    assert store.import_labels(rows) == {"inserted": 2, "duplicates": 0}
    assert store.import_labels(rows) == {"inserted": 0, "duplicates": 2}
    assert all(p["label"] is None for p in store.snapshot(as_of=TIME)["predictions"])
    assert [p["label"] for p in store.snapshot(as_of=LATER)["predictions"]] == ["on_time", "severe_delay"]
    assert all(p["label_available_at"] == utc_timestamp(LATER)
               for p in store.snapshot(as_of=LATER)["predictions"])


@pytest.mark.parametrize("bad", [label("absent"), label("request:1", "invalid"),
    label("request:1", available_at="2022-12-31T23:59:59Z"),
    label("request:1", available_at="2023-01-01T13:00:00")])
def test_invalid_label_batch_rolls_back_every_row(tmp_path, bad):
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store)
    with pytest.raises(ValueError):
        store.import_labels([label("request:0"), bad])
    assert all(p["label"] is None for p in store.snapshot(as_of=LATER)["predictions"])


def test_conflicting_labels_and_backdated_retries_are_rejected_atomically(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store)
    store.import_labels([label("request:1")])
    for bad in [label("request:1", "severe_delay"),
                label("request:1", available_at="2023-01-02T11:00:00Z")]:
        with pytest.raises(ValueError, match="Conflicting"):
            store.import_labels([label("request:0"), bad])
    snapshot = store.snapshot(as_of=LATER)
    assert snapshot["predictions"][0]["label"] is None
    assert snapshot["predictions"][1]["label"] == "on_time"


def test_republished_label_with_later_availability_keeps_the_first_record(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store)
    assert store.import_labels([label("request:1")]) == {"inserted": 1, "duplicates": 0}
    republished = "2023-01-05T00:00:00Z"
    assert store.import_labels([label("request:0", available_at=republished),
                                label("request:1", available_at=republished)]) == {"inserted": 1, "duplicates": 1}
    rows = store.snapshot(as_of=republished)["predictions"]
    assert [row["label_available_at"] for row in rows] == [utc_timestamp(republished), utc_timestamp(LATER)]


def test_window_model_and_as_of_filters_are_independent(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store, "early")
    record(store, "boundary", occurred_at=LATER, model_version="model-v2")
    window = store.snapshot(start=TIME, end=LATER, as_of=LATER)
    assert [r["request_id"] for r in window["requests"]] == ["early"]
    assert len(store.snapshot(as_of=TIME)["requests"]) == 1
    assert len(store.snapshot(as_of=LATER, model_version="model-v2")["predictions"]) == 2
    with pytest.raises(ValueError, match="precede"):
        store.snapshot(start=LATER, end=TIME)


def test_flight_date_counts_group_by_date_and_only_show_labels_known_at_as_of(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    first = record(store, "first", mode="live")
    record(store, "second", mode="live", records=[dict(ROW, FL_DATE="2023-01-02"), {}],
           classifications=["moderate_delay", "on_time"], fallback=[False, True])
    record(store, "sandbox", mode="sandbox")
    record(store, "other-model", mode="live", model_version="model-v2")
    store.import_labels([label(first[0]), label(first[1], "on_time", "2023-01-03T12:00:00Z")])

    def counts(**changes):
        rows = store.flight_date_counts(**dict(dict(mode="live", as_of=LATER, model_version="model-v1"), **changes))
        return sorted((row["flight_date"] or "", row["predicted_class"], row["label"] or "", row["count"])
                      for row in rows)

    # A label is invisible until its availability time; rows without a date stay countable.
    assert counts() == [("", "on_time", "", 1), ("2023-01-01", "on_time", "on_time", 1),
                        ("2023-01-01", "severe_delay", "", 1), ("2023-01-02", "moderate_delay", "", 1)]
    assert ("2023-01-01", "severe_delay", "on_time", 1) in counts(as_of="2023-01-03T12:00:00Z")
    assert counts(mode="sandbox") == [("2023-01-01", "on_time", "", 1), ("2023-01-01", "severe_delay", "", 1)]
    assert {row["model_version"] for row in store.flight_date_counts(mode="live", as_of=LATER)} == {
        "model-v1", "model-v2"}
    with pytest.raises(ValueError, match="mode"):
        store.flight_date_counts(mode="unknown")


def test_flight_date_counts_need_no_temporary_sort_or_index(tmp_path, monkeypatch):
    # In production /tmp is a 64 MB tmpfs: a GROUP BY over the retained live ledger spilled past it
    # ("database or disk is full"), so the per-date query must stream rows without temporary storage.
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store, mode="live")
    statements = []
    connect = sqlite3.connect

    def tracing_connect(*args, **kwargs):
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(statements.append)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracing_connect)
    assert store.flight_date_counts(mode="live", as_of=LATER)
    query = next(statement for statement in statements if "FL_DATE" in statement)
    with closing(connect(tmp_path / "monitor.db")) as connection:
        plan = [row[-1] for row in connection.execute("EXPLAIN QUERY PLAN " + query, [None] * query.count("?"))]
    assert not [step for step in plan if "TEMP B-TREE" in step or "AUTOMATIC" in step], plan


def test_failed_requests_never_create_predictions(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    record(store, status_code=503, records=None, classifications=None)
    data = store.snapshot(as_of=LATER)
    assert data["requests"][0]["status_code"] == 503
    assert data["predictions"] == []
    with pytest.raises(ValueError, match="Failed requests"):
        record(store, "another", status_code=500)


@pytest.mark.parametrize("changes", [
    {"latency_ms": math.nan}, {"latency_ms": math.inf}, {"latency_ms": -1},
    {"latency_ms": True}, {"status_code": True}, {"status_code": 600},
    {"records": [ROW]}, {"classifications": None}, {"classifications": ["on_time", "bad"]},
    {"records": [dict(ROW, DISTANCE=math.inf), ROW]}, {"occurred_at": "2023-01-01T12:00:00"},
    {"records": [dict(ROW, CRS_DEP_TIME=1260), ROW]}, {"request_id": ""},
])
def test_invalid_request_never_leaves_partial_evidence(tmp_path, changes):
    store = MonitoringStore(tmp_path / "monitor.db")
    with pytest.raises(ValueError):
        record(store, **changes)
    assert store.snapshot(as_of=LATER) == {"requests": [], "predictions": []}


def test_threads_share_durable_store_without_duplicate_evidence(tmp_path):
    store = MonitoringStore(tmp_path / "monitor.db")
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda index: record(store, f"request-{index}"), range(40)))
    data = store.snapshot(as_of=LATER)
    assert len(data["requests"]) == 40
    assert len(data["predictions"]) == 80
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.import_labels([label("request-0:0")]), range(8)))
    assert sum(r["inserted"] for r in results) == 1
    assert sum(r["duplicates"] for r in results) == 7


def test_timestamp_normalization_and_disk_only_database(tmp_path):
    assert utc_timestamp("2023-01-01T13:00:00+01:00") == utc_timestamp(TIME)
    assert utc_timestamp(datetime(2023, 1, 1, 12, tzinfo=timezone.utc)) == utc_timestamp(TIME)
    with pytest.raises(ValueError):
        utc_timestamp(datetime(2023, 1, 1))
    with pytest.raises(ValueError):
        MonitoringStore(":memory:")


def test_export_paginates_and_restores_records_and_failed_requests(tmp_path):
    store = MonitoringStore(tmp_path / "producer.db")
    record(store, "first")
    record(store, "failed", status_code=500, records=None, classifications=None)
    record(store, "last")
    first = store.export_requests(limit=1)
    assert first[0]["records"] == [ROW, ROW]
    assert first[0]["classifications"] == ["on_time", "severe_delay"]
    remaining = store.export_requests(after_sequence=first[0]["sequence"])
    assert [event["request_id"] for event in remaining] == ["failed", "last"]
    assert remaining[0]["records"] == remaining[0]["classifications"] == []
    assert remaining[0]["status_code"] == 500
    assert [event["sequence"] for event in [*first, *remaining]] == [1, 2, 3]
    assert store.export_requests(after_sequence=3) == []


def test_batch_shipping_is_idempotent_and_receiver_owns_sequence(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.db")
    receiver = MonitoringStore(tmp_path / "receiver.db")
    record(producer, "request")
    record(receiver, "receiver-only")
    events = producer.export_requests()
    assert receiver.import_requests(events) == {"inserted": 1, "duplicates": 0}
    assert receiver.import_requests(events) == {"inserted": 0, "duplicates": 1}
    received = receiver.export_requests(after_sequence=1)
    assert received[0]["sequence"] == 2
    assert received[0]["request_id"] == events[0]["request_id"]
    predictions = receiver.snapshot(as_of=LATER)["predictions"]
    assert {p["prediction_id"] for p in predictions} == {
        "receiver-only:0", "receiver-only:1", "request:0", "request:1"}


def test_request_import_rejects_whole_batch_on_conflict_or_bad_event(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.db")
    receiver = MonitoringStore(tmp_path / "receiver.db")
    record(producer, "new")
    record(producer, "existing")
    record(receiver, "existing", latency_ms=99)
    with pytest.raises(ValueError, match="Conflicting"):
        receiver.import_requests(producer.export_requests())
    assert [e["request_id"] for e in receiver.export_requests()] == ["existing"]
    invalid = producer.export_requests()
    invalid[1]["classifications"] = ["invalid", "on_time"]
    with pytest.raises(ValueError, match="classification"):
        receiver.import_requests(invalid)
    assert [e["request_id"] for e in receiver.export_requests()] == ["existing"]


def test_ingestion_cannot_commit_requests_when_their_label_batch_fails(tmp_path):
    spool = MonitoringStore(tmp_path / "spool.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(spool, "new", mode="live")
    outcome = dict(label("missing:0"), outcome={"ARR_DELAY": -5}, mode="live", occurred_at=TIME)
    with pytest.raises(ValueError, match="match a stored prediction"):
        central.import_requests(spool.export_requests(), labels=[outcome])
    assert central.export_requests() == []


def test_checkpoint_is_durable_monotonic_and_rejects_unknown_positions(tmp_path):
    path = tmp_path / "producer.db"
    store = MonitoringStore(path)
    assert store.get_checkpoint("central") == 0
    record(store, "first")
    record(store, "second")
    store.set_checkpoint("central", 1)
    assert MonitoringStore(path).get_checkpoint("central") == 1
    store.set_checkpoint("central", 2)
    store.set_checkpoint("central", 2)
    for bad in (0, 1):
        with pytest.raises(ValueError, match="backwards"):
            store.set_checkpoint("central", bad)
    with pytest.raises(ValueError, match="Unknown"):
        store.set_checkpoint("central", 3)
    with pytest.raises(ValueError, match="Unknown"):
        store.export_requests(after_sequence=3)
    assert store.get_checkpoint("central") == 2


def test_queue_status_counts_success_and_failure_until_acknowledged(tmp_path):
    store = MonitoringStore(tmp_path / "producer.db")
    assert store.queue_status("central") == {
        "checkpoint": 0, "last_sequence": 0, "pending_count": 0, "oldest_pending_at": None}
    record(store, "success")
    record(store, "failure", occurred_at=LATER, status_code=503, records=None, classifications=None)
    assert store.queue_status("central") == {
        "checkpoint": 0, "last_sequence": 2, "pending_count": 2, "oldest_pending_at": utc_timestamp(TIME)}
    store.set_checkpoint("central", 1)
    assert store.queue_status("central")["oldest_pending_at"] == utc_timestamp(LATER)
    store.set_checkpoint("central", 2)
    assert store.queue_status("central") == {
        "checkpoint": 2, "last_sequence": 2, "pending_count": 0, "oldest_pending_at": None}


@pytest.mark.parametrize("changes", [{"after_sequence": True}, {"after_sequence": -1},
                                    {"limit": 0}, {"limit": True}, {"limit": 10001}])
def test_export_validates_cursor_and_batch_bounds(tmp_path, changes):
    store = MonitoringStore(tmp_path / "producer.db")
    with pytest.raises(ValueError):
        store.export_requests(**changes)


@pytest.mark.parametrize("version", [0, 3, 5])
def test_unsupported_schema_is_rejected_without_modifying_the_ledger(tmp_path, version):
    path = tmp_path / "other-schema.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE evidence (value TEXT)")
        connection.execute("INSERT INTO evidence VALUES ('retain me')")
        connection.execute(f"PRAGMA user_version={version}")
    connection.close()
    before = path.read_bytes()
    with pytest.raises(ValueError, match="requires reinitialization"):
        MonitoringStore(path)
    assert path.read_bytes() == before


def test_v3_backup_and_empty_v4_initialization(tmp_path, capsys):
    from scripts.monitoring.monitoring import main

    old, backup, fresh = (tmp_path / name for name in ("old.db", "backup.db", "fresh.db"))
    with sqlite3.connect(old) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA user_version=3")
        connection.execute("CREATE TABLE requests (request_id TEXT)")
        connection.execute("INSERT INTO requests VALUES ('original')")
    try:
        assert main(["status", "--db", str(old)]) == 2
        assert "requires reinitialization" in capsys.readouterr().err
        assert main(["backup", "--db", str(old), "--output", str(backup)]) == 0
        with sqlite3.connect(backup) as copy:
            assert copy.execute("PRAGMA user_version").fetchone()[0] == 3
            assert copy.execute("SELECT request_id FROM requests").fetchone()[0] == "original"
        copy.close()
    finally:
        connection.close()
    fresh.touch()
    store = MonitoringStore(fresh)
    with store._connection() as new:
        assert new.execute("PRAGMA user_version").fetchone()[0] == 4
        assert new.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0


def test_retention_protects_pending_requests_and_labels_and_keeps_cursors(tmp_path):
    spool = MonitoringStore(tmp_path / "spool.db")
    central = MonitoringStore(tmp_path / "central.db")
    for store in (spool, central):
        record(store, "expired", mode="sandbox", source_request_id="older")
        record(store, "pending-label", mode="sandbox", source_request_id="callback")
        record(store, "pending-request", mode="sandbox")
        record(store, "kept-live", mode="live")
    spool.record_outcomes("sandbox", "callback", utc_timestamp(LATER), ["on_time", "severe_delay"],
                          ['{"ARR_DELAY":-5}', '{"ARR_DELAY":90}'])
    cutoffs = retention_cutoffs(datetime.fromisoformat("2023-01-03T12:00:00+00:00"))
    spool.set_checkpoint("central", 2)
    assert spool.prune(cutoffs, checkpoint_name="central") == 1
    assert [row["request_id"] for row in spool.export_requests(after_sequence=2)] == ["pending-request", "kept-live"]
    assert spool.queue_status("central")["pending_count"] == 4
    assert central.prune(cutoffs) == 3
    assert [row["request_id"] for row in central.export_requests()] == ["kept-live"]

    pending = list(spool.iter_labels(0, 2, 5))
    result = central.import_requests([], labels=pending, expired_before=cutoffs)
    assert result["labels"] == {"inserted": 0, "duplicates": 0, "expired": 2, "conflicts": 0}
    spool.set_checkpoint("central:labels", pending[-1]["sequence"])
    assert spool.prune(cutoffs, checkpoint_name="central") == 1
    assert spool.get_checkpoint("central") == 2
    assert list(spool.iter_labels(1, 2, 5)) == []
    assert spool.queue_status("central")["pending_count"] == 2
