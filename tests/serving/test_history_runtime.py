"""Research-only startup, pinned-byte deserialization and callback wiring."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import sqlite3
from types import SimpleNamespace

import joblib
import pytest

from laia_flights.checkpoint import canonical, digest, file_digest
from scripts.monitoring import history_serve
from tests.serving.test_history_api import row, serving as serving


@pytest.fixture
def runtime(serving, tmp_path, monkeypatch, request):
    predictor, history, _, monitor, _ = serving
    if getattr(request, "param", False):
        predictor.padding = b"x" * (9 * 1024 * 1024)
    bundle = tmp_path / "bundle"
    (bundle / "blobs").mkdir(parents=True)
    blob = bundle / "predictor.joblib"
    joblib.dump(predictor, blob)
    if getattr(request, "param", False):
        assert blob.stat().st_size > 8 * 1024 * 1024
    model_sha = file_digest(blob)
    blob.rename(bundle / "blobs" / model_sha)
    manifest = bundle / "manifest.json"
    manifest.write_text('{"synthetic_unit_fixture":true}')
    pin = file_digest(manifest)
    history.model_binding.update(model_sha256=model_sha, manifest_sha256=pin)
    for store in history.stores.values():
        db = sqlite3.connect(store.path)
        with db:
            metadata = json.loads(db.execute("SELECT metadata FROM history_seed_metadata").fetchone()[0])
            metadata["model"] = history.model_binding
            db.execute("UPDATE history_seed_metadata SET metadata=?, sha256=?", (canonical(metadata), digest(metadata)))
        db.close()
    monkeypatch.setattr(history_serve, "_open_release", lambda _: (monitor, history, predictor.config))
    args = SimpleNamespace(
        acknowledge_research_only=True, bundle=bundle, manifest_sha256=pin, model="synthetic",
        features=tmp_path / "not-read-by-unit-stub.json", monitor_db=monitor.path,
        live_history=history.stores["live"].path, sandbox_history=history.stores["sandbox"].path,
        live_seed_sha256="c" * 64, sandbox_seed_sha256="c" * 64,
        airport_timezones=tmp_path / "not-read-by-unit-stub.csv", airport_source_sha256="a" * 64,
        monitor_read_token_file=None, host="127.0.0.1", port=8002)
    return args, predictor, history, monitor


def future(number):
    day = datetime.now(timezone.utc).date() + timedelta(days=2)
    return dict(row(number), FL_DATE=day.isoformat())


def test_runtime_startup_is_non_initializing_and_wires_live_callbacks_and_metrics(runtime, tmp_path):
    args, _, history, monitor = runtime
    token = "test-history-read-token-" + "r" * 32
    args.monitor_read_token_file = tmp_path / "token"
    args.monitor_read_token_file.write_text(token + "\n")
    paths = [monitor.path, *(store.path for store in history.stores.values())]
    before = {path: file_digest(path) for path in paths}
    client = history_serve.create_history_app(args).test_client()
    assert {path: file_digest(path) for path in paths} == before
    assert client.get("/health").status_code == 200
    first = client.post("/classify", json=dict(mode="live", request_id="future", instances=[future(2)]))
    assert first.status_code == 200 and first.json == {"classifications": ["on_time"]}
    assert client.post("/labels", json=dict(mode="live", request_id="future",
                                           labels=["severe_delay"], outcomes=[{}])).status_code == 200
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 0, "applied": 1}
    assert len(history.stores["live"].replay()) == 1
    assert history.stores["sandbox"].replay() == []
    assert client.post("/classify", json=dict(mode="live", instances=[future(3)])).json == {
        "classifications": ["severe_delay"]}
    assert client.post("/classify", json=dict(mode="sandbox", instances=[future(3)])).json == {
        "classifications": ["on_time"]}
    assert client.post("/classify", json=dict(mode="live", instances=[row()])).status_code == 400
    assert client.post("/classify", json=dict(instances=[future(4)])).status_code == 400
    assert client.get("/metrics").status_code == 401
    assert b"laia_history_outbox_events" in client.get(
        "/metrics", headers={"Authorization": "Bearer " + token}).data


@pytest.mark.parametrize("damage", ["ack", "host", "hostname", "manifest", "binding", "blob", "outbox", "symlink"])
def test_invalid_runtime_context_fails_before_deserialization_or_initialization(runtime, monkeypatch, damage):
    args, _, history, monitor = runtime
    blob = args.bundle / "blobs" / history.model_binding["model_sha256"]
    if damage == "ack":
        args.acknowledge_research_only = False
    elif damage == "host":
        args.host = "0.0.0.0"
    elif damage == "hostname":
        args.host = "localhost"
    elif damage == "manifest":
        (args.bundle / "manifest.json").write_text("changed")
    elif damage == "binding":
        history.model_binding["manifest_sha256"] = "0" * 64
    elif damage == "blob":
        blob.write_bytes(b"changed")
    elif damage == "outbox":
        db = sqlite3.connect(monitor.path)
        with db:
            for name in ("history_outbox", "history_outbox_metadata", "history_remediations"):
                db.execute(f"DROP TABLE {name}")
        db.close()
    else:
        target = blob.with_suffix(".original")
        blob.rename(target)
        blob.symlink_to(target)
    paths = [monitor.path, *(store.path for store in history.stores.values())]
    before = {path: file_digest(path) for path in paths}

    def forbidden(*_args, **_kwargs):
        pytest.fail("Invalid runtime context reached model deserialization")

    monkeypatch.setattr(joblib, "load", forbidden)
    with pytest.raises(ValueError):
        history_serve.create_history_app(args)
    assert {path: file_digest(path) for path in paths} == before
    if damage == "outbox":
        assert not monitor.history_outbox_enabled()


@pytest.mark.parametrize("runtime", [False, True], indirect=True, ids=["memory-copy", "spooled-copy"])
def test_model_loading_uses_the_verified_private_copy_not_a_changed_source(runtime, monkeypatch):
    args, _, history, _ = runtime
    blob = args.bundle / "blobs" / history.model_binding["model_sha256"]
    original = joblib.load
    calls = []

    def replace_source(snapshot):
        assert hasattr(snapshot, "read")
        calls.append(True)
        blob.write_bytes(b"changed after verified copy")
        return original(snapshot)

    monkeypatch.setattr(joblib, "load", replace_source)
    client = history_serve.create_history_app(args).test_client()
    assert calls == [True]
    assert client.post("/classify", json=dict(mode="live", instances=[future(2)])).json == {
        "classifications": ["on_time"]}


def test_loaded_configuration_mismatch_is_not_served(runtime, monkeypatch):
    args, predictor, _, _ = runtime
    wrong = deepcopy(predictor)
    wrong.config["max_batch_size"] += 1
    monkeypatch.setattr(joblib, "load", lambda _: wrong)
    with pytest.raises(ValueError, match="configuration"):
        history_serve.create_history_app(args)


def test_cli_runs_only_the_explicit_loopback_app_without_reloader(runtime, monkeypatch):
    args, _, _, _ = runtime
    calls = []

    class Application:
        def run(self, **options):
            calls.append(options)

    def build(parsed):
        assert parsed.acknowledge_research_only is True
        assert parsed.manifest_sha256 == args.manifest_sha256
        return Application()

    monkeypatch.setattr(history_serve, "create_history_app", build)
    argv = ["--acknowledge-research-only", "--bundle", str(args.bundle),
            "--manifest-sha256", args.manifest_sha256, "--model", "synthetic",
            "--monitor-db", str(args.monitor_db), "--live-history", str(args.live_history),
            "--sandbox-history", str(args.sandbox_history), "--live-seed-sha256", args.live_seed_sha256,
            "--sandbox-seed-sha256", args.sandbox_seed_sha256,
            "--airport-timezones", str(args.airport_timezones),
            "--airport-source-sha256", args.airport_source_sha256]
    assert history_serve.main(argv) == 0
    assert calls == [dict(host="127.0.0.1", port=8002, debug=False, use_reloader=False)]
    with pytest.raises(SystemExit) as failure:
        history_serve.main(argv[1:])
    assert failure.value.code == 2
    assert len(calls) == 1


@pytest.fixture
def service(runtime, tmp_path):
    args, predictor, history, monitor = runtime
    values = []
    for name, value in vars(args).items():
        if value is not None:
            values.append("--" + name.replace("_", "-"))
            if value is not True:
                values.append(str(value))
    path = tmp_path / "runtime.args.json"
    path.write_text(json.dumps(values))
    path.chmod(0o640)
    return path, predictor, history, monitor


def test_service_check_never_loads_serves_replays_or_initializes(service, monkeypatch, capsys):
    from flask import Flask
    from laia_flights.monitoring.history_replay import HistoryReplayWorker
    from scripts.monitoring import history_service

    path, _, history, monitor = service
    paths = [monitor.path, *(store.path for store in history.stores.values())]
    before = {item: file_digest(item) for item in paths}

    def forbidden(*_args, **_kwargs):
        pytest.fail("Read-only service check performed a runtime/write action")

    monkeypatch.setattr(joblib, "load", forbidden)
    monkeypatch.setattr(Flask, "run", forbidden)
    monkeypatch.setattr(HistoryReplayWorker, "run", forbidden)
    monkeypatch.setattr(monitor, "enable_history_outbox", forbidden)
    assert history_service.main(["check", "--config", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == dict(
        status="compatible_research_state", production_admitted=False,
        stores_initialized=False, model_deserialized=False,
        listener_started=False, worker_started=False)
    assert {item: file_digest(item) for item in paths} == before


@pytest.mark.parametrize("stop_signal", ["SIGTERM", "SIGINT"])
def test_service_worker_recovers_without_bootstrap_or_model_load_and_restores_signals(
        service, monkeypatch, stop_signal):
    import signal
    from laia_flights.monitoring.history_replay import HistoryReplayWorker
    from scripts.monitoring import history_service

    path, _, history, monitor = service
    args = history_service._arguments(path)
    client = history_serve.create_history_app(args).test_client()
    assert client.post("/classify", json=dict(
        mode="live", request_id="restart", instances=[future(2)])).status_code == 200
    with monkeypatch.context() as failed:
        def offline(*_args, **_kwargs):
            raise OSError("test history write outage")
        failed.setattr(history.stores["live"], "record", offline)
        assert client.post("/labels", json=dict(
            mode="live", request_id="restart", labels=["severe_delay"], outcomes=[{}])).status_code == 200
    receipt = monitor.history_outbox_events()[0]["received_at"]
    assert monitor.history_outbox_status()["pending"] == 1

    def forbidden(*_args, **_kwargs):
        pytest.fail("Worker attempted model deserialization or outbox initialization")

    monkeypatch.setattr(joblib, "load", forbidden)
    monkeypatch.setattr(monitor, "enable_history_outbox", forbidden)
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
    tick = HistoryReplayWorker.tick
    calls = []

    def recover_then_stop(worker):
        calls.append(tick(worker))
        sig = getattr(signal, stop_signal)
        signal.getsignal(sig)(sig, None)

    monkeypatch.setattr(HistoryReplayWorker, "tick", recover_then_stop)
    assert history_service.main(["replay", "--config", str(path)]) == 0
    assert len(calls) == 1 and calls[0]["applied"] == 1
    assert monitor.history_outbox_status() == dict(pending=0, blocked=0, applied=1)
    assert history.stores["live"].replay()[0]["available_at"] == receipt
    assert history.stores["sandbox"].replay() == []
    assert {sig: signal.getsignal(sig) for sig in previous} == previous


def test_service_api_uses_shared_configuration_without_starting_worker(service, monkeypatch):
    from flask import Flask
    from laia_flights.monitoring.history_replay import HistoryReplayWorker
    from scripts.monitoring import history_service

    path, _, _, _ = service
    servers = []
    monkeypatch.setattr(Flask, "run", lambda app, **options: servers.append((app, options)))
    monkeypatch.setattr(HistoryReplayWorker, "run", lambda *_: pytest.fail("API started a recovery worker"))
    assert history_service.main(["serve", "--config", str(path)]) == 0
    assert len(servers) == 1
    app, options = servers[0]
    assert options == dict(host="127.0.0.1", port=8002, debug=False, use_reloader=False)
    assert app.test_client().get("/health").status_code == 200


@pytest.mark.parametrize("damage", ["permissions", "shape", "relative-store", "relative-config", "symlink"])
def test_service_rejects_unsafe_shared_configuration_before_admission(service, monkeypatch, damage):
    from scripts.monitoring import history_service

    path, _, _, _ = service
    if damage == "permissions":
        path.chmod(0o666)
    elif damage == "shape":
        path.write_text('{"not":"an argument array"}')
    elif damage == "relative-store":
        values = json.loads(path.read_text())
        values[values.index("--live-history") + 1] = "relative.sqlite3"
        path.write_text(json.dumps(values))
    elif damage == "relative-config":
        path = path.relative_to(path.parent)
    else:
        target = path.with_suffix(".original")
        path.rename(target)
        path.symlink_to(target)
    monkeypatch.setattr(history_service, "_open_runtime", lambda *_: pytest.fail("Unsafe config was admitted"))
    with pytest.raises(ValueError):
        history_service.main(["check", "--config", str(path)])


def test_service_config_cannot_turn_admission_into_successful_help(service):
    from scripts.monitoring import history_service

    path, _, _, _ = service
    path.write_text(json.dumps([*json.loads(path.read_text()), "--help"]))
    with pytest.raises(SystemExit) as failure:
        history_service.main(["check", "--config", str(path)])
    assert failure.value.code == 2
