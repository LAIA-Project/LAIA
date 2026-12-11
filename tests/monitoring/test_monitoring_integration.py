"""Exercise inference, durable shipping, delayed labels and private reporting."""
from datetime import datetime, timedelta
import json
from queue import Queue
import sqlite3
from threading import Thread
import time
from types import SimpleNamespace

import pytest
from werkzeug.serving import make_server

from laia_flights.serving.api import create_app
from laia_flights.features import fingerprint, load_config
from laia_flights.monitoring.service import create_monitoring_app, report_for, prometheus_metrics
from laia_flights.monitoring.sink import create_sink_app
from laia_flights.monitoring.store import MonitoringStore
from scripts.monitoring.monitoring import demo, initialize, main


WRITE_TOKEN = "test-write-token-" + "w" * 32
READ_TOKEN = "test-read-token-" + "r" * 32
NOW = "2023-03-02T12:00:00Z"
WINDOW = dict(start="2023-03-02T00:00:00Z", end=NOW, as_of=NOW,
              thresholds={"minimum_support": 1, "minimum_severe_support": 1})


class Predictor:
    config = load_config()
    config_hash = fingerprint(config)

    def predict(self, records):
        classes = {800: "on_time", 1200: "moderate_delay", 2200: "severe_delay"}
        return [classes.get(row["CRS_DEP_TIME"], "on_time") for row in records]


def flight(hour=800, **changes):
    return dict(FL_DATE="2023-03-02", OP_UNIQUE_CARRIER="AA", ORIGIN="JFK", DEST="LAX",
                CRS_DEP_TIME=hour, CRS_ARR_TIME=1050, CRS_ELAPSED_TIME=350, DISTANCE=2475, **changes)


def monitored(store, predictor=None):
    return create_app(predictor or Predictor(), monitor=store, model_version="test-v1",
                      clock=lambda: datetime.fromisoformat("2023-03-02T10:00:00+00:00"),
                      monitor_read_token=READ_TOKEN).test_client()


