"""Synthetic callback-to-history outbox and replay tests."""
from datetime import datetime, timedelta, timezone
import hashlib
import sqlite3

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import fingerprint, load_config
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.history_replay import HistoryReplayWorker
from laia_flights.monitoring.store import MonitoringStore, SchemaCompatibilityError, utc_timestamp
from laia_flights.serving.api import create_app


class Predictor:
    config = load_config()
    config_hash = fingerprint(config)

    def predict(self, records):
        return ["on_time"] * len(records)


def flight(number=None):
    row = {"FL_DATE": "2023-03-02", "OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK",
           "DEST": "LAX", "CRS_DEP_TIME": 800, "CRS_ARR_TIME": 1050,
           "CRS_ELAPSED_TIME": 350, "DISTANCE": 2475}
    if number is not None:
        row["OP_CARRIER_FL_NUM"] = number
    return row


@pytest.fixture
def ingestion(tmp_path):
    data = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(data)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(data).hexdigest())
    monitor = MonitoringStore(tmp_path / "monitor.db")
    stores = {mode: HistoryEventStore(tmp_path / f"{mode}.db", namespace=mode)
              for mode in ("live", "sandbox")}
    ingestor = HistoryIngestor(monitor, stores, zones)
    clock = [datetime(2023, 3, 2, 10, tzinfo=timezone.utc)]
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0], history_ingestor=ingestor).test_client()
    return monitor, stores, ingestor, clock, client


def classify(client, mode="live", request_id="request", rows=None):
    return client.post("/classify", json={"instances": rows or [flight(123)],
                                          "mode": mode, "request_id": request_id})


def callback(client, mode="live", request_id="request", labels=None):
    labels = labels or ["severe_delay"]
    return client.post("/labels", json={"mode": mode, "request_id": request_id,
                                       "labels": labels, "outcomes": [{} for _ in labels]})


def test_non_initializing_ingestor_requires_an_existing_outbox(ingestion, tmp_path):
    _, stores, ingestor, _, _ = ingestion
    monitor = MonitoringStore(tmp_path / "not-enabled.db")
    before = monitor.path.read_bytes()
    with pytest.raises(ValueError, match="already initialized"):
        HistoryIngestor(monitor, stores, ingestor.timezones, initialize_outbox=False)
    assert monitor.path.read_bytes() == before
    assert not monitor.history_outbox_enabled()
    enabled = HistoryIngestor(monitor, stores, ingestor.timezones)
    assert enabled.monitor.history_outbox_enabled()
    before = monitor.path.read_bytes()
    HistoryIngestor(monitor, stores, ingestor.timezones, initialize_outbox=False)
    assert monitor.path.read_bytes() == before


def test_callbacks_queue_and_replay_with_real_receipt_and_isolated_modes(ingestion):
    monitor, stores, _, clock, client = ingestion
    assert classify(client, rows=[flight(123), flight()]).status_code == 200
    clock[0] += timedelta(hours=5)
    first_receipt = utc_timestamp(clock[0])
    response = callback(client, labels=["severe_delay", "on_time"])
    assert response.status_code == 200 and response.json["inserted"] == 2
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 1, "applied": 1}
    assert monitor.history_outbox_events(state="blocked")[0]["reason"] == "missing_identity"
    receipts = stores["live"].replay()
    assert len(receipts) == 1
    assert receipts[0]["available_at"] == first_receipt
    assert receipts[0]["outcome_at"] is None
    assert stores["sandbox"].replay() == []
    clock[0] += timedelta(hours=1)
    assert callback(client, labels=["severe_delay", "on_time"]).json["duplicates"] == 2
    assert stores["live"].replay() == receipts
    assert classify(client, mode="sandbox", request_id="sandbox").status_code == 200
    clock[0] += timedelta(hours=1)
    assert callback(client, mode="sandbox", request_id="sandbox", labels=["on_time"]).status_code == 200
    assert stores["sandbox"].replay()[0]["label"] == "on_time"
    assert stores["live"].replay() == receipts


def test_unavailable_store_keeps_receipt_for_retry_after_restart(ingestion, monkeypatch):
    monitor, stores, ingestor, clock, client = ingestion
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    expected_time = utc_timestamp(clock[0])
    original = stores["live"].record

    def unavailable(*args, **kwargs):
        raise OSError("history storage unavailable")

    monkeypatch.setattr(stores["live"], "record", unavailable)
    response = callback(client)
    assert response.status_code == 200 and response.json["inserted"] == 1
    assert monitor.history_outbox_status()["pending"] == 1
    assert monitor.history_outbox_events()[0]["received_at"] == expected_time
    monkeypatch.setattr(stores["live"], "record", original)
    restarted = HistoryIngestor(MonitoringStore(monitor.path), stores, ingestor.timezones)
    assert restarted.replay_pending() == {"applied": 1, "blocked": 0, "retry": 0}
    assert stores["live"].replay()[0]["available_at"] == expected_time


