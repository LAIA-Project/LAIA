"""Exercise real local HTTP delivery, including response loss after commit."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import threading
import time

import pytest

from laia_flights.monitoring.store import MonitoringStore
from laia_flights.monitoring.transport import TransportError, read_secret, ship_once


TOKEN = "local-test-token-with-32-characters"
TIME = "2023-01-01T12:00:00Z"
ROW = dict(FL_DATE="2023-01-01", OP_UNIQUE_CARRIER="AA", ORIGIN="JFK", DEST="LAX",
           CRS_DEP_TIME=800, CRS_ELAPSED_TIME=350, DISTANCE=2475)


def record(store, identity="request", **changes):
    values = dict(request_id=identity, occurred_at=TIME, model_version="model-v1",
                  config_sha256="config-sha", status_code=200, latency_ms=2.5,
                  records=[ROW], classifications=["on_time"])
    values.update(changes)
    return store.record_request(**values)


@contextmanager
def receiver(store, *, mode="normal", tls=None):
    state = {"calls": [], "mode": mode, "drop_pending": True}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            payload = self.rfile.read(int(self.headers["Content-Length"]))
            state["calls"].append({"path": self.path, "authorization": self.headers.get("Authorization"),
                                   "size": len(payload), "events": json.loads(payload)["events"]})
            if self.headers.get("Authorization") != "Bearer " + TOKEN:
                self.send_response(401)
                self.end_headers()
                return
            if state["mode"] == "redirect":
                self.send_response(307)
                self.send_header("Location", "/credential-must-not-reach-here")
                self.end_headers()
                return
            if state["mode"] == "error":
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"private response must not reach transport errors")
                return
            if state["mode"] == "timeout":
                time.sleep(0.2)
                self.close_connection = True
                return
            events = json.loads(payload)["events"]
            acknowledgement = store.import_requests(events)
            if state["mode"] == "drop" and state["drop_pending"]:
                state["drop_pending"] = False
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
                return
            if state["mode"] == "malformed":
                result = b"not-json private response"
            elif state["mode"] == "incomplete":
                result = b'{"inserted":0,"duplicates":0}'
            elif state["mode"] == "boolean":
                result = b'{"inserted":true,"duplicates":0}'
            else:
                result = json.dumps(acknowledgement).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(result)))
            self.end_headers()
            self.wfile.write(result)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    if tls is not None:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(tls["server_cert"], tls["server_key"])
        server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        scheme = "https" if tls is not None else "http"
        yield f"{scheme}://127.0.0.1:{server.server_port}", state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_delivery_preserves_ids_uses_auth_and_persists_checkpoint(tmp_path):
    path = tmp_path / "producer.db"
    producer = MonitoringStore(path)
    central = MonitoringStore(tmp_path / "central.db")
    record(producer, "one")
    record(producer, "failed", status_code=500, records=None, classifications=None)
    with receiver(central) as (target, state):
        result = ship_once(producer, target + "/private", TOKEN, batch_size=1)
        assert result == {"sent": 1, "checkpoint": 1, "pending_count": 1}
        assert state["calls"][0]["path"] == "/private/ingest"
        assert state["calls"][0]["authorization"] == "Bearer " + TOKEN
        restarted = MonitoringStore(path)
        assert ship_once(restarted, target, TOKEN) == {"sent": 1, "checkpoint": 2, "pending_count": 0}
        assert ship_once(restarted, target, TOKEN)["sent"] == 0
        assert len(state["calls"]) == 2
    events = central.export_requests()
    assert [e["request_id"] for e in events] == ["one", "failed"]
    assert events[1]["status_code"] == 500
    assert central.snapshot(as_of="2023-01-02T00:00:00Z")["predictions"][0]["prediction_id"] == "one:0"


def test_retry_after_response_loss_deduplicates_committed_batch(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    with receiver(central, mode="drop") as (target, state):
        with pytest.raises(TransportError):
            ship_once(producer, target, TOKEN)
        assert producer.get_checkpoint("central") == 0
        assert len(central.export_requests()) == 1
        assert ship_once(producer, target, TOKEN) == {"sent": 1, "checkpoint": 1, "pending_count": 0}
        assert len(state["calls"]) == 2
    assert len(central.export_requests()) == 1


@pytest.mark.parametrize("mode", ["error", "redirect", "malformed", "incomplete", "boolean"])
def test_failure_does_not_advance_checkpoint_or_leak_sensitive_details(tmp_path, mode):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    with receiver(central, mode=mode) as (target, state):
        with pytest.raises(TransportError) as error:
            ship_once(producer, target, TOKEN)
        assert TOKEN not in str(error.value) and target not in str(error.value)
        assert "private response" not in str(error.value)
        assert producer.get_checkpoint("central") == 0
        assert len(state["calls"]) == 1  # Redirects must never forward the token.
        state["mode"] = "normal"
        assert ship_once(producer, target, TOKEN)["checkpoint"] == 1


def test_authentication_failure_is_retryable_without_discarding_evidence(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    with receiver(central) as (target, _state):
        with pytest.raises(TransportError):
            ship_once(producer, target, "another-long-secret-value-to-reject")
        assert producer.get_checkpoint("central") == 0
        assert central.export_requests() == []
        assert ship_once(producer, target, TOKEN)["sent"] == 1


def test_unreachable_receiver_leaves_queue_unchanged(tmp_path):
    store = MonitoringStore(tmp_path / "producer.db")
    record(store)
    server = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    port = server.server_port
    server.server_close()
    with pytest.raises(TransportError):
        ship_once(store, f"http://127.0.0.1:{port}", TOKEN, timeout=0.2)
    assert store.queue_status("central")["pending_count"] == 1


def test_response_timeout_retains_events_for_retry(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    with receiver(central, mode="timeout") as (target, state):
        with pytest.raises(TransportError):
            ship_once(producer, target, TOKEN, timeout=0.05)
        assert producer.get_checkpoint("central") == 0
        assert central.export_requests() == []
        state["mode"] = "normal"
        assert ship_once(producer, target, TOKEN)["sent"] == 1


@pytest.mark.parametrize("target", ["relative", "//localhost", "ftp://localhost", "http://192.0.2.1",
    "https://user:secret@example.com", "https://example.com?token=private", "https://example.com#fragment",
    "https://example.com:70000", "http://localhost:0", "https://example.com/ bad", "https://example.com\\bad"])
def test_invalid_or_unsafe_targets_are_rejected_without_network(tmp_path, target):
    store = MonitoringStore(tmp_path / "producer.db")
    with pytest.raises(TransportError):
        ship_once(store, target, TOKEN)


@pytest.mark.parametrize("changes", [{"token": "short"}, {"token": TOKEN + "\n"},
    {"timeout": 0}, {"timeout": float("inf")}, {"timeout": True},
    {"batch_size": 0}, {"batch_size": True}, {"batch_size": 101}, {"allow_http": "yes"}])
def test_invalid_delivery_parameters_are_rejected(tmp_path, changes):
    store = MonitoringStore(tmp_path / "producer.db")
    args = dict(target="http://localhost:8000", token=TOKEN)
    args.update(changes)
    with pytest.raises(TransportError):
        ship_once(store, **args)


def test_utf8_payload_limit_trims_at_event_boundary(tmp_path, monkeypatch):
    import laia_flights.monitoring.transport as transport
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    # Use multibyte characters to ensure the bound counts bytes rather than characters.
    record(producer, "one", model_version="版本" * 20)
    record(producer, "two", model_version="版本" * 20)
    event = producer.export_requests()[0]
    encoded = json.dumps({"events": [event]}, separators=(",", ":"), ensure_ascii=False).encode()
    monkeypatch.setattr(transport, "MAX_REQUEST_BYTES", len(encoded))
    with receiver(central) as (target, state):
        assert ship_once(producer, target, TOKEN)["sent"] == 1
        assert state["calls"][0]["size"] <= len(encoded)
        assert producer.queue_status("central")["pending_count"] == 1
        assert ship_once(producer, target, TOKEN)["sent"] == 1


def test_one_oversized_event_fails_without_advancing_cursor(tmp_path, monkeypatch):
    import laia_flights.monitoring.transport as transport
    producer = MonitoringStore(tmp_path / "producer.db")
    record(producer)
    monkeypatch.setattr(transport, "MAX_REQUEST_BYTES", 10)
    with pytest.raises(TransportError, match="One queued"):
        ship_once(producer, "http://localhost:8000", TOKEN)
    assert producer.get_checkpoint("central") == 0


def test_explicit_private_http_and_ipv6_loopback_validation_need_no_network_for_empty_queue(tmp_path):
    store = MonitoringStore(tmp_path / "producer.db")
    assert ship_once(store, "http://192.0.2.1/private", TOKEN, allow_http=True)["sent"] == 0
    assert ship_once(store, "http://[::1]:8000", TOKEN)["sent"] == 0


def test_read_secret_uses_explicit_file_or_environment_without_exposing_values(tmp_path, monkeypatch):
    monkeypatch.setenv("MONITORING_INGEST_TOKEN", TOKEN)
    assert read_secret() == TOKEN
    path = tmp_path / "ingest.secret"
    path.write_text(TOKEN + "\n", encoding="utf-8")
    assert read_secret(path) == TOKEN
    path.write_text(TOKEN + "\nsecond-line", encoding="utf-8")
    with pytest.raises(TransportError) as error:
        read_secret(path)
    assert TOKEN not in str(error.value)
    monkeypatch.delenv("MONITORING_INGEST_TOKEN")
    with pytest.raises(TransportError):
        read_secret()
    with pytest.raises(TransportError):
        read_secret(tmp_path / "missing.secret")


@pytest.fixture(scope="module")
def tls_files(tmp_path_factory):
    """Create short-lived local test credentials; no PEM keys enter Git."""
    openssl = shutil.which("openssl")
    if openssl is None:
        git_openssl = Path("C:/Program Files/Git/usr/bin/openssl.exe")
        if git_openssl.is_file():
            openssl = str(git_openssl)
    if openssl is None:
        pytest.skip("OpenSSL is required to generate temporary TLS test certificates")
    directory = tmp_path_factory.mktemp("monitoring-tls")
    config = directory / "openssl.cnf"
    config.write_text("[req]\ndistinguished_name = dn\nprompt = no\n[dn]\nCN = LAIA-local-test\n",
                      encoding="ascii")
    environment = dict(os.environ, OPENSSL_CONF=str(config))

    def execute(*args):
        subprocess.run([openssl, *map(str, args)], capture_output=True, check=True, env=environment)

    for name in ("trusted", "unrelated"):
        execute("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
                "-subj", "/CN=LAIA-Test-" + name,
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                "-keyout", directory / (name + ".key"), "-out", directory / (name + ".crt"))
    execute("req", "-new", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=LAIA-local-test",
            "-keyout", directory / "server.key", "-out", directory / "server.csr")
    extensions = directory / "server.ext"
    extensions.write_text("basicConstraints=critical,CA:FALSE\n"
                          "keyUsage=critical,digitalSignature,keyEncipherment\n"
                          "extendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1\n", encoding="ascii")
    execute("x509", "-req", "-in", directory / "server.csr", "-CA", directory / "trusted.crt",
            "-CAkey", directory / "trusted.key", "-set_serial", "1", "-days", "2",
            "-extfile", extensions, "-out", directory / "server.crt")
    return {"ca": directory / "trusted.crt", "unrelated_ca": directory / "unrelated.crt",
            "server_cert": directory / "server.crt", "server_key": directory / "server.key"}


def test_explicit_private_ca_delivers_over_verified_tls(tmp_path, tls_files):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    with receiver(central, tls=tls_files) as (target, state):
        assert ship_once(producer, target, TOKEN, ca_file=tls_files["ca"]) == {
            "sent": 1, "checkpoint": 1, "pending_count": 0}
        assert state["calls"][0]["authorization"] == "Bearer " + TOKEN
    assert len(central.export_requests()) == 1


@pytest.mark.parametrize("failure", ["untrusted", "unrelated_ca", "hostname"])
def test_tls_rejects_untrusted_authorities_and_wrong_server_identity(tmp_path, tls_files, failure):
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    options = {} if failure == "untrusted" else {"ca_file": tls_files["ca"]}
    if failure == "unrelated_ca":
        options["ca_file"] = tls_files["unrelated_ca"]
    with receiver(central, tls=tls_files) as (target, state):
        if failure == "hostname":
            target = target.replace("127.0.0.1", "localhost")
        with pytest.raises(TransportError) as error:
            ship_once(producer, target, TOKEN, **options)
        assert TOKEN not in str(error.value) and str(tls_files["ca"]) not in str(error.value)
        assert state["calls"] == []
        assert producer.get_checkpoint("central") == 0
        assert producer.queue_status("central")["pending_count"] == 1
    assert central.export_requests() == []


@pytest.mark.parametrize("invalid", ["missing", "malformed", "directory"])
def test_ca_configuration_fails_even_with_empty_queue_without_exposing_input(tmp_path, invalid):
    store = MonitoringStore(tmp_path / "producer.db")
    path = tmp_path / "private-ca-input"
    if invalid == "malformed":
        path.write_text("private-invalid-contents", encoding="ascii")
    elif invalid == "directory":
        path.mkdir()
    with pytest.raises(TransportError) as error:
        ship_once(store, "https://127.0.0.1", TOKEN, ca_file=path)
    assert str(path) not in str(error.value) and "private-invalid-contents" not in str(error.value)
    assert store.get_checkpoint("central") == 0


def test_ca_cannot_make_private_http_look_like_verified_https(tmp_path, tls_files):
    store = MonitoringStore(tmp_path / "producer.db")
    with pytest.raises(TransportError, match="requires an HTTPS"):
        ship_once(store, "http://127.0.0.1", TOKEN, ca_file=tls_files["ca"], allow_http=True)


@pytest.mark.parametrize("source", ["flag", "environment"])
def test_shipping_cli_uses_private_ca_without_global_trust_changes(tmp_path, tls_files, source,
                                                                monkeypatch, capsys):
    from scripts.monitoring.monitoring import main
    producer = MonitoringStore(tmp_path / "producer.db")
    central = MonitoringStore(tmp_path / "central.db")
    record(producer)
    token_file = tmp_path / "ingest-token"
    token_file.write_text(TOKEN + "\n", encoding="ascii")
    arguments = ["ship", "--db", str(producer.path), "--token-file", str(token_file)]
    if source == "flag":
        arguments.extend(["--ca-file", str(tls_files["ca"])])
    else:
        monkeypatch.setenv("MONITORING_CA_FILE", str(tls_files["ca"]))
    with receiver(central, tls=tls_files) as (target, _state):
        assert main([*arguments, "--target", target]) == 0
    output = capsys.readouterr()
    assert json.loads(output.out) == {"sent": 1, "checkpoint": 1, "pending_count": 0}
    assert TOKEN not in output.out + output.err