def test_request_batch_counts_error_separation_and_unchanged_contract(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    client = monitored(store)
    rows = [flight(800), flight(1200), flight(2200), flight(800)]
    rows[0].update(ARR_DELAY=9999, password="must-never-be-stored")
    response = client.post("/classify", json={"instances": rows, "mode": "live"})
    assert response.json == {"classifications": ["on_time", "moderate_delay", "severe_delay", "on_time"]}
    request_id = response.headers["X-Request-ID"]
    bad = client.post("/classify", json={"instances": {}, "mode": "live"})
    assert bad.status_code == 400
    snapshot = store.snapshot(as_of=NOW)
    assert len(snapshot["requests"]) == 2
    assert len(snapshot["predictions"]) == 4
    assert [r["prediction_id"] for r in snapshot["predictions"]] == [f"{request_id}:{i}" for i in range(4)]
    assert all("password" not in r["features"] and "ARR_DELAY" not in r["features"]
               for r in snapshot["predictions"])
    report = report_for(store, **WINDOW)
    assert report["service"]["client_error_count"] == 1
    assert report["service"]["server_error_count"] == 0
    assert report["models"][0]["overall"]["status"] == "awaiting_labels"
    assert client.get("/metrics").status_code == 401
    metrics = client.get("/metrics", headers={"Authorization": "Bearer " + READ_TOKEN})
    assert b"laia_monitor_pending_events 2" in metrics.data


def test_fallback_rows_keep_positions_and_retain_only_valid_group_fields(tmp_path):
    class Capturing(Predictor):
        def predict(self, records):
            assert records == [flight(2200), flight(1200)]
            return super().predict(records)

    store = MonitoringStore(tmp_path / "spool.sqlite3")
    client = monitored(store, Capturing())
    missing = dict(flight(800), DISTANCE=None, ARR_DELAY=200)
    bad_type = dict(flight(800), CRS_DEP_TIME="800", Origin="LGA")
    bad_type["Reporting_Airline"] = bad_type.pop("OP_UNIQUE_CARRIER")
    response = client.post("/classify", json={"mode": "live", "instances": [flight(2200), None, missing,
                                                                            flight(1200), bad_type]})
    assert response.status_code == 200
    assert response.json == {"classifications": ["severe_delay", "on_time", "on_time", "moderate_delay", "on_time"]}
    rows = store.snapshot(as_of=NOW)["predictions"]
    assert [row["fallback"] for row in rows] == [False, True, True, False, True]
    assert rows[1]["features"] == {}
    assert rows[2]["features"] == {"OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK"}
    assert rows[4]["features"] == {"OP_UNIQUE_CARRIER": "AA"}
    model = report_for(store, **WINDOW)["models"][0]
    assert model["overall"]["fallback_ratio"] == pytest.approx(.6)
    airline, origin = (model["subgroups"][scope] for scope in ("airline", "origin"))
    assert airline["AA"]["prediction_count"] == 4
    assert airline["__missing__"]["prediction_count"] == 1
    assert origin["JFK"]["prediction_count"] == 3
    assert origin["__missing__"]["prediction_count"] == 2


@pytest.mark.parametrize("failure", ["raise", "unknown_class"])
def test_failed_model_records_error_without_predictions(tmp_path, failure):
    class Broken(Predictor):
        def predict(self, records):
            if failure == "raise":
                raise RuntimeError("internal failure")
            return ["late"] * len(records)
    store = MonitoringStore(tmp_path / "events.sqlite3")
    response = monitored(store, Broken()).post("/classify", json={"instances": [flight()]})
    assert response.status_code == 500
    assert response.json == {"error": "prediction_failed"}
    assert not store.snapshot(as_of=NOW)["predictions"]
    assert store.snapshot(as_of=NOW)["requests"][0]["status_code"] == 500


def test_storage_failure_does_not_acknowledge_unrecorded_predictions():
    class Unwritable:
        def record_request(self, **kwargs):
            raise OSError("disk unavailable")
    response = monitored(Unwritable()).post("/classify", json={"instances": [flight()]})
    assert response.status_code == 503
    assert response.json == {"error": "monitoring_unavailable"}
    assert "X-Request-ID" not in response.headers
    unhealthy = monitored(Unwritable()).get("/health")
    assert unhealthy.status_code == 503
    assert unhealthy.json["monitoring_ready"] is False


def test_schema_incompatibility_is_retryable_not_an_invalid_delivery(tmp_path, caplog):
    producer = MonitoringStore(tmp_path / "producer.db")
    assert monitored(producer).post("/classify", json={"instances": [flight()]}).status_code == 200
    event = producer.export_requests()[0]
    central = MonitoringStore(tmp_path / "central.db")
    app = create_monitoring_app(
        central, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN,
        clock=lambda: datetime.fromisoformat(NOW.replace("Z", "+00:00")))
    app.extensions["stop_monitoring_worker"]()
    client = app.test_client()
    db = sqlite3.connect(central.path)
    with db:
        db.execute("PRAGMA user_version=5")
    db.close()
    response = client.post("/ingest", headers={"Authorization": "Bearer " + WRITE_TOKEN},
                           json={"events": [event]})
    assert response.status_code == 503
    assert response.json == {"error": "monitoring_unavailable"}
    assert "ingestion was not acknowledged" in caplog.text
    assert client.get("/healthz").status_code == 503
    db = sqlite3.connect(central.path)
    with db:
        assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0
        db.execute("PRAGMA user_version=4")
    db.close()
    response = client.post("/ingest", headers={"Authorization": "Bearer " + WRITE_TOKEN},
                           json={"events": [event]})
    assert response.status_code == 200 and response.json["inserted"] == 1


def test_monitoring_disabled_has_no_side_effects_or_new_routes():
    client = create_app(Predictor()).test_client()
    response = client.post("/classify", json={"instances": [flight()]})
    assert response.status_code == 200
    assert "X-Request-ID" not in response.headers
    assert client.get("/metrics").status_code == 404


def test_unusable_metadata_bad_label_positions_and_resized_attempts_are_tolerated(tmp_path):
    store = MonitoringStore(tmp_path / "spool.sqlite3")
    client = monitored(store)
    rows = [flight(800), flight(1200), flight(2200)]
    loose = client.post("/classify", json={"instances": rows, "mode": None, "request_id": 12345})
    assert loose.status_code == 200
    assert loose.json == client.post("/classify", json={"instances": rows}).json
    assert [(r["mode"], r["source_request_id"]) for r in store.snapshot(as_of=NOW)["requests"]] == [("manual", None)] * 2

    client.post("/classify", json={"instances": rows, "mode": "live", "request_id": "course-2"})
    client.post("/classify", json={"instances": rows[:2], "mode": "live", "request_id": "course-2"})
    outcome = {"ARR_DELAY": -5}
    callback = {"request_id": "course-2", "mode": "live", "labels": ["on_time", None, "severe_delay"],
                "outcomes": [outcome, outcome, "not-an-object"]}
    response = client.post("/labels", json=callback)
    assert response.status_code == 200
    assert response.json == {"status": "received", "matched": 3, "inserted": 1, "duplicates": 0,
                             "conflicts": 2, "unmatched": 0, "invalid": 2}
    snapshot = store.snapshot(as_of=NOW, mode="live")
    sizes = {r["request_id"]: r["batch_size"] for r in snapshot["requests"]}
    assert [row["label"] for row in snapshot["predictions"] if sizes[row["request_id"]] == 3] == ["on_time", None, None]
    assert all(row["label"] is None for row in snapshot["predictions"] if sizes[row["request_id"]] == 2)

    assert client.post("/labels", json={**callback, "labels": "on_time"}).status_code == 400
    assert client.post("/labels", json={**callback, "request_id": 7}).status_code == 400
    assert client.post("/labels", json=[]).status_code == 400
    metrics = client.get("/metrics", headers={"Authorization": "Bearer " + READ_TOKEN}).data.decode()
    assert 'laia_monitor_label_deliveries_total{mode="live",status="200"} 1\n' in metrics
    assert 'laia_monitor_label_deliveries_total{mode="live",status="400"} 2\n' in metrics
    assert 'laia_monitor_label_deliveries_total{mode="unknown",status="400"} 1\n' in metrics
    assert 'laia_monitor_label_rows_total{mode="live",result="invalid"} 2\n' in metrics
    assert 'laia_monitor_label_rows_total{mode="live",result="conflicts"} 2\n' in metrics


def test_real_http_shipping_then_labels_and_authenticated_metrics(tmp_path):
    from laia_flights.monitoring.transport import ship_once
    producer = MonitoringStore(tmp_path / "producer.sqlite3")
    central = MonitoringStore(tmp_path / "central.sqlite3")
    now = datetime.fromisoformat("2023-03-02T10:00:00+00:00")
    producer_client = create_app(Predictor(), monitor=producer, model_version="test-v1",
                                 clock=lambda: now).test_client()
    rows = [flight(800), flight(2200)]
    manual = producer_client.post("/classify", json={"instances": rows})
    payload = {"instances": rows, "mode": "live", "request_id": "course-1", "unused": 42}
    first = producer_client.post("/classify", json=payload)
    repeated = producer_client.post("/classify", json=payload)
    sandbox = producer_client.post("/classify", json={**payload, "mode": "sandbox"})
    assert first.status_code == repeated.status_code == sandbox.status_code == 200
    assert first.json == repeated.json == sandbox.json == manual.json
    assert len({response.headers["X-Request-ID"] for response in (first, repeated, manual, sandbox)}) == 4
    now += timedelta(hours=3)
    callback = {"request_id": "course-1", "mode": "live", "labels": ["on_time", "severe_delay"],
                "outcomes": [{"ARR_DELAY": -5, "CARRIER_DELAY": None}, {"ARR_DELAY": 75, "TAXI_IN": 10.0}]}
    assert producer_client.post("/labels", json={**callback, "outcomes": None}).status_code == 400
    accepted = producer_client.post("/labels", json=callback)
    assert accepted.status_code == 200
    assert accepted.json == {"status": "received", "matched": 4, "inserted": 4, "duplicates": 0,
                             "unmatched": 0, "conflicts": 0, "invalid": 0}
    now += timedelta(minutes=10)
    assert producer_client.post("/labels", json=callback).json["duplicates"] == 4
    unmatched = producer_client.post("/labels", json={**callback, "request_id": "unknown"})
    assert unmatched.status_code == 200 and unmatched.json["unmatched"] == 2
    assert not central.snapshot(as_of=now)["predictions"]

    wire_batches = []
    app = create_monitoring_app(central, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN,
                                report_options=WINDOW, clock=lambda: now)
    from flask import request

    @app.before_request
    def observe_wire_delivery():
        if request.path == "/ingest":
            wire_batches.append(request.get_json())

    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = ship_once(producer, f"http://127.0.0.1:{server.server_port}", WRITE_TOKEN)
        assert result["sent"] == 4 and result["labels_sent"] == 4
        assert [len(batch["events"]) for batch in wire_batches] == [4, 0]
        assert len(wire_batches[1]["labels"]) == 4
        assert producer.queue_status("central")["pending_count"] == 0
        assert len(central.snapshot(as_of=NOW)["predictions"]) == 8
        assert ship_once(producer, f"http://127.0.0.1:{server.server_port}", WRITE_TOKEN)["sent"] == 0
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
        app.extensions["stop_monitoring_worker"]()
    client = app.test_client()
    assert client.get("/healthz").status_code == 200
    assert client.get("/report").status_code == 401
    assert client.get("/report", headers={"Authorization": "Bearer " + WRITE_TOKEN}).status_code == 401
    assert client.post("/ingest", json={"events": []},
                       headers={"Authorization": "Bearer " + READ_TOKEN}).status_code == 401
    headers = {"Authorization": "Bearer " + READ_TOKEN}
    assert client.get("/report", headers=headers).json["prediction_count"] == 0
    assert not any(row["label"] for row in central.snapshot(as_of=NOW)["predictions"])
    labeled = central.snapshot(as_of=now, mode="live")["predictions"]
    assert [row["outcome"] for row in labeled] == callback["outcomes"] * 2
    assert all(row["label_available_at"] == "2023-03-02T13:00:00.000000Z" for row in labeled)
    assert all(row["label"] is None for row in central.snapshot(as_of=now, mode="sandbox")["predictions"])
    write = {"Authorization": "Bearer " + WRITE_TOKEN}
    wire_retry = client.post("/ingest", headers=write, json=wire_batches[1])
    assert wire_retry.status_code == 200
    assert wire_retry.json["labels"] == {"inserted": 0, "duplicates": 4, "expired": 0, "conflicts": 0}
    old_event = {key: value for key, value in wire_batches[0]["events"][0].items()
                 if key not in ("mode", "source_request_id")}
    old_retry = client.post("/ingest", headers=write, json={"events": [old_event]})
    assert old_retry.status_code == 200 and old_retry.json == {"inserted": 0, "duplicates": 1}
    after = report_for(central, **dict(WINDOW, as_of="2023-03-02T14:00:00Z"))
    assert after["models"][0]["overall"]["metrics"]["accuracy"] == 1
    assert after["label_delay_seconds"] == {"p50": 10800, "p95": 10800}
    assert "laia_monitor_severe_recall" in prometheus_metrics(after)
    assert "NaN" not in json.dumps(after, allow_nan=False)


def test_conflicting_central_label_does_not_block_the_shipper(tmp_path, monkeypatch, caplog):
    from laia_flights.monitoring import transport

    producer = MonitoringStore(tmp_path / "spool.sqlite3")
    central = MonitoringStore(tmp_path / "central.sqlite3")
    now = datetime.fromisoformat("2023-03-02T10:00:00+00:00")
    api = create_app(Predictor(), monitor=producer, model_version="test-v1", clock=lambda: now).test_client()
    app = create_monitoring_app(central, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN, clock=lambda: now)
    receiver = app.test_client()
    acknowledgements = []

    def deliver(_opener, _endpoint, token, body, _timeout):
        reply = receiver.post("/ingest", headers={"Authorization": "Bearer " + token},
                              data=body, content_type="application/json")
        assert reply.status_code == 200
        acknowledgements.append(reply.json)
        return reply.json

    monkeypatch.setattr(transport, "_acknowledge", deliver)
    correlation = {"mode": "live", "request_id": "cli-label-conflict"}
    target = "http://127.0.0.1:8002"
    try:
        batch = api.post("/classify", json={**correlation, "instances": [flight(800), flight(2200)]})
        assert transport.ship_once(producer, target, WRITE_TOKEN)["sent"] == 1
        central.import_labels([{"prediction_id": batch.headers["X-Request-ID"] + ":0", "classification": "on_time",
                                "available_at": "2023-03-02T11:00:00Z"}])
        now += timedelta(hours=2)
        callback = api.post("/labels", json={**correlation, "labels": ["severe_delay", "moderate_delay"],
                                             "outcomes": [{"ARR_DELAY": 75}, {"ARR_DELAY": 30}]})
        assert callback.json["inserted"] == 2
        result = transport.ship_once(producer, target, WRITE_TOKEN)
        assert result["labels_sent"] == 2 and result["pending_count"] == 0
        assert producer.get_checkpoint("central:labels") == 2
        assert acknowledgements[-1]["labels"] == {"inserted": 1, "duplicates": 0, "expired": 0, "conflicts": 1}
        rows = central.snapshot(as_of=now)["predictions"]
        assert [(row["label"], row["outcome"]) for row in rows] == [
            ("on_time", None), ("moderate_delay", {"ARR_DELAY": 30})]
        assert "Monitoring label delivery had 1 conflicts" in caplog.text
    finally:
        app.extensions["stop_monitoring_worker"]()


@pytest.mark.parametrize("changes", [
    {"start": "2023-03-03T00:00:00Z"},
    {"end": "2023-03-03T00:00:00Z"},
    {"baseline_start": "2023-03-02T01:00:00Z", "baseline_end": "2023-03-02T02:00:00Z"},
    {"baseline_start": "2023-03-01T00:00:00Z"},
])
def test_report_rejects_future_or_overlapping_windows(tmp_path, changes):
    with pytest.raises(ValueError):
        report_for(MonitoringStore(tmp_path / "events.sqlite3"), **dict(WINDOW, **changes))


def test_notification_sink_records_only_authorized_test_alerts(tmp_path):
    output = tmp_path / "notifications.jsonl"
    client = create_sink_app(output, READ_TOKEN).test_client()
    payload = {"alerts": [{"status": "firing", "labels": {"alertname": "TestAlert", "mode": "sandbox", "secret": "drop"}}]}
    assert client.post("/alerts", json=payload).status_code == 401
    assert not output.exists()
    response = client.post("/alerts", json=payload, headers={"Authorization": "Bearer " + READ_TOKEN})
    assert response.json == {"received": 1}
    event = json.loads(output.read_text())
    assert event["alerts"] == [{"status": "firing", "labels": {"alertname": "TestAlert", "mode": "sandbox"}}]


def test_init_creates_distinct_credentials_without_printing_or_overwriting(tmp_path, capsys):
    path = tmp_path / "runtime"
    assert initialize(path)["secrets_created"] == 3
    tokens = [(path / "secrets" / name).read_text().strip()
              for name in ("ingest_token", "read_token", "grafana_password")]
    assert len(set(tokens)) == 3
    assert all(len(token) >= 24 for token in tokens)
    assert all(b"\r" not in (path / "secrets" / name).read_bytes()
               for name in ("ingest_token", "read_token", "grafana_password"))
    environment = (path / ".env").read_text()
    assert "LAIA_REPORT_INTERVAL_SECONDS=5" in environment.splitlines()
    assert all(token not in environment for token in tokens)
    assert not capsys.readouterr().out
    with pytest.raises(FileExistsError):
        initialize(path)


def test_shipper_keeps_shipping_and_retries_failed_cleanup_after_sixty_seconds(tmp_path, monkeypatch, capsys):
    from laia_flights.monitoring import transport
    from scripts.monitoring import monitoring

    store = MonitoringStore(tmp_path / "spool.sqlite3")
    calls = []
    ticks = iter((0, 0, 0, 59, 60, 60))

    def ship(*_args, **_kwargs):
        if calls.count("ship") == 3:
            raise KeyboardInterrupt
        calls.append("ship")
        return {"pending_count": 0}

    def prune(*_args, **_kwargs):
        calls.append("prune")
        raise sqlite3.OperationalError("private-spool-path")

    monkeypatch.setattr(transport, "read_secret", lambda _path: WRITE_TOKEN)
    monkeypatch.setattr(transport, "ship_once", ship)
    monkeypatch.setattr(MonitoringStore, "prune", prune)
    monkeypatch.setattr(monitoring, "time", SimpleNamespace(monotonic=lambda: next(ticks), sleep=lambda _: None))
    with pytest.raises(KeyboardInterrupt):
        main(["ship", "--db", str(store.path), "--interval", "5"])

    assert calls == ["ship", "prune", "ship", "ship", "prune"]
    assert capsys.readouterr().err.splitlines() == ["Monitoring retention cleanup failed. Retrying in 60 seconds."] * 2


def test_non_ascii_auth_is_rejected_without_server_error(tmp_path):
    app = create_monitoring_app(MonitoringStore(tmp_path / "central.sqlite3"),
                                ingest_token=WRITE_TOKEN, read_token=READ_TOKEN, report_options=WINDOW)
    assert app.test_client().get("/report", headers={"Authorization": "Bearer café"}).status_code == 401


def test_default_model_window_reaches_label_sla_without_diluting_live_service(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    early = store.record_request(request_id="outside-window", occurred_at="2023-02-28T12:00:00Z", mode="live",
                                 model_version="v1", config_sha256="config", status_code=200,
                                 latency_ms=10, records=[flight()], classifications=["on_time"])
    store.import_labels([dict(prediction_id=early[0], classification="on_time", available_at="2023-03-04T11:00:00Z")])
    store.record_request(request_id="old", occurred_at="2023-03-01T12:00:00Z", mode="live",
                         model_version="v1", config_sha256="config", status_code=200,
                         latency_ms=10, records=[flight()], classifications=["on_time"])
    store.record_request(request_id="now", occurred_at="2023-03-04T11:59:00Z", mode="live",
                         model_version="v1", config_sha256="config", status_code=500, latency_ms=10)
    report = report_for(store, as_of="2023-03-04T12:00:00Z", thresholds={"minimum_support": 1})
    assert report["prediction_count"] == 1
    assert report["models"][0]["overall"]["mature_count"] == 1
    assert report["label_delay_seconds"] == {"p50": 342000, "p95": 342000}
    assert any(a["kind"] == "label_coverage" for a in report["alerts"])
    assert report["service"]["request_count"] == 1
    assert report["service"]["server_error_rate"] == 1


def test_service_windows_capture_sparse_live_errors_and_limit_sandbox(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    now = datetime.fromisoformat(NOW.replace("Z", "+00:00"))
    for mode, interval in (("live", 30), ("manual", 30), ("sandbox", 5)):
        for i in range(13):
            store.record_request(request_id=f"{mode}-{i}", occurred_at=now - timedelta(minutes=1 + interval * i),
                                 model_version="v1", config_sha256="config", mode=mode,
                                 status_code=500 if mode == "live" and i == 0 else 200, latency_ms=10)

    live = report_for(store, as_of=now)
    assert live["window"]["service_start"] == "2023-03-02T06:00:00.000000Z"
    assert live["service"]["request_count"] == 12
    assert live["service"]["server_error_count"] == 1
    assert any(alert["kind"] == "service_error_rate" for alert in live["alerts"])
    assert report_for(store, as_of=now, mode="manual")["service"]["request_count"] == 12
    sandbox = report_for(store, as_of=now, mode="sandbox")
    assert sandbox["window"]["service_start"] == "2023-03-02T11:00:00.000000Z"
    assert sandbox["service"]["request_count"] == 12
    replay = report_for(store, start=now - timedelta(hours=2), as_of=now, mode="sandbox")
    assert replay["service"]["request_count"] == 13


@pytest.mark.parametrize("fail_prune", [False, True])
def test_cached_reports_separate_live_and_sandbox_windows(tmp_path, monkeypatch, caplog, fail_prune):
    from laia_flights.monitoring import service

    ticks = Queue()

    class ControlledTick:
        def wait(self, _seconds):
            return ticks.get()

        def set(self):
            ticks.put(True)

    monkeypatch.setattr(service, "Event", ControlledTick)
    store = MonitoringStore(tmp_path / "events.sqlite3")
    if fail_prune:
        def prune(_cutoffs):
            raise sqlite3.OperationalError("database is locked")

        monkeypatch.setattr(store, "prune", prune)
    now = datetime.fromisoformat(NOW.replace("Z", "+00:00"))
    app = create_monitoring_app(store, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN, clock=lambda: now)
    client = app.test_client()
    headers = {"Authorization": "Bearer " + READ_TOKEN}
    for mode, minutes, carrier in (("live", 1, "AA"), ("sandbox", 1, "ZZ"), ("sandbox", 61, "XX"),
                                   ("manual", 1, "BB")):
        store.record_request(request_id=f"{mode}-{minutes}", occurred_at=now - timedelta(minutes=minutes),
                             model_version="model", config_sha256="config", status_code=200, latency_ms=3,
                             records=[dict(flight(), OP_UNIQUE_CARRIER=carrier)], classifications=["on_time"],
                             mode=mode, fallback=[mode == "live"])
    try:
        assert client.get("/report", headers=headers).json["prediction_count"] == 0
        assert b"laia_monitor_fallback_ratio" not in client.get("/metrics", headers=headers).data
        ticks.put(False)
        deadline = time.monotonic() + 5
        while client.get("/report", headers=headers).json["prediction_count"] == 0 and time.monotonic() < deadline:
            time.sleep(.01)
        live = client.get("/report", headers=headers).json
        sandbox = client.get("/report?mode=sandbox", headers=headers).json
        assert live["mode"] == "live" and live["prediction_count"] == 1
        assert sandbox["mode"] == "sandbox" and sandbox["prediction_count"] == 1
        assert list(live["models"][0]["subgroups"]["airline"]) == ["AA"]
        assert list(sandbox["models"][0]["subgroups"]["airline"]) == ["ZZ"]
        if fail_prune:
            assert "Monitoring retention cleanup failed" in caplog.text
        metrics = client.get("/metrics", headers=headers).data
        assert b'laia_monitor_requests{mode="sandbox",outcome="success"} 1' in metrics
        assert b'laia_monitor_fallback_ratio{config_sha256="config",group="all",mode="live",' in metrics
    finally:
        app.extensions["stop_monitoring_worker"]()


@pytest.mark.parametrize("fixed", ["as_of", "end"])
def test_fixed_window_replay_refreshes_without_pruning_history(tmp_path, monkeypatch, fixed):
    from laia_flights.monitoring import service

    ticks = Queue()

    class ControlledTick:
        def wait(self, _seconds):
            return ticks.get()

        def set(self):
            ticks.put(True)

    monkeypatch.setattr(service, "Event", ControlledTick)
    store = MonitoringStore(tmp_path / "events.sqlite3")
    pruned = []
    monkeypatch.setattr(store, "prune", pruned.append)
    options = WINDOW if fixed == "as_of" else {key: value for key, value in WINDOW.items() if key != "as_of"}
    app = create_monitoring_app(store, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN, report_options=options)
    store.record_request(request_id="replayed", occurred_at="2023-03-02T10:00:00Z", mode="live",
                         model_version="model", config_sha256="config", status_code=200, latency_ms=3,
                         records=[flight()], classifications=["on_time"])
    client = app.test_client()
    headers = {"Authorization": "Bearer " + READ_TOKEN}
    try:
        ticks.put(False)
        deadline = time.monotonic() + 5
        while client.get("/report", headers=headers).json["prediction_count"] == 0 and time.monotonic() < deadline:
            time.sleep(.01)
        assert client.get("/report", headers=headers).json["prediction_count"] == 1
        assert pruned == []
        orphan = {"prediction_id": "missing:0", "classification": "on_time", "available_at": NOW,
                  "outcome": {"ARR_DELAY": -5}, "mode": "live", "occurred_at": "2023-03-02T09:00:00Z"}
        rejected = client.post("/ingest", json={"events": [], "labels": [orphan]},
                               headers={"Authorization": "Bearer " + WRITE_TOKEN})
        assert rejected.status_code == 400
    finally:
        app.extensions["stop_monitoring_worker"]()


def test_synthetic_demo_and_backup_are_reproducible_local_evidence(tmp_path):
    output = tmp_path / "demo"
    assert demo(output)["synthetic"] is True
    pending = json.loads((output / "pending.json").read_text())
    evaluated = json.loads((output / "evaluated.json").read_text())
    assert pending["models"][0]["overall"]["status"] == "awaiting_labels"
    assert evaluated["models"][0]["overall"]["label_coverage"] == 1
    assert any(a["kind"] == "input_drift" for a in evaluated["alerts"])
    assert any(a["scope"] == "airline" and a["kind"] == "performance_drop" for a in evaluated["alerts"])
    backup = tmp_path / "backup.sqlite3"
    assert main(["backup", "--db", str(output / "events.sqlite3"), "--output", str(backup)]) == 0
    assert MonitoringStore(backup).snapshot(as_of="2023-03-03T00:00:00Z") == (
        MonitoringStore(output / "events.sqlite3").snapshot(as_of="2023-03-03T00:00:00Z"))