def test_crash_after_history_commit_replays_idempotently(ingestion, monkeypatch):
    monitor, stores, ingestor, clock, client = ingestion
    assert classify(client, rows=[flight(123), flight(124)]).status_code == 200
    clock[0] += timedelta(hours=4)
    original = monitor.update_history_event

    def fail_ack(sequence, **kwargs):
        if kwargs["state"] == "applied" and sequence == 1:
            raise OSError("simulated acknowledgement failure")
        return original(sequence, **kwargs)

    monkeypatch.setattr(monitor, "update_history_event", fail_ack)
    assert callback(client, labels=["severe_delay", "severe_delay"]).status_code == 200
    assert monitor.history_outbox_status()["pending"] == 1
    assert monitor.history_outbox_status()["applied"] == 1
    assert len(stores["live"].replay()) == 2
    monkeypatch.setattr(monitor, "update_history_event", original)
    assert HistoryReplayWorker(ingestor).tick()["applied"] == 1
    assert len(stores["live"].replay()) == 2


def test_unmatched_receipts_are_retained_without_inventing_identity(ingestion):
    monitor, _, _, clock, client = ingestion
    clock[0] += timedelta(hours=4)
    assert callback(client, request_id="unknown").json["unmatched"] == 1
    blocked = monitor.history_outbox_events(state="blocked")
    assert blocked[0]["reason"] == "unmatched_prediction"
    assert blocked[0]["received_at"] == utc_timestamp(clock[0])
    assert blocked[0]["source_request_id"] == "unknown"


def test_pre_activation_receipt_time_is_not_invented_and_retry_is_conservative(ingestion, tmp_path):
    _, stores, ingestor, clock, _ = ingestion
    legacy = MonitoringStore(tmp_path / "legacy.db")
    client = create_app(Predictor(), monitor=legacy, model_version="test",
                        clock=lambda: clock[0]).test_client()
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    consumer = HistoryIngestor(legacy, stores, ingestor.timezones)
    old = legacy.history_outbox_events(state="blocked")[0]
    assert old["reason"] == "pre_activation_receipt_time_unknown"
    assert old["received_at"] is None
    assert consumer.replay_pending()["applied"] == 0
    clock[0] += timedelta(hours=1)
    assert callback(client).json["duplicates"] == 1
    assert consumer.replay_pending()["applied"] == 1
    assert stores["live"].replay()[0]["available_at"] == utc_timestamp(clock[0])


def test_conflicting_and_ineligible_outcomes_remain_blocked(ingestion):
    monitor, stores, _, clock, client = ingestion
    assert classify(client, rows=[flight(123), flight(124)]).status_code == 200
    clock[0] += timedelta(hours=4)
    response = client.post("/labels", json={
        "mode": "live", "request_id": "request", "labels": ["on_time", "severe_delay"],
        "outcomes": [{"Cancelled": 1, "password": "do-not-copy"}, {"ARR_DELAY": 5}],
    })
    assert response.status_code == 200 and response.json["inserted"] == 2
    blocked = monitor.history_outbox_events(state="blocked", limit=1)
    assert blocked[0]["reason"] == "ineligible_outcome"
    assert "password" not in blocked[0]["outcome_context"]
    second = monitor.history_outbox_events(state="blocked", after_sequence=blocked[0]["sequence"])
    assert second[0]["reason"] == "invalid_or_conflicting_outcome"
    assert stores["live"].replay() == []
    clock[0] += timedelta(hours=1)
    response = callback(client, labels=["moderate_delay", "severe_delay"])
    assert response.json["conflicts"] == 2
    reasons = {event["reason"] for event in monitor.history_outbox_events(state="blocked")}
    assert "conflicting_monitoring_label" in reasons


def test_repeated_predictions_of_same_flight_have_one_history_effect(ingestion):
    monitor, stores, _, clock, client = ingestion
    assert classify(client, rows=[flight(123), flight(123)]).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client, labels=["severe_delay", "severe_delay"]).status_code == 200
    assert monitor.history_outbox_status()["applied"] == 2
    assert len(stores["live"].replay()) == 2
    with sqlite3.connect(stores["live"].path) as db:
        assert db.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 1


