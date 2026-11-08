"""Deploy a verified image; preserve the old container until readiness is proven."""
import argparse
import ipaddress
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
import uuid

if __package__:
    from scripts.deployment.release import emit, require
    from scripts.deployment.smoke_api import CLASSES, SAMPLES, check_service, request_json
else:
    from release import emit, require
    from smoke_api import CLASSES, SAMPLES, check_service, request_json


class Docker:
    def call(self, *args, timeout=45):
        result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
        if result.returncode:
            # Do not print container configuration, environment or arbitrary application logs.
            raise RuntimeError(f"Docker {args[0]} failed with exit {result.returncode}")
        return result.stdout.strip()

    def container(self, name):
        found = self.call("container", "ls", "--all", "--filter", "name=^/" + re.escape(name) + "$",
                          "--format", "{{.Names}}")
        if not found:
            return None
        if found != name:
            raise RuntimeError("Ambiguous container identity")
        return json.loads(self.call("container", "inspect", name))[0]

    def image(self, image):
        return json.loads(self.call("image", "inspect", image))[0]


def _monitoring_mounts(volume, token_file):
    """Validate explicit host resources; Docker must not create them implicitly."""
    if volume is None:
        if token_file is not None:
            raise ValueError("A monitoring token file requires a monitoring volume")
        return []
    require(volume, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", "monitoring volume")
    mounts = ["--mount", f"type=volume,src={volume},dst=/spool"]
    if token_file is not None:
        if (not isinstance(token_file, str) or token_file != token_file.strip()
                or any(character in token_file for character in ",\r\n\x00")
                or ".." in Path(token_file).parts):
            raise ValueError("Invalid monitoring token file path")
        path = Path(token_file)
        if not path.is_absolute() or not path.is_file() or path.is_symlink():
            raise ValueError("Monitoring token file must be an existing absolute regular file")
        mounts.extend(["--mount", f"type=bind,src={path},dst=/run/secrets/read_token,readonly"])
    return mounts


def _uses_monitoring(container):
    config = container.get("Config", {})
    command = (config.get("Entrypoint") or []) + (config.get("Cmd") or [])
    return any(str(argument).startswith("--monitor-db") for argument in command)


def _check_monitoring_container(container, volume, token_file):
    """Check actual storage/command metadata without exposing environment values."""
    mounts = container.get("Mounts", [])
    if not any(mount.get("Type") == "volume" and mount.get("Name") == volume
               and mount.get("Destination") == "/spool" and mount.get("RW") is True
               for mount in mounts):
        raise ValueError("Monitoring spool mount mismatch")
    config = container.get("Config", {})
    command = (config.get("Entrypoint") or []) + (config.get("Cmd") or [])
    pairs = list(zip(command, command[1:]))
    if ("--monitor-db", "/spool/events.sqlite3") not in pairs:
        raise ValueError("Monitoring is not enabled for the expected spool")
    if token_file is not None:
        if not any(mount.get("Type") == "bind" and mount.get("Destination") == "/run/secrets/read_token"
                   and mount.get("RW") is False for mount in mounts):
            raise ValueError("Monitoring read token mount mismatch")
        if ("--monitor-read-token-file", "/run/secrets/read_token") not in pairs:
            raise ValueError("Monitoring queue metrics are not enabled")


def _check_monitoring_ready(base, wait_seconds, expected_config=None):
    """Probe monitored production through GET only, without synthetic events."""
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            health = request_json(base, "/health", timeout=min(2, max(0.1, deadline - time.monotonic())))
            if health.get("ready") is not True or health.get("monitoring_ready") is not True:
                raise AssertionError("Monitoring is not ready")
            require(health.get("config_sha256"), r"[0-9a-f]{64}", "monitoring configuration hash")
            if expected_config is not None and health["config_sha256"] != expected_config:
                raise AssertionError("Running model configuration mismatch")
            return health["config_sha256"]
        except (URLError, HTTPError, AssertionError, ValueError, TimeoutError, OSError) as error:
            if time.monotonic() >= deadline:
                raise AssertionError("Monitored service did not become ready") from error
            time.sleep(min(1, max(0, deadline - time.monotonic())))


def _monitoring_preflight(docker, image_id, name, volume, token_file, mounts):
    """Prove access and schema compatibility without migrating the live spool.

    The administrator initializes the volume and database before deployment.
    A schema-changing upgrade needs a coordinated backup/migration procedure;
    this release path must remain compatible with the previous writer.
    """
    resources = json.loads(docker.call("volume", "inspect", volume))
    if len(resources) != 1 or resources[0].get("Name") != volume:
        raise ValueError("Monitoring volume must already exist")
    script = """from contextlib import closing
import os
import json
from pathlib import Path
import sqlite3
import tempfile
from laia_flights.monitoring.store import MonitoringStore
from laia_flights.monitoring.transport import read_secret

database = Path('/spool/events.sqlite3')
if not database.is_file() or not os.access(database, os.W_OK):
    raise ValueError('Monitoring spool must be initialized and writable')
with tempfile.NamedTemporaryFile(prefix='.laia-rollout-', dir='/spool') as probe:
    probe.write(b'permission probe')
    probe.flush()
    os.fsync(probe.fileno())
with tempfile.TemporaryDirectory(prefix='laia-schema-') as directory:
    expected = MonitoringStore(Path(directory) / 'events.sqlite3')
    with closing(sqlite3.connect(str(expected.path))) as connection:
        supported = connection.execute('PRAGMA user_version').fetchone()[0]
with closing(sqlite3.connect('file:/spool/events.sqlite3?mode=ro', uri=True)) as connection:
    actual = connection.execute('PRAGMA user_version').fetchone()[0]
if actual != supported:
    raise ValueError('Coordinated monitoring schema migration required')
"""
    if token_file is not None:
        script += "read_secret(Path('/run/secrets/read_token'))\n"
    # The checksum-verified candidate executes its prediction checks without a
    # monitor. Synthetic readiness traffic must never enter the real ledger.
    script += """import joblib
from laia_flights.serving.api import create_app
predictor = joblib.load('model_data/model.pkl')
app = create_app(predictor)
"""
    script += "samples = " + repr(SAMPLES) + "\nclasses = " + repr(CLASSES) + "\n"
    script += """with app.test_client() as client:
    health = client.get('/health')
    if health.status_code != 200 or health.json.get('ready') is not True:
        raise ValueError('Candidate model is not ready')
    singles = []
    for row in samples:
        response = client.post('/classify', json={'instances':[row]})
        if response.status_code != 200 or len(response.json.get('classifications', [])) != 1:
            raise ValueError('Candidate single prediction failed')
        singles.append(response.json['classifications'][0])
    if any(value not in classes for value in singles):
        raise ValueError('Candidate returned an invalid classification')
    order = [2, 0, 1, 2]
    batch = client.post('/classify', json={'instances':[samples[index] for index in order]})
    if batch.status_code != 200 or batch.json.get('classifications') != [singles[index] for index in order]:
        raise ValueError('Candidate batch ordering failed')
    bad = client.post('/classify', json={'instances':[{**samples[0], 'DISTANCE':'far'}]})
    if bad.status_code != 400 or bad.json.get('error') != 'invalid_input':
        raise ValueError('Candidate input validation failed')
print(json.dumps({'config_sha256':health.json['config_sha256'], 'schema_version':supported}))
"""
    try:
        result = json.loads(docker.call(
            "run", "--rm", "--name", name, "--read-only", "--network", "none",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", *mounts, "--entrypoint", "python",
            image_id, "-c", script))
        require(result.get("config_sha256"), r"[0-9a-f]{64}", "candidate configuration hash")
        return result["config_sha256"]
    finally:
        if docker.container(name) is not None:
            docker.call("rm", "-f", name)


def rollout(image, source_sha, model_sha, name="flight-api", port=8000,
            wait_seconds=60, docker=None, probe=None, bind_address="0.0.0.0",
            monitor_volume=None, monitor_read_token_file=None):
    require(image, r"(?:ghcr\.io/[a-z0-9_./-]+@sha256:|sha256:)[0-9a-f]{64}", "image digest")
    require(source_sha, r"[0-9a-f]{40}", "source SHA")
    require(model_sha, r"[0-9a-f]{64}", "model checksum")
    require(name, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", "container name")
    if not 1 <= port <= 65535 or wait_seconds <= 0:
        raise ValueError("Invalid serving port or readiness timeout")
    if not isinstance(ipaddress.ip_address(bind_address), ipaddress.IPv4Address):
        raise ValueError("An IPv4 serving bind address is required")
    monitoring_mounts = _monitoring_mounts(monitor_volume, monitor_read_token_file)
    docker = docker or Docker()
    probe_host = "127.0.0.1" if bind_address == "0.0.0.0" else bind_address
    probe_base = f"http://{probe_host}:{port}"
    token = uuid.uuid4().hex[:12]
    backup, model_check = name + "-previous-" + token, name + "-model-" + token
    monitor_check = name + "-monitor-" + token
    state = {"result": "failed", "previous_image": "", "previous_container": "",
             "image": image, "service_healthy": False}
    if monitor_volume is not None:
        state.update(monitoring_requested=True, monitoring_volume=monitor_volume)
    old = None
    backed_up = False
    mutated = False
    monitoring_config, previous_monitoring_config = None, None

    def healthy(expected_image, expected_id=None, check_monitoring=False):
        current = docker.container(name)
        if (current is None or not current["State"]["Running"]
                or current["Config"]["Image"] != expected_image
                or (expected_id is not None and current["Id"] != expected_id)):
            raise RuntimeError("Running container identity mismatch")
        if check_monitoring:
            _check_monitoring_container(current, monitor_volume, monitor_read_token_file)
        if probe is not None:
            probe()
        elif _uses_monitoring(current):
            expected = monitoring_config if check_monitoring else previous_monitoring_config
            _check_monitoring_ready(probe_base, wait_seconds, expected)
        else:
            check_service(probe_base, wait_seconds)

    try:
        # All image verification happens before the existing service is stopped.
        if not image.startswith("sha256:"):
            docker.call("pull", image, timeout=180)
        info = docker.image(image)
        if (info["Config"].get("Labels") or {}).get("org.opencontainers.image.revision") != source_sha:
            raise ValueError("Image revision mismatch")
        require(info["Config"].get("User"), r"[1-9][0-9]*(?::[0-9]+)?", "nonroot numeric runtime user")
        try:
            actual = docker.call("run", "--rm", "--name", model_check, "--read-only", "--network", "none",
                                 "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                                 "--entrypoint", "sha256sum", info["Id"], "model_data/model.pkl")
            if actual.split()[0] != model_sha:
                raise ValueError("Packaged model checksum mismatch")
        finally:
            if docker.container(model_check) is not None:
                docker.call("rm", "-f", model_check)
        old = docker.container(name)
        if old is not None:
            previous_spools = [mount for mount in old.get("Mounts", [])
                               if mount.get("Destination") == "/spool"]
            if _uses_monitoring(old) and monitor_volume is None:
                raise ValueError("Existing monitoring must not be silently disabled")
            if previous_spools and (len(previous_spools) != 1
                    or previous_spools[0].get("Type") != "volume"
                    or previous_spools[0].get("Name") != monitor_volume):
                raise ValueError("Existing monitoring spool must not be replaced")
            if probe is None and _uses_monitoring(old):
                previous_monitoring_config = _check_monitoring_ready(probe_base, wait_seconds)
        if monitor_volume is not None:
            monitoring_config = _monitoring_preflight(
                docker, info["Id"], monitor_check, monitor_volume,
                monitor_read_token_file, monitoring_mounts)
            state["monitoring_config_sha256"] = monitoring_config
        if old is not None:
            state["previous_image"] = old["Image"]
            mutated = True
            docker.call("stop", "--time", "10", name)
            docker.call("rename", name, backup)
            backed_up = True
            state["previous_container"] = backup
        run_options = ["run", "-d", "--name", name, "--label", "laia.deployment-token=" + token,
                       "--restart", "unless-stopped", "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                       "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                       "-p", f"{bind_address}:{port}:8000", *monitoring_mounts]
        if monitor_volume is not None:
            run_options.extend(["--entrypoint", "python", info["Id"], "flight_app.py", "--model",
                                "model_data/model.pkl", "--host", "0.0.0.0", "--port", "8000",
                                "--monitor-db", "/spool/events.sqlite3"])
            if monitor_read_token_file is not None:
                run_options.extend(["--monitor-read-token-file", "/run/secrets/read_token"])
        else:
            run_options.append(info["Id"])
        docker.call(*run_options)
        healthy(info["Id"], check_monitoring=monitor_volume is not None)
        state.update(result="deployed", service_healthy=True)
        if backed_up:
            # Only remove this rollout's stopped backup after new-service readiness.
            try:
                docker.call("rm", backup)
                state["previous_container"] = ""
            except (RuntimeError, subprocess.SubprocessError):
                state["cleanup_required"] = True
        return state
    except (KeyboardInterrupt, AssertionError, ValueError, KeyError, IndexError, TypeError, RuntimeError, OSError, subprocess.SubprocessError):
        if state["result"] == "deployed":
            # Readiness is the commit point. A later cleanup interruption must not
            # remove the healthy service after its previous container was deleted.
            state["cleanup_required"] = True
            return state
        try:
            current = docker.container(name)
            if current is not None and (current["Config"].get("Labels") or {}).get("laia.deployment-token") == token:
                docker.call("rm", "-f", name)
            elif current is not None and backed_up:
                raise RuntimeError("Container name was taken by an unrelated service")
            if backed_up:
                docker.call("rename", backup, name)
                state["previous_container"] = ""
                docker.call("start", name)
                # Renaming preserves the exact old container, ports, volumes and environment.
                healthy(old["Config"]["Image"], expected_id=old["Id"])
                state.update(result="rolled_back", service_healthy=True)
            elif mutated and old is not None:
                if old["State"]["Running"]:
                    docker.call("start", name)
                healthy(old["Config"]["Image"], expected_id=old["Id"])
                state["service_healthy"] = True
        except (KeyboardInterrupt, AssertionError, ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.SubprocessError):
            if mutated:
                state["result"] = "rollback_failed"
        return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--model-sha", required=True)
    parser.add_argument("--name", default="flight-api")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--wait-seconds", type=float, default=60)
    parser.add_argument("--bind-address", default="0.0.0.0")
    parser.add_argument("--monitor-volume", help="Existing initialized named volume for /spool")
    parser.add_argument("--monitor-read-token-file", help="Existing absolute host read-token file; never a token value")
    parser.add_argument("--output", required=True)
    parser.add_argument("--github-output")
    args = parser.parse_args()
    def interrupted(_signum, _frame):
        raise InterruptedError("Deployment interrupted")
    previous_handler = signal.signal(signal.SIGTERM, interrupted)
    try:
        state = rollout(args.image, args.source_sha, args.model_sha, args.name, args.port, args.wait_seconds,
                        bind_address=args.bind_address, monitor_volume=args.monitor_volume,
                        monitor_read_token_file=args.monitor_read_token_file)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
    Path(args.output).write_text(json.dumps(state, sort_keys=True) + "\n", encoding="utf-8")
    if args.github_output:
        emit(args.github_output, {key: state[key] for key in ("result", "previous_image", "previous_container")})
    print(json.dumps(state, sort_keys=True))
    return 0 if state["result"] == "deployed" and not state.get("cleanup_required") else 1


if __name__ == "__main__":
    sys.exit(main())
