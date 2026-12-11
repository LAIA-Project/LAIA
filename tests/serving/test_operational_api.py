import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from threading import Barrier, Thread
from time import perf_counter

import pytest
from werkzeug.serving import make_server

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.monitoring.service import create_monitoring_app
from laia_flights.monitoring.store import MonitoringStore, backup_database, encode_outcome
from laia_flights.monitoring.transport import TransportError
from laia_operational.api import create_app
from laia_operational.ingestion import received_events
from laia_operational.monitoring import OperationalMonitoringStore
from laia_operational.serving import build_request_features
from scripts.deployment.benchmark_materialized_events import MaterializedAdapter, SyntheticSource, _measure
from scripts.deployment.operational_event_cache_prototype import EventDecoderCache
from scripts.deployment.operational_history_prototype import UnsortedHistoryStore
from scripts.deployment.operational_materialized_event_prototype import MaterializedEventCodec, MaterializedEventStore
from scripts.deployment.operational_wsgi import install_metrics, install_request_defaults


UTC = timezone.utc


def flight(day="2024-01-07", number=1, **overrides):
    return {
        "FL_DATE": day, "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": number,
        "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
        "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000,
        **overrides,
    }


class Predictor:
    def __init__(self):
        self.calls = []

    def predict(self, rows):
        self.calls.append(rows)
        return ["severe_delay" if row["prior_route_severe_delay"] == 1 else "on_time" for row in rows]