def test_unresolvable_local_schedule_is_retained_and_reported(ingestion):
    monitor, stores, _, clock, client = ingestion
    clock[0] = datetime(2023, 3, 12, 5, tzinfo=timezone.utc)
    row = dict(flight(123), FL_DATE="2023-03-12", CRS_DEP_TIME=230)
    assert classify(client, rows=[row]).status_code == 200
    clock[0] += timedelta(hours=5)
    assert callback(client).status_code == 200
    assert monitor.history_outbox_events(state="blocked")[0]["reason"] == "unresolved_schedule"
    assert stores["live"].replay() == []


def test_history_outbox_counts_are_available_on_authenticated_metrics(ingestion):
    monitor, _, ingestor, clock, _ = ingestion
    token = "test-read-token-" + "r" * 32
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0], history_ingestor=ingestor,
                        monitor_read_token=token).test_client()
    assert client.get("/metrics").status_code == 401
    assert classify(client, rows=[flight()]).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    response = client.get("/metrics", headers={"Authorization": "Bearer " + token})
    assert b'laia_history_outbox_events{state="blocked"} 1\n' in response.data
    assert b'laia_history_outbox_events{state="pending"} 0\n' in response.data


def test_enabled_outbox_without_consumer_warns_and_still_queues(ingestion, caplog):
    monitor, _, _, clock, _ = ingestion
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0]).test_client()
    assert "no replay consumer is configured" in caplog.text
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    assert monitor.history_outbox_status()["pending"] == 1


def test_callback_replay_is_bounded_and_backlog_can_be_drained(ingestion):
    monitor, stores, ingestor, clock, client = ingestion
    rows = [flight(number) for number in range(1, 102)]
    assert classify(client, rows=rows).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client, labels=["on_time"] * len(rows)).status_code == 200
    assert monitor.history_outbox_status() == {"pending": 1, "blocked": 0, "applied": 100}
    assert ingestor.replay_pending(limit=100)["applied"] == 1
    assert len(stores["live"].replay()) == len(rows)


def test_outbox_transaction_failure_does_not_acknowledge_label(ingestion):
    monitor, stores, _, clock, client = ingestion
    assert classify(client).status_code == 200
    with sqlite3.connect(monitor.path) as db:
        db.execute("""CREATE TRIGGER reject_history BEFORE INSERT ON history_outbox
                      BEGIN SELECT RAISE(ABORT, 'outbox unavailable'); END""")
    clock[0] += timedelta(hours=4)
    response = callback(client)
    assert response.status_code == 503
    assert response.json == {"error": "monitoring_unavailable"}
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 0, "applied": 0}
    assert stores["live"].replay() == []
    assert monitor.snapshot(as_of=utc_timestamp(clock[0]))["predictions"][0]["label"] is None


def test_pruning_monitoring_rows_does_not_remove_pending_history(ingestion, monkeypatch):
    monitor, stores, _, clock, client = ingestion
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    monkeypatch.setattr(stores["live"], "record",
                        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("offline")))
    assert callback(client).status_code == 200
    assert monitor.prune({"live": "2024-01-01T00:00:00.000000Z"}) == 1
    assert monitor.history_outbox_status()["pending"] == 1
    event = monitor.history_outbox_events()[0]
    assert event["flight_identity"] is not None and event["received_at"] == utc_timestamp(clock[0])


@pytest.mark.parametrize("failure", [sqlite3.OperationalError, SchemaCompatibilityError])
def test_worker_recovers_on_start_and_retries_storage_failure(ingestion, monkeypatch, caplog, failure):
    monitor, stores, ingestor, clock, _ = ingestion
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0]).test_client()
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    restarted = HistoryIngestor(MonitoringStore(monitor.path), stores, ingestor.timezones)
    worker = HistoryReplayWorker(restarted)
    tick = worker.tick
    calls = []

    def interrupted():
        calls.append(True)
        if len(calls) == 1:
            raise failure("temporary storage failure")
        return tick()

    class Stop:
        waits = 0

        def is_set(self):
            return self.waits >= 2

        def wait(self, interval):
            assert interval == worker.interval_seconds
            self.waits += 1

    monkeypatch.setattr(worker, "tick", interrupted)
    worker.run(Stop())
    assert len(calls) == 2
    assert monitor.history_outbox_status()["applied"] == 1
    assert stores["live"].replay()[0]["available_at"] == utc_timestamp(clock[0])
    assert "durable pending receipts will be retried" in caplog.text


