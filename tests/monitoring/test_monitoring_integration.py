"""Exercise inference, durable shipping, delayed labels and private reporting."""
from datetime import datetime
import json
from threading import Thread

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
    response = client.post("/classify", json={"instances": rows})
    assert response.json == {"classifications": ["on_time", "moderate_delay", "severe_delay", "on_time"]}
    request_id = response.headers["X-Request-ID"]
    bad = client.post("/classify", data="{", content_type="application/json")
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


def test_failed_model_records_error_without_predictions(tmp_path):
    class Broken(Predictor):
        def predict(self, records):
            raise RuntimeError("internal failure")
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


def test_monitoring_disabled_has_no_side_effects_or_new_routes():
    client = create_app(Predictor()).test_client()
    response = client.post("/classify", json={"instances": [flight()]})
    assert response.status_code == 200
    assert "X-Request-ID" not in response.headers
    assert client.get("/metrics").status_code == 404


def test_real_http_shipping_then_labels_and_authenticated_metrics(tmp_path):
    from laia_flights.monitoring.transport import ship_once
    producer = MonitoringStore(tmp_path / "producer.sqlite3")
    central = MonitoringStore(tmp_path / "central.sqlite3")
    response = monitored(producer).post("/classify", json={"instances": [flight(800), flight(2200)]})
    app = create_monitoring_app(central, ingest_token=WRITE_TOKEN, read_token=READ_TOKEN,
                                report_options=WINDOW)
    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = ship_once(producer, f"http://127.0.0.1:{server.server_port}", WRITE_TOKEN)
        assert result["sent"] == 1
        assert producer.queue_status("central")["pending_count"] == 0
        assert len(central.snapshot(as_of=NOW)["predictions"]) == 2
        assert ship_once(producer, f"http://127.0.0.1:{server.server_port}", WRITE_TOKEN)["sent"] == 0
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
    client = app.test_client()
    assert client.get("/healthz").status_code == 200
    assert client.get("/report").status_code == 401
    assert client.get("/report", headers={"Authorization": "Bearer " + WRITE_TOKEN}).status_code == 401
    assert client.post("/ingest", json={"events": []},
                       headers={"Authorization": "Bearer " + READ_TOKEN}).status_code == 401
    headers = {"Authorization": "Bearer " + READ_TOKEN}
    before = client.get("/report", headers=headers)
    assert before.json["models"][0]["overall"]["metrics"] is None
    prefix = response.headers["X-Request-ID"]
    labels = [{"prediction_id": f"{prefix}:{i}", "classification": name,
               "available_at": "2023-03-02T13:00:00Z"}
              for i, name in enumerate(("on_time", "severe_delay"))]
    central.import_labels(labels)
    assert client.get("/report", headers=headers).json["models"][0]["overall"]["metrics"] is None
    after = report_for(central, **dict(WINDOW, as_of="2023-03-02T14:00:00Z"))
    assert after["models"][0]["overall"]["metrics"]["accuracy"] == 1
    assert "laia_monitor_severe_recall" in prometheus_metrics(after)
    assert "NaN" not in json.dumps(after, allow_nan=False)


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
    payload = {"alerts": [{"status": "firing", "labels": {"alertname": "TestAlert", "secret": "drop"}}]}
    assert client.post("/alerts", json=payload).status_code == 401
    assert not output.exists()
    response = client.post("/alerts", json=payload, headers={"Authorization": "Bearer " + READ_TOKEN})
    assert response.json == {"received": 1}
    event = json.loads(output.read_text())
    assert event["alerts"] == [{"status": "firing", "labels": {"alertname": "TestAlert"}}]


def test_init_creates_distinct_credentials_without_printing_or_overwriting(tmp_path, capsys):
    path = tmp_path / "runtime"
    assert initialize(path)["secrets_created"] == 3
    tokens = [(path / "secrets" / name).read_text().strip()
              for name in ("ingest_token", "read_token", "grafana_password")]
    assert len(set(tokens)) == 3
    assert all(len(token) >= 24 for token in tokens)
    assert all(b"\r" not in (path / "secrets" / name).read_bytes()
               for name in ("ingest_token", "read_token", "grafana_password"))
    assert all(token not in (path / ".env").read_text() for token in tokens)
    assert not capsys.readouterr().out
    with pytest.raises(FileExistsError):
        initialize(path)


def test_non_ascii_auth_is_rejected_without_server_error(tmp_path):
    app = create_monitoring_app(MonitoringStore(tmp_path / "central.sqlite3"),
                                ingest_token=WRITE_TOKEN, read_token=READ_TOKEN, report_options=WINDOW)
    assert app.test_client().get("/report", headers={"Authorization": "Bearer café"}).status_code == 401


def test_default_model_window_reaches_label_sla_without_diluting_live_service(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    store.record_request(request_id="old", occurred_at="2023-03-01T00:00:00Z",
                         model_version="v1", config_sha256="config", status_code=200,
                         latency_ms=10, records=[flight()], classifications=["on_time"])
    store.record_request(request_id="now", occurred_at="2023-03-04T11:59:00Z",
                         model_version="v1", config_sha256="config", status_code=500, latency_ms=10)
    report = report_for(store, as_of="2023-03-04T12:00:00Z", thresholds={"minimum_support": 1})
    assert report["models"][0]["overall"]["mature_count"] == 1
    assert any(a["kind"] == "label_coverage" for a in report["alerts"])
    assert report["service"]["request_count"] == 1
    assert report["service"]["server_error_rate"] == 1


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