@pytest.fixture
def api(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    config = load_config()
    store = OperationalMonitoringStore(MonitoringStore(tmp_path / "monitor.sqlite"), config=config, timezones=zones)
    now = [datetime(2026, 12, 10, tzinfo=UTC)]
    expected, _ = build_request_features([flight()], "live", now[0], config, zones, store,
                                          max_history_rows=100)
    predictor = Predictor()
    app = create_app(predictor, config, zones, store, model_version="test",
                     expected_features=list(expected[0]), max_history_rows=100, clock=lambda: now[0])
    return app.test_client(), predictor, store, now


def test_callbacks_feed_same_database_and_retries_return_original_predictions(api):
    client, predictor, store, now = api
    first = {"request_id": "first", "mode": "live", "instances": [flight()]}
    response = client.post("/classify", json=first)
    assert response.status_code == 200 and response.json["classifications"] == ["on_time"]
    now[0] += timedelta(seconds=1)
    labels = {"request_id": "first", "mode": "live", "labels": ["severe_delay"],
              "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                            "ARR_TIME": 700, "ARR_DELAY": 70, "WEATHER_DELAY": None}]}
    assert client.post("/labels", json=labels).json["inserted"] == 1
    assert client.post("/labels", json=labels).json["duplicates"] == 1
    now[0] += timedelta(seconds=1)
    second = {"request_id": "second", "mode": "live", "instances": [flight("2024-01-09", 2)]}
    assert client.post("/classify", json=second).json["classifications"] == ["severe_delay"]
    assert client.post("/classify", json=first).json["classifications"] == ["on_time"]
    assert len(predictor.calls) == 2
    assert client.post("/classify", json={**first, "instances": [flight(DISTANCE=5)]}).status_code == 400
    isolated = {**second, "mode": "sandbox"}
    assert client.post("/classify", json=isolated).json["classifications"] == ["on_time"]
    with store.monitor._connection() as db:
        assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 3
        assert db.execute("SELECT COUNT(*) FROM labels").fetchone()[0] == 1


def test_assignment_requests_default_to_live_with_unique_ids(api):
    client, _, store, _ = api
    install_request_defaults(client.application)
    payload = {"instances": [flight()]}
    for _ in range(2):
        response = client.post("/classify", json=payload)
        assert response.status_code == 200
        assert response.json["classifications"] == ["on_time"]
    with store.monitor._connection() as db:
        rows = db.execute("SELECT mode, source_request_id FROM requests").fetchall()
    assert len(rows) == 2
    assert all(row["mode"] == "live" for row in rows)
    assert len({row["source_request_id"] for row in rows}) == 2


def test_assignment_defaults_preserve_explicit_metadata_validation(api):
    client, _, store, _ = api
    install_request_defaults(client.application)
    payload = {"request_id": "explicit", "mode": "sandbox", "instances": [flight()]}
    assert client.post("/classify", json=payload).status_code == 200
    assert client.post("/classify", json=payload).status_code == 200
    assert client.post("/classify", json={**payload, "mode": None}).status_code == 400
    assert client.post("/classify", json={**payload, "request_id": None}).status_code == 400
    with store.monitor._connection() as db:
        rows = db.execute("SELECT mode, source_request_id FROM requests").fetchall()
    assert len(rows) == 1
    assert rows[0]["mode"] == "sandbox" and rows[0]["source_request_id"] == "explicit"


def test_operational_backup_restores_history_and_idempotent_callbacks(api, tmp_path):
    client, _, store, now = api
    request = {"request_id": "backed-up", "mode": "live", "instances": [flight()]}
    callback = {"request_id": "backed-up", "mode": "live", "labels": ["severe_delay"],
                "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                              "ARR_TIME": 700, "ARR_DELAY": 70}]}
    assert client.post("/classify", json=request).status_code == 200
    now[0] += timedelta(seconds=1)
    assert client.post("/labels", json=callback).json["history_indexed"] == 1
    now[0] += timedelta(seconds=1)
    target = [flight("2024-01-09", 2)]
    expected = build_request_features(target, "live", now[0], store.config, store.timezones, store,
                                      max_history_rows=100)

    backup = tmp_path / "operational-backup.sqlite"
    backup_database(store.monitor.path, backup)
    restored = OperationalMonitoringStore(MonitoringStore(backup), config=store.config, timezones=store.timezones)
    actual = build_request_features(target, "live", now[0], restored.config, restored.timezones, restored,
                                    max_history_rows=100)
    assert actual == expected
    assert restored.existing("live", request["request_id"], request["instances"]) == ["on_time"]
    duplicate = restored.record_outcomes(
        "live", callback["request_id"], now[0], callback["labels"],
        [encode_outcome(callback["outcomes"][0])],
    )
    assert duplicate["duplicates"] == 1


def test_monitoring_shipper_preserves_operational_history_and_delivers_callbacks(api, tmp_path, monkeypatch, capsys):
    from laia_flights.monitoring import transport
    from scripts.monitoring.monitoring import main

    client, _, store, now = api
    now[0] -= timedelta(days=40)
    request = {"request_id": "ship", "mode": "live", "instances": [flight()]}
    callback = {"request_id": "ship", "mode": "live", "labels": ["severe_delay"],
                "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                              "ARR_TIME": 700, "ARR_DELAY": 70}]}
    assert client.post("/classify", json=request).status_code == 200
    now[0] += timedelta(seconds=1)
    central = MonitoringStore(tmp_path / "central.sqlite")
    token = "synthetic-token-" + "x" * 32
    receiver = create_monitoring_app(central, ingest_token=token, read_token="synthetic-read-" + "y" * 32,
                                     clock=lambda: now[0])
    receiver.extensions["stop_monitoring_worker"]()

    def unsafe_prune(*_args, **_kwargs):
        pytest.fail("Operational history must not be pruned by the monitoring shipper")

    monkeypatch.setattr(transport, "read_secret", lambda _path: token)
    monkeypatch.setattr(MonitoringStore, "prune", unsafe_prune)
    server = make_server("127.0.0.1", 0, receiver)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        target_url = f"http://127.0.0.1:{server.server_port}"
        args = ["ship", "--db", str(store.monitor.path), "--target", target_url]
        assert main([*args, "--operational-store"]) == 0
        assert store.monitor.queue_status("central")["pending_count"] == 0
        assert central.snapshot(as_of=now[0])["predictions"][0]["label"] is None
        assert client.post("/labels", json=callback).json["history_indexed"] == 1
        now[0] += timedelta(seconds=1)
        target = [flight("2024-01-09", 2)]
        before = build_request_features(target, "live", now[0], store.config, store.timezones, store,
                                        max_history_rows=100)
        assert main([*args, "--operational-store"]) == 0
        assert main(args) == 0
        after = build_request_features(target, "live", now[0], store.config, store.timezones, store,
                                       max_history_rows=100)
        assert after == before
        labels = central.snapshot(as_of=now[0])["predictions"]
        assert len(labels) == 1 and labels[0]["label"] == "severe_delay"
        assert labels[0]["outcome"] == callback["outcomes"][0]
        assert "retention cleanup is disabled" in capsys.readouterr().err
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_monitoring_server_refuses_operational_database(api, capsys):
    from scripts.monitoring.monitoring import main

    _, _, store, _ = api
    assert main(["serve", "--db", str(store.monitor.path)]) == 2
    assert "separate monitoring database" in capsys.readouterr().err


def test_operational_metrics_capture_failures_without_prediction_data(api, monkeypatch, caplog):
    client, predictor, store, _ = api
    token = "synthetic-read-" + "y" * 32
    install_metrics(client.application, store.monitor, token)
    assert client.get("/metrics").status_code == 401
    headers = {"Authorization": "Bearer " + token}
    empty = client.get("/metrics", headers=headers).get_data(as_text=True)
    assert 'laia_operational_http_server_errors_total{endpoint="classify"} 0' in empty
    assert 'laia_operational_http_request_duration_seconds_count{endpoint="classify"} 0' in empty
    assert client.post("/classify", json={"request_id": "ok", "mode": "live",
                                          "instances": [flight()]}).status_code == 200
    assert client.post("/classify", json={"request_id": "invalid", "mode": "live",
                                          "instances": []}).status_code == 400

    def broken_predictor(_rows):
        raise RuntimeError("private model error")

    monkeypatch.setattr(predictor, "predict", broken_predictor)
    assert client.post("/classify", json={"request_id": "failed", "mode": "live",
                                          "instances": [flight(number=2)]}).status_code == 500
    with monkeypatch.context() as patch:
        def broken_history(*_args, **_kwargs):
            raise ValueError("history unavailable")

        patch.setattr("laia_operational.api.build_request_features", broken_history)
        assert client.post("/classify", json={"request_id": "unavailable", "mode": "live",
                                              "instances": [flight(number=3)]}).status_code == 503
    assert client.post("/labels", json={"mode": "invalid"}).status_code == 400
    response = client.get("/metrics", headers=headers)
    body = response.get_data(as_text=True)
    assert response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    for status in ("200", "400", "500", "503"):
        assert f'laia_operational_http_requests_total{{endpoint="classify",status="{status}"}} 1' in body
    assert 'laia_operational_http_server_errors_total{endpoint="classify"} 2' in body
    assert 'laia_operational_http_requests_total{endpoint="labels",status="400"} 1' in body
    assert 'laia_operational_http_request_duration_seconds_count{endpoint="classify"} 4' in body
    assert 'le="+Inf"} 4' in body and "laia_operational_queue_available 1" in body
    assert "private model error" not in body and "JFK" not in body

    def unavailable(*_args, **_kwargs):
        raise OSError("private database path")

    monkeypatch.setattr(store.monitor, "queue_status", unavailable)
    response = client.get("/metrics", headers=headers)
    assert response.status_code == 200
    assert "laia_operational_queue_available 0" in response.get_data(as_text=True)
    assert 'status="500"} 1' in response.get_data(as_text=True)
    assert "Operational monitoring queue metrics are unavailable" in caplog.text


def test_operational_metrics_require_explicit_token_file(api, tmp_path, monkeypatch):
    from scripts.deployment import operational_wsgi

    _, predictor, store, now = api
    expected, _ = build_request_features([flight()], "live", now[0], store.config, store.timezones, store,
                                         max_history_rows=100)
    report = {"model_sha256": "synthetic", "logical_features": list(expected[0]),
              "airport_timezone_sha256": store.timezones.sha256}
    monkeypatch.setattr(operational_wsgi, "load_candidate", lambda *_a, **_kw: (predictor, store.config, report))
    monkeypatch.setattr(operational_wsgi, "load_airport_timezones", lambda *_a, **_kw: store.timezones)
    for key, value in {
        "LAIA_CANDIDATE_DIR": str(tmp_path), "LAIA_TRUSTED_REPORT_SHA256": "synthetic",
        "LAIA_AIRPORT_TIMEZONES": str(tmp_path / "airports.csv"),
        "LAIA_MONITOR_DB": str(store.monitor.path), "LAIA_MAX_HISTORY_ROWS": "100",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("LAIA_MONITOR_READ_TOKEN_FILE", raising=False)
    assert operational_wsgi.create_application().test_client().get("/metrics").status_code == 404
    token_file = tmp_path / "metrics-token"
    token_file.write_text("synthetic-read-" + "y" * 32)
    monkeypatch.setenv("LAIA_MONITOR_READ_TOKEN_FILE", str(token_file))
    configured = operational_wsgi.create_application().test_client()
    assert configured.get("/metrics").status_code == 401
    assert configured.get("/metrics", headers={"Authorization": "Bearer " + token_file.read_text()}).status_code == 200
    token_file.unlink()
    with pytest.raises(TransportError, match="Unable to read monitoring token file"):
        operational_wsgi.create_application()
    monkeypatch.setenv("LAIA_MONITOR_READ_TOKEN_FILE", "")
    with pytest.raises(TransportError, match="Unable to read monitoring token file"):
        operational_wsgi.create_application()


def test_operational_shipper_rejects_uninitialized_feature_store(tmp_path, capsys):
    from scripts.monitoring.monitoring import main

    plain = MonitoringStore(tmp_path / "plain.sqlite")
    assert main(["ship", "--db", str(plain.path), "--operational-store"]) == 2
    assert "initialized operational database" in capsys.readouterr().err
    with plain._connection() as db:
        db.execute("CREATE TABLE operational_requests (request_id TEXT PRIMARY KEY)")
    assert main(["ship", "--db", str(plain.path), "--operational-store"]) == 2
    missing = tmp_path / "missing.sqlite"
    assert main(["ship", "--db", str(missing), "--operational-store"]) == 2
    assert not missing.exists()


def test_nulls_unseen_and_partial_callbacks_do_not_discard_valid_positions(api):
    client, predictor, _, now = api
    rows = [flight(DISTANCE=None, TAIL_NUM=None), flight(number=2, ORIGIN="ZZZ", extra="ignored")]
    assert client.post("/classify", json={"request_id": "partial", "mode": "live",
                                          "instances": rows}).status_code == 200
    assert predictor.calls[0][0]["distance"] is None
    assert predictor.calls[0][1]["origin_scheduled_departures"] is None
    now[0] += timedelta(seconds=1)
    response = client.post("/labels", json={
        "request_id": "partial", "mode": "live",
        "labels": ["on_time", "severe_delay"], "outcomes": [{"ARR_DELAY": -1}, {"ARR_DELAY": 0}],
    })
    assert response.status_code == 200
    assert response.json["inserted"] == 1 and response.json["invalid"] == 1


def test_invalid_input_fails_without_recording_prediction(api):
    client, _, store, _ = api
    with store.monitor._connection() as db:
        assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0
    response = client.post("/classify", json={"request_id": "a", "mode": "live",
                                              "instances": [flight(CRS_DEP_TIME="bad")]})
    assert response.status_code == 400
    with store.monitor._connection() as db:
        assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0


def test_callbacks_do_not_label_unrelated_monitoring_requests(api):
    client, _, store, now = api
    store.monitor.record_request(
        request_id="other-system", occurred_at=now[0], model_version="legacy",
        config_sha256="hash", status_code=200, latency_ms=1,
        records=[flight()], classifications=["on_time"], mode="live", source_request_id="same",
    )
    assert client.post("/classify", json={"request_id": "same", "mode": "live",
                                          "instances": [flight()]}).status_code == 200
    now[0] += timedelta(seconds=1)
    result = client.post("/labels", json={
        "request_id": "same", "mode": "live", "labels": ["on_time"], "outcomes": [{"ARR_DELAY": 0}],
    })
    assert result.json["inserted"] == 1
    with store.monitor._connection() as db:
        rows = db.execute(
            "SELECT p.request_id FROM labels l JOIN predictions p USING(prediction_id)"
        ).fetchall()
    assert len(rows) == 1 and rows[0]["request_id"] != "other-system"


def test_thousand_row_request_with_empty_history_finishes_within_budget(api):
    client, _, _, _ = api
    instances = [flight("2024-01-09", number=i) for i in range(1, 1001)]
    start = perf_counter()
    response = client.post("/classify", json={"request_id": "large", "mode": "live", "instances": instances})
    elapsed = perf_counter() - start
    assert response.status_code == 200 and len(response.json["classifications"]) == 1000
    assert elapsed < 30


def test_history_window_uses_actual_arrival_not_flight_date(api):
    client, _, store, now = api
    for request_id, day, delay in (("old", "2023-10-01", 0), ("late", "2024-01-01", 31 * 1440)):
        assert client.post("/classify", json={
            "request_id": request_id, "mode": "live", "instances": [flight(day)],
        }).status_code == 200
        now[0] += timedelta(seconds=1)
        result = client.post("/labels", json={
            "request_id": request_id, "mode": "live",
            "labels": ["on_time" if not delay else "severe_delay"],
            "outcomes": [{"DEP_DELAY": delay, "ACTUAL_ELAPSED_TIME": 120,
                          "ARR_TIME": 700, "ARR_DELAY": delay}],
        })
        assert result.json["history_indexed"] == 1
        now[0] += timedelta(seconds=1)
    rows, counts = build_request_features(
        [flight("2024-02-02", 2)], "live", now[0], store.config, store.timezones, store,
        max_history_rows=1,
    )
    assert counts["history_usable"] == 1
    assert rows[0]["prior_route_severe_delay"] == 1


def test_missing_history_index_fails_closed(api):
    client, _, store, _ = api
    assert client.post("/classify", json={"request_id": "first", "mode": "live",
                                          "instances": [flight()]}).status_code == 200
    with store.monitor._connection() as db:
        db.execute("DROP TABLE operational_events")
    with pytest.raises(ValueError, match="migration"):
        OperationalMonitoringStore(store.monitor, config=store.config, timezones=store.timezones)


def test_history_prototype_preserves_order_filters_limits_and_features(api, monkeypatch):
    client, _, store, now = api
    for request_id, mode, day, number in (
        ("first", "live", "2024-01-07", 1),
        ("second", "live", "2024-01-08", 2),
        ("sandbox", "sandbox", "2024-01-07", 3),
        ("same-day", "live", "2024-01-09", 4),
    ):
        assert client.post("/classify", json={
            "request_id": request_id, "mode": mode, "instances": [flight(day, number)],
        }).status_code == 200
    for request_id, mode, delay in (
        ("second", "live", 70), ("sandbox", "sandbox", 0),
        ("first", "live", 20), ("same-day", "live", 0),
    ):
        now[0] += timedelta(seconds=1)
        label = "severe_delay" if delay >= 60 else "moderate_delay" if delay >= 15 else "on_time"
        assert client.post("/labels", json={
            "request_id": request_id, "mode": mode, "labels": [label],
            "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                          "ARR_TIME": 700, "ARR_DELAY": delay}],
        }).json["history_indexed"] == 1
    prototype = UnsortedHistoryStore(store.monitor, config=store.config, timezones=store.timezones)
    target_day = datetime(2024, 1, 9, tzinfo=UTC).date()
    now[0] += timedelta(seconds=1)
    kwargs = {"max_rows": 10, "earliest_event_at": datetime(2024, 1, 1, tzinfo=UTC),
              "latest_event_at": datetime(2024, 1, 9, tzinfo=UTC)}
    original = store.received_history("live", target_day, now[0], **kwargs)
    assert [row["request_id"] for row in original] == ["second", "first"]
    assert prototype.received_history("live", target_day, now[0], **kwargs) == original
    raw = prototype.read_history_rows("live", target_day, now[0], **kwargs)
    raw_cache = EventDecoderCache(config=store.config, timezones=store.timezones, max_entries=10)
    for _ in range(2):
        assert raw_cache.decode_raw(raw, "live") == received_events(original, "live", store.config, store.timezones)
    before_first = datetime.fromisoformat(original[1]["received_at"].replace("Z", "+00:00"))
    assert prototype.received_history("live", target_day, before_first, **kwargs) == original[:1]
    for lower, upper in (
        (datetime(2024, 1, 8, 15, tzinfo=UTC), datetime(2024, 1, 9, tzinfo=UTC)),
        (datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 1, 8, 15, tzinfo=UTC)),
    ):
        bounds = {"max_rows": 10, "earliest_event_at": lower, "latest_event_at": upper}
        assert prototype.received_history("live", target_day, now[0], **bounds) == (
            store.received_history("live", target_day, now[0], **bounds)
        )
    for mode in ("live", "sandbox"):
        expected = build_request_features([flight("2024-01-09", 8)], mode, now[0],
                                          store.config, store.timezones, store, max_history_rows=10)
        actual = build_request_features([flight("2024-01-09", 8)], mode, now[0],
                                        store.config, store.timezones, prototype, max_history_rows=10)
        assert actual == expected
    with pytest.raises(ValueError, match="exceeds"):
        prototype.received_history("live", target_day, now[0], max_rows=1)
    expected = build_request_features([flight("2024-01-09", 8)], "live", now[0],
                                      store.config, store.timezones, store, max_history_rows=10)
    cache = EventDecoderCache(config=store.config, timezones=store.timezones, max_entries=10)
    monkeypatch.setattr("laia_operational.serving.received_events",
                        lambda rows, mode, config, zones: cache.decode(rows, mode))
    for _ in range(2):
        assert build_request_features([flight("2024-01-09", 8)], "live", now[0],
                                      store.config, store.timezones, prototype, max_history_rows=10) == expected


def test_materialized_event_prototype_preserves_events_and_features(api, monkeypatch, tmp_path):
    client, _, store, now = api
    for request_id, day, number, delay in (
        ("one", "2024-01-07", 1, 0), ("two", "2024-01-08", 2, 70),
    ):
        assert client.post("/classify", json={
            "request_id": request_id, "mode": "live", "instances": [flight(day, number)],
        }).status_code == 200
        now[0] += timedelta(seconds=1)
        assert client.post("/labels", json={
            "request_id": request_id, "mode": "live",
            "labels": ["severe_delay" if delay else "on_time"],
            "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                          "ARR_TIME": 700, "ARR_DELAY": delay}],
        }).json["history_indexed"] == 1
        now[0] += timedelta(seconds=1)
    target = [flight("2024-01-09", 3)]
    rows = store.received_history("live", datetime(2024, 1, 9, tzinfo=UTC).date(), now[0], max_rows=10)
    codec = MaterializedEventCodec(config=store.config, timezones=store.timezones)
    encoded = [codec.encode(row, "live") for row in rows]
    database = tmp_path / "materialized.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE events (position INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        db.executemany("INSERT INTO events VALUES (?, ?)", enumerate(encoded))
    with sqlite3.connect(database) as db:
        persisted = [row[0] for row in db.execute("SELECT payload FROM events ORDER BY position")]
    restarted = MaterializedEventCodec(config=store.config, timezones=store.timezones)
    assert restarted.decode(persisted, "live") == received_events(rows, "live", store.config, store.timezones)
    assert codec.decode(encoded + encoded[:1], "live") == received_events(
        rows + rows[:1], "live", store.config, store.timezones,
    )
    expected = build_request_features(target, "live", now[0], store.config, store.timezones, store,
                                      max_history_rows=10)
    monkeypatch.setattr("laia_operational.serving.received_events",
                        lambda _rows, mode, _config, _zones: codec.decode(encoded, mode))
    assert build_request_features(target, "live", now[0], store.config, store.timezones, store,
                                  max_history_rows=10) == expected

    conflict = {**rows[0], "label": "severe_delay", "outcome": {**rows[0]["outcome"], "ARR_DELAY": 80}}
    with pytest.raises(ValueError, match="Conflicting outcomes"):
        codec.decode([encoded[0], codec.encode(conflict, "live")], "live")
    with pytest.raises(ValueError, match="provenance"):
        codec.decode(encoded, "sandbox")
    altered = json.loads(encoded[0])
    altered["label"] = "severe_delay"
    with pytest.raises(ValueError, match="label conflicts"):
        codec.decode([json.dumps(altered)], "live")
    altered["timezone_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="provenance"):
        codec.decode([json.dumps(altered)], "live")


def test_materialized_event_prototype_preserves_dst_fold_and_rejects_bad_inputs(api):
    _, _, store, _ = api
    row = {
        "instance": flight("2024-11-03", 9, DEST="JFK", CRS_DEP_TIME=130,
                           CRS_ARR_TIME=430, CRS_ELAPSED_TIME=180),
        "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 180, "ARR_TIME": 430, "ARR_DELAY": 0},
        "label": "on_time", "received_at": "2026-12-10T00:00:00+00:00",
    }
    codec = MaterializedEventCodec(config=store.config, timezones=store.timezones)
    encoded = codec.encode(row, "live")
    expected = received_events([row], "live", store.config, store.timezones)
    actual = codec.decode([encoded], "live")
    assert actual == expected
    assert actual[0][0].arrival.flight.scheduled_at.fold == 1
    altered = json.loads(encoded)
    altered["scheduled_at"] = "2024-11-03T01:30:00-03:00"
    with pytest.raises(ValueError, match="conflicts with its timezone"):
        codec.decode([json.dumps(altered)], "live")
    with pytest.raises(ValueError, match="unusable event"):
        codec.encode({**row, "outcome": {}}, "live")


def test_materialized_store_boundaries_retries_and_backup(api, tmp_path):
    _, _, operational, _ = api
    config, zones = operational.config, operational.timezones
    path = tmp_path / "prototype.sqlite"
    store = MaterializedEventStore(path, config=config, timezones=zones, max_events=3)

    def event(request_id, day, number, receipt, delay):
        return {
            "request_id": request_id, "position": 0, "instance": flight(day, number),
            "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": delay},
            "label": "severe_delay" if delay >= 60 else "on_time", "received_at": receipt,
        }

    first = event("first", "2024-01-07", 1, "2026-10-01T00:00:02Z", 70)
    second = event("second", "2024-01-08", 2, "2026-10-01T00:00:01Z", 0)
    entries = [(1, first), (2, second)]
    assert store.put_many("live", entries) == {"inserted": 2, "duplicates": 0}
    assert store.put_many("live", entries) == {"inserted": 0, "duplicates": 2}
    when = datetime(2026, 12, 10, tzinfo=UTC)
    day = datetime(2024, 1, 9, tzinfo=UTC).date()
    expected = received_events([second, first], "live", config, zones)
    assert store.read("live", day, when, max_rows=10) == expected
    assert store.read("sandbox", day, when, max_rows=10) == ([], [], {})
    assert store.read("live", day, first["received_at"], max_rows=10) == received_events(
        [second], "live", config, zones,
    )
    assert store.read("live", day, when, max_rows=10, earliest_event_at="2024-01-08T15:00:00Z") == (
        received_events([second], "live", config, zones)
    )
    assert store.read("live", day, when, max_rows=10, latest_event_at="2024-01-08T15:00:00Z") == (
        received_events([first], "live", config, zones)
    )
    assert store.read("live", datetime(2024, 1, 8, tzinfo=UTC).date(), when, max_rows=10) == (
        received_events([first], "live", config, zones)
    )
    with pytest.raises(ValueError, match="exceeds"):
        store.read("live", day, when, max_rows=1)

    third = event("third", "2024-01-07", 3, "2026-10-01T00:00:03Z", 0)
    fourth = event("fourth", "2024-01-07", 4, "2026-10-01T00:00:04Z", 0)
    with pytest.raises(ValueError, match="capacity"):
        store.put_many("live", [(3, third), (4, fourth)])
    assert store.read("live", day, when, max_rows=10) == expected
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM prototype_requests").fetchone()[0] == 2
    conflict = {**first, "outcome": {**first["outcome"], "ARR_DELAY": 80}}
    with pytest.raises(ValueError, match="conflicts"):
        store.put_many("live", [(3, third), (1, conflict)])
    assert store.read("live", day, when, max_rows=10) == expected

    assert store.put_many("sandbox", [(3, third)]) == {"inserted": 1, "duplicates": 0}
    sandbox_expected = received_events([third], "sandbox", config, zones)
    assert store.read("sandbox", day, when, max_rows=10) == sandbox_expected

    backup = tmp_path / "backup.sqlite"
    with closing(sqlite3.connect(path)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE prototype_events SET payload = payload || ' ' WHERE source_request_id='first'")
        backup_database(path, backup)
        writer.rollback()
    restored = MaterializedEventStore(backup, config=config, timezones=zones, max_events=3)
    assert restored.read("live", day, when, max_rows=10) == expected
    assert restored.read("sandbox", day, when, max_rows=10) == sandbox_expected
    assert restored.put_many("live", entries) == {"inserted": 0, "duplicates": 2}
    with sqlite3.connect(backup) as db:
        db.execute("UPDATE prototype_events SET payload = payload || ' ' WHERE source_request_id='first'")
    with pytest.raises(ValueError, match="integrity"):
        restored.read("live", day, when, max_rows=10)


def test_materialized_store_serializes_concurrent_retries(api, tmp_path):
    _, _, operational, _ = api
    store = MaterializedEventStore(tmp_path / "prototype.sqlite", config=operational.config,
                                   timezones=operational.timezones, max_events=10)
    row = {
        "request_id": "concurrent", "position": 0, "instance": flight(),
        "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": 0},
        "label": "on_time", "received_at": "2026-12-10T00:00:00Z",
    }
    barrier = Barrier(2)

    def insert():
        barrier.wait(timeout=5)
        return store.put_many("live", [(1, row)])

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(insert) for _ in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert sorted(result["inserted"] for result in results) == [0, 1]
    assert sum(result["duplicates"] for result in results) == 1
    assert store.read("live", datetime(2024, 1, 9, tzinfo=UTC).date(),
                      datetime(2026, 12, 11, tzinfo=UTC), max_rows=10) == received_events(
        [row], "live", operational.config, operational.timezones,
    )


def test_materialized_store_receipt_order_with_ties_and_reopen(api, tmp_path):
    _, _, operational, _ = api
    path = tmp_path / "prototype.sqlite"
    store = MaterializedEventStore(path, config=operational.config, timezones=operational.timezones, max_events=10)

    def event(request_id, position, number, receipt):
        return {
            "request_id": request_id, "position": position, "instance": flight(number=number),
            "outcome": {"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": 0},
            "label": "on_time", "received_at": receipt,
        }

    tied = "2026-10-01T00:00:02Z"
    earliest = event("last-sequence", 0, 4, "2026-10-01T00:00:01Z")
    first = event("first-sequence", 0, 1, tied)
    second = event("first-sequence", 1, 2, tied)
    third = event("second-sequence", 0, 3, tied)
    store.put_many("live", [(3, earliest), (2, third), (1, second), (1, first)])
    reopened = MaterializedEventStore(path, config=operational.config, timezones=operational.timezones, max_events=10)
    actual = reopened.read("live", datetime(2024, 1, 9, tzinfo=UTC).date(),
                           datetime(2026, 12, 11, tzinfo=UTC), max_rows=10)
    assert actual == received_events([earliest, first, second, third], "live",
                                     operational.config, operational.timezones)


def test_synthetic_benchmark_compares_original_and_materialized_features(api, tmp_path):
    client, _, operational, now = api
    assert client.post("/classify", json={
        "request_id": "seed", "mode": "live", "instances": [flight()],
    }).status_code == 200
    now[0] += timedelta(seconds=1)
    assert client.post("/labels", json={
        "request_id": "seed", "mode": "live", "labels": ["severe_delay"],
        "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120, "ARR_TIME": 700, "ARR_DELAY": 70}],
    }).json["history_indexed"] == 1
    now[0] += timedelta(seconds=1)
    with operational.monitor._connection() as db:
        request_id, sequence = db.execute(
            "SELECT request_id, sequence FROM requests WHERE source_request_id='seed'"
        ).fetchone()
    source = SyntheticSource(operational.monitor.path, request_id)
    source.last_position = 0
    rows = source.received_history("live", datetime(2024, 1, 9, tzinfo=UTC).date(), now[0], max_rows=10)
    materialized = MaterializedEventStore(tmp_path / "synthetic.sqlite", config=operational.config,
                                          timezones=operational.timezones, max_events=10)
    materialized.put_many("live", [(sequence, rows[0])])
    target = [flight("2024-01-09", 2)]
    expected, _ = _measure(target, operational.config, operational.timezones, source, now[0], max_rows=10)
    adapter = MaterializedAdapter(materialized)
    actual, _ = _measure(target, operational.config, operational.timezones, adapter, now[0],
                         max_rows=10, decoder=adapter.decode)
    assert actual == expected


def test_materialized_features_match_varied_history_for_a_full_batch(api, tmp_path):
    client, _, operational, now = api
    for number in range(1, 13):
        reverse = number % 2 == 0
        route = {"ORIGIN": "LAX", "DEST": "JFK"} if reverse else {}
        delay = (0, 30, 70)[number % 3]
        label = "severe_delay" if delay >= 60 else "moderate_delay" if delay >= 15 else "on_time"
        request_id = f"varied-{number}"
        assert client.post("/classify", json={
            "request_id": request_id, "mode": "live",
            "instances": [flight(f"2024-01-{number:02d}", number, **route)],
        }).status_code == 200
        now[0] += timedelta(seconds=1)
        assert client.post("/labels", json={
            "request_id": request_id, "mode": "live", "labels": [label],
            "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                          "ARR_TIME": 1300 if reverse else 700, "ARR_DELAY": delay}],
        }).json["history_indexed"] == 1
        now[0] += timedelta(seconds=1)
    day = datetime(2024, 1, 15, tzinfo=UTC).date()
    original_rows = operational.received_history("live", day, now[0], max_rows=20)
    raw = UnsortedHistoryStore(operational.monitor, config=operational.config,
                               timezones=operational.timezones).read_history_rows("live", day, now[0], max_rows=20)
    sequences = {(row["source_request_id"], row["row_index"]): row["sequence"] for row in raw}
    materialized = MaterializedEventStore(tmp_path / "varied.sqlite", config=operational.config,
                                          timezones=operational.timezones, max_events=20)
    materialized.put_many("live", [(sequences[row["request_id"], row["position"]], row)
                                   for row in original_rows])
    targets = [
        flight("2024-01-15", 1000 + number,
               **({"ORIGIN": "LAX", "DEST": "JFK"} if number % 2 else {}))
        for number in range(1000)
    ]
    expected, _ = _measure(targets, operational.config, operational.timezones, operational, now[0], max_rows=20)
    adapter = MaterializedAdapter(materialized)
    actual, _ = _measure(targets, operational.config, operational.timezones, adapter, now[0],
                         max_rows=20, decoder=adapter.decode)
    assert actual == expected


def test_materialized_store_matches_operational_history_selection(api, tmp_path):
    client, _, operational, now = api
    for request_id, mode, day, number, delay in (
        ("one", "live", "2024-01-07", 1, 0),
        ("two", "live", "2024-01-08", 2, 70),
        ("sandbox", "sandbox", "2024-01-07", 3, 0),
    ):
        assert client.post("/classify", json={
            "request_id": request_id, "mode": mode, "instances": [flight(day, number)],
        }).status_code == 200
        now[0] += timedelta(seconds=1)
        assert client.post("/labels", json={
            "request_id": request_id, "mode": mode,
            "labels": ["severe_delay" if delay else "on_time"],
            "outcomes": [{"DEP_DELAY": 0, "ACTUAL_ELAPSED_TIME": 120,
                          "ARR_TIME": 700, "ARR_DELAY": delay}],
        }).json["history_indexed"] == 1
        now[0] += timedelta(seconds=1)
    materialized = MaterializedEventStore(tmp_path / "prototype.sqlite", config=operational.config,
                                          timezones=operational.timezones, max_events=10)
    source = UnsortedHistoryStore(operational.monitor, config=operational.config, timezones=operational.timezones)
    last_day = datetime(2024, 1, 10, tzinfo=UTC).date()
    for mode in ("live", "sandbox"):
        raw = source.read_history_rows(mode, last_day, now[0], max_rows=10)
        rows = operational.received_history(mode, last_day, now[0], max_rows=10)
        sequences = {(row["source_request_id"], row["row_index"]): row["sequence"] for row in raw}
        materialized.put_many(mode, [
            (sequences[row["request_id"], row["position"]], row) for row in rows
        ])
        for day in (datetime(2024, 1, 8, tzinfo=UTC).date(), last_day):
            for cutoff in (now[0] - timedelta(seconds=2), now[0]):
                for bounds in ({}, {"earliest_event_at": "2024-01-08T15:00:00Z"}):
                    actual = materialized.read(mode, day, cutoff, max_rows=10, **bounds)
                    original = operational.received_history(mode, day, cutoff, max_rows=10, **bounds)
                    assert actual == received_events(original, mode, operational.config, operational.timezones)


def test_materialized_store_refuses_operational_database(api):
    _, _, operational, _ = api
    with pytest.raises(ValueError, match="isolated"):
        MaterializedEventStore(operational.monitor.path, config=operational.config,
                               timezones=operational.timezones, max_events=10)
    with operational.monitor._connection() as db:
        assert db.execute(
            "SELECT name FROM sqlite_master WHERE name='prototype_metadata'",
        ).fetchone() is None