@pytest.mark.parametrize("damage", ["version", "namespace", "column"])
def test_history_schema_incompatibility_keeps_callback_pending_for_recovery(ingestion, damage, caplog):
    monitor, stores, ingestor, clock, client = ingestion
    assert classify(client).status_code == 200
    db = sqlite3.connect(stores["live"].path)
    with db:
        if damage == "version":
            db.execute("PRAGMA user_version=3")
        elif damage == "namespace":
            db.execute("UPDATE history_store_metadata SET namespace='sandbox'")
        else:
            db.execute("ALTER TABLE receipts RENAME COLUMN provenance TO incompatible")
    db.close()
    clock[0] += timedelta(hours=4)
    receipt = utc_timestamp(clock[0])
    assert callback(client).status_code == 200
    assert monitor.history_outbox_status() == {"pending": 1, "blocked": 0, "applied": 0}
    assert "History store write failed; receipt remains pending" in caplog.text
    db = sqlite3.connect(stores["live"].path)
    with db:
        if damage == "version":
            db.execute("PRAGMA user_version=2")
        elif damage == "namespace":
            db.execute("UPDATE history_store_metadata SET namespace='live'")
        else:
            db.execute("ALTER TABLE receipts RENAME COLUMN incompatible TO provenance")
    db.close()
    assert HistoryReplayWorker(ingestor).tick()["applied"] == 1
    assert stores["live"].replay()[0]["available_at"] == receipt
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 0, "applied": 1}


def test_worker_fair_sweep_does_not_starve_other_namespace_or_old_retries(ingestion, monkeypatch):
    monitor, stores, ingestor, clock, _ = ingestion
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0]).test_client()
    for mode in ("live", "sandbox"):
        assert classify(client, mode=mode).status_code == 200
    clock[0] += timedelta(hours=4)
    for mode in ("live", "sandbox"):
        assert callback(client, mode=mode).status_code == 200
    original = stores["live"].record
    monkeypatch.setattr(stores["live"], "record",
                        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("offline")))
    worker = HistoryReplayWorker(ingestor, batch_size=1, max_batches=1)
    assert worker.tick() == dict(processed=1, applied=0, blocked=0, retry=1, sweep_complete=False)
    assert classify(client, request_id="later", rows=[flight(999)]).status_code == 200
    assert callback(client, request_id="later").status_code == 200
    assert worker.tick() == dict(processed=1, applied=1, blocked=0, retry=0, sweep_complete=True)
    assert len(stores["sandbox"].replay()) == 1
    assert worker.tick()["retry"] == 1
    assert monitor.history_outbox_status()["pending"] == 2
    monkeypatch.setattr(stores["live"], "record", original)
    recovered = HistoryReplayWorker(ingestor, batch_size=1, max_batches=2)
    assert recovered.tick()["applied"] == 2
    assert len(stores["live"].replay()) == 2


def test_audited_remediation_preserves_original_and_uses_new_availability(
        ingestion, monkeypatch, capsys):
    import json
    import sys
    from scripts.monitoring import history_replay

    monitor, stores, ingestor, clock, client = ingestion
    assert classify(client).status_code == 200
    resolve = ingestor._resolve
    monkeypatch.setattr(ingestor, "_resolve",
                        lambda *args: (_ for _ in ()).throw(ValueError("temporarily unresolved")))
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    original = monitor.history_outbox_events(state="blocked")[0]
    monkeypatch.setattr(ingestor, "_resolve", resolve)
    clock[0] += timedelta(hours=1)
    options = dict(operation_id="repair-1", actor="test-operator", reason="verified schedule restoration",
                   requested_at=clock[0])
    with sqlite3.connect(monitor.path) as db:
        db.execute("""CREATE TRIGGER reject_remediation BEFORE INSERT ON history_remediations
                      BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="audit unavailable"):
        monitor.remediate_history_event(original["sequence"], **options)
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 1, "applied": 0}
    with sqlite3.connect(monitor.path) as db:
        db.execute("DROP TRIGGER reject_remediation")
    audit = monitor.remediate_history_event(original["sequence"], **options)
    assert monitor.remediate_history_event(
        original["sequence"], **dict(options, requested_at=clock[0] + timedelta(days=1))) == audit
    with pytest.raises(ValueError, match="Conflicting history remediation"):
        monitor.remediate_history_event(original["sequence"], **dict(options, reason="different"))
    assert HistoryReplayWorker(ingestor).tick()["applied"] == 1
    assert monitor.history_outbox_events(state="blocked") == [original]
    receipt = stores["live"].replay()[0]
    assert receipt["available_at"] == utc_timestamp(clock[0]) > original["received_at"]
    assert receipt["provenance"].startswith("history-remediation:")
    from laia_flights.features.historical_rates import Flight
    target = Flight("remediation-cutoff-probe", "JFK", "LAX",
                    datetime.fromisoformat(receipt["scheduled_local"]) + timedelta(days=1))
    assert [stores["live"].estimate(
        target, cutoff=cutoff, group="route", alpha=2, min_support=1).count
        for cutoff in (clock[0], clock[0] + timedelta(microseconds=1))] == [0, 1]
    monkeypatch.setattr(sys, "argv", [
        "history_replay", "remediate", "--monitor-db", str(monitor.path),
        "--sequence", str(original["sequence"]), "--operation-id", options["operation_id"],
        "--actor", options["actor"], "--reason", options["reason"]])
    assert history_replay.main() == 0
    assert json.loads(capsys.readouterr().out) == audit
    monkeypatch.setattr(sys, "argv", ["history_replay", "status", "--monitor-db", str(monitor.path)])
    assert history_replay.main() == 0
    status = json.loads(capsys.readouterr().out)
    assert status["counts"] == {"pending": 0, "blocked": 1, "applied": 1}
    assert "flight_identity" not in status["blocked"][0]


@pytest.mark.parametrize("seed_label", ["severe_delay", "on_time"])
def test_audited_retry_handles_seed_age_without_overwriting_conflicting_labels(ingestion, seed_label):
    from laia_flights.features.historical_rates import Flight
    from laia_flights.monitoring.history_ingestion import resolve_history_departure
    from laia_flights.monitoring.identity import extract_flight_identity, flight_key

    monitor, stores, ingestor, clock, client = ingestion
    raw = flight(123)
    identity = extract_flight_identity(raw, required=True)
    scheduled = resolve_history_departure(identity, raw, ingestor.timezones)
    activation = clock[0] + timedelta(hours=5)
    stores["live"].record(identity, Flight(flight_key(identity), "JFK", "LAX", scheduled,
                                           raw["CRS_ELAPSED_TIME"]),
                          seed_label, activation, event_id="synthetic-seed", provenance="seed")
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200
    original = monitor.history_outbox_events(state="blocked")[0]
    assert original["reason"] == "conflicting_history_event"
    clock[0] = activation + timedelta(hours=1)
    monitor.remediate_history_event(original["sequence"], operation_id="seed-retry", actor="test-operator",
                                    reason="verify same-label seed overlap", requested_at=clock[0])
    result = HistoryReplayWorker(ingestor).tick()
    assert result["applied"] == int(seed_label == "severe_delay")
    assert result["blocked"] == int(seed_label != "severe_delay")
    receipts = stores["live"].replay()
    expected = [utc_timestamp(activation)]
    if seed_label == "severe_delay":
        expected.append(utc_timestamp(clock[0]))
    assert [item["available_at"] for item in receipts] == expected
    with sqlite3.connect(stores["live"].path) as db:
        assert db.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 1
        assert db.execute("SELECT label FROM history").fetchone()[0] == seed_label


def test_semantic_conflicts_and_missing_identity_cannot_be_remediated(ingestion):
    monitor, _, _, clock, client = ingestion
    assert classify(client, rows=[flight(), flight(124)]).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client, labels=["on_time", "severe_delay"]).status_code == 200
    assert callback(client, labels=["moderate_delay", "on_time"]).status_code == 200
    blocked = monitor.history_outbox_events(state="blocked")
    assert {event["reason"] for event in blocked} == {"missing_identity", "conflicting_monitoring_label"}
    for event in blocked:
        with pytest.raises(ValueError, match="not eligible"):
            monitor.remediate_history_event(event["sequence"], operation_id=str(event["sequence"]),
                                            actor="test-operator", reason="cannot force",
                                            requested_at=clock[0])


def test_release_guard_failure_retries_without_writing_or_creating_missing_databases(ingestion):
    monitor, stores, ingestor, clock, _ = ingestion
    client = create_app(Predictor(), monitor=monitor, model_version="test",
                        clock=lambda: clock[0]).test_client()
    assert classify(client).status_code == 200
    clock[0] += timedelta(hours=4)
    assert callback(client).status_code == 200

    def incompatible(mode, db):
        raise ValueError("model/history mismatch")

    guarded = HistoryIngestor(monitor, stores, ingestor.timezones, history_validator=incompatible)
    assert HistoryReplayWorker(guarded).tick()["retry"] == 1
    assert stores["live"].replay() == []
    assert monitor.history_outbox_status()["pending"] == 1
    stores["live"].path.rename(stores["live"].path.with_suffix(".missing"))
    assert HistoryReplayWorker(ingestor).tick()["retry"] == 1
    assert not stores["live"].path.exists()
    monitor.path.rename(monitor.path.with_suffix(".missing"))
    with pytest.raises(sqlite3.OperationalError):
        HistoryReplayWorker(ingestor).tick()
    assert not monitor.path.exists()
