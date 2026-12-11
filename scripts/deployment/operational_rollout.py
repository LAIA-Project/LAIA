"""Roll out the frozen operational cascade with persistent history and monitoring."""
import argparse
import json
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
import uuid

from scripts.deployment.release import file_sha256, require
from scripts.deployment.rollout import Docker
from scripts.deployment.smoke_api import request_json


def _path(value, *, directory=False):
    if (not isinstance(value, str) or any(c in value for c in ",\r\n\x00")
            or not Path(value).is_absolute() or ".." in Path(value).parts):
        raise ValueError("Invalid operational runtime path")
    path = Path(value)
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("Operational runtime paths must not use symlinks")
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError("Operational runtime path does not exist")
    return str(path)


def _target(value):
    try:
        target = urlsplit(value)
        if (target.scheme != "https" or not target.hostname or target.username is not None
                or target.password is not None or target.query or target.fragment
                or "\\" in value or any(c.isspace() or ord(c) < 33 for c in value)):
            raise ValueError
        if target.port is not None and not 1 <= target.port <= 65535:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Monitoring requires an authenticated HTTPS target") from None
    return value


def _health(port, timeout=120):
    deadline = time.monotonic() + timeout
    while True:
        try:
            result = request_json(f"http://127.0.0.1:{port}", "/health", timeout=2)
            if result.get("ready") is not True:
                raise ValueError("Service is not ready")
            return
        except (URLError, HTTPError, TimeoutError, OSError, ValueError, AssertionError) as error:
            if time.monotonic() >= deadline:
                raise RuntimeError("Operational service did not become ready") from error
            time.sleep(1)


def rollout(*, image, source_sha, model_sha, report_sha, seed_sha, seed, state, read_token,
            shipper_image, ingest_token, ca_file, target, name, port, cpus, memory, tmp_size,
            max_history_rows, docker=None, probe=None, no_shipper=False, state_volume=False,
            install_seed_in_volume=False, retain_previous=False):
    """Verify, replace and roll back the exact API and monitoring shipper together."""
    require(image, r"ghcr\.io/[a-z0-9_./-]+@sha256:[0-9a-f]{64}", "image")
    if not no_shipper:
        require(shipper_image, r"[a-z0-9][a-z0-9._:/-]*@sha256:[0-9a-f]{64}", "monitoring image")
    require(source_sha, r"[0-9a-f]{40}", "source SHA")
    for value, label in ((model_sha, "model"), (report_sha, "report"), (seed_sha, "history seed")):
        require(value, r"[0-9a-f]{64}", label + " checksum")
    require(name, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,48}", "service name")
    require(cpus, r"(?:[1-9][0-9]*(?:\.[0-9]+)?|0\.[0-9]*[1-9][0-9]*)", "CPU limit")
    for value in (memory, tmp_size):
        require(value, r"[1-9][0-9]*[mMgG]", "memory limit")
    if type(port) is not int or not 1 <= port <= 65535 or type(max_history_rows) is not int or max_history_rows < 1:
        raise ValueError("Invalid operational port or history limit")
    seed = _path(seed)
    if state_volume:
        require(state, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", "state volume")
        state_mount = f"type=volume,src={state},dst=/state"
    else:
        state = _path(state, directory=True)
        state_mount = f"type=bind,src={state},dst=/state"
    if install_seed_in_volume and not state_volume:
        raise ValueError("Installing the seed requires a state volume")
    if read_token is not None:
        read_token = _path(read_token)
    if not no_shipper:
        if read_token is None:
            raise ValueError("Production monitoring requires a metrics token")
        ingest_token, ca_file = map(_path, (ingest_token, ca_file))
        _target(target)
    if file_sha256(seed) != seed_sha:
        raise ValueError("January history seed checksum mismatch")
    docker = docker or Docker()
    if state_volume:
        docker.call("volume", "inspect", state)
    docker.call("pull", image, timeout=180)
    if not no_shipper and shipper_image != image:
        docker.call("pull", shipper_image, timeout=180)
    info = docker.image(image)
    if (info["Config"].get("Labels") or {}).get("org.opencontainers.image.revision") != source_sha:
        raise ValueError("Operational image revision mismatch")
    if info["Config"].get("User") != "10001:10001":
        raise ValueError("Operational image runtime user mismatch")
    for path, digest in (("/candidate/cascade.joblib", model_sha), ("/candidate/report.json", report_sha)):
        actual = docker.call("run", "--rm", "--network", "none", "--read-only", "--entrypoint",
                             "sha256sum", info["Id"], path)
        if actual.split()[0] != digest:
            raise ValueError("Operational image candidate checksum mismatch")
    seed_path = "/history/seed.sqlite"
    if install_seed_in_volume:
        copy_seed = """import hashlib, os, shutil, tempfile
from pathlib import Path
source = Path("/input/seed.sqlite")
target = Path("/state") / ("seed-" + os.environ["SEED_SHA256"] + ".sqlite")
def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()
if target.exists():
    if not target.is_file() or digest(target) != os.environ["SEED_SHA256"]:
        raise ValueError("Existing seed does not match the release")
else:
    fd, temporary = tempfile.mkstemp(prefix=".seed-", dir="/state")
    try:
        with os.fdopen(fd, "wb") as output, source.open("rb") as data:
            shutil.copyfileobj(data, output)
            output.flush()
            os.fsync(output.fileno())
        if digest(Path(temporary)) != os.environ["SEED_SHA256"]:
            raise ValueError("Copied seed checksum mismatch")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
"""
        docker.call("run", "--rm", "--network", "none", "--read-only",
                    "--mount", state_mount, "--mount", f"type=bind,src={seed},dst=/input/seed.sqlite,readonly",
                    "-e", f"SEED_SHA256={seed_sha}", "--entrypoint", "python", info["Id"],
                    "-c", copy_seed, timeout=180)
        mounts = ["--mount", f"type=volume,src={state},dst=/history,readonly"]
        seed_path = f"/history/seed-{seed_sha}.sqlite"
    else:
        mounts = ["--mount", f"type=bind,src={seed},dst=/history/seed.sqlite,readonly"]
    if read_token is not None:
        mounts += ["--mount", f"type=bind,src={read_token},dst=/run/secrets/read_token,readonly"]
    environment = ["-e", "LAIA_CANDIDATE_DIR=/candidate", "-e", f"LAIA_TRUSTED_REPORT_SHA256={report_sha}",
                   "-e", "LAIA_AIRPORT_TIMEZONES=/candidate/airport_timezones.csv",
                   "-e", "LAIA_MONITOR_DB=/state/operational.sqlite",
                   "-e", f"LAIA_MAX_HISTORY_ROWS={max_history_rows}",
                   "-e", f"LAIA_HISTORY_SEED={seed_path}", "-e", f"LAIA_HISTORY_SEED_SHA256={seed_sha}"]
    if read_token is not None:
        environment += ["-e", "LAIA_MONITOR_READ_TOKEN_FILE=/run/secrets/read_token"]
    common = ["--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
              "--cpus", cpus, "--memory", memory, "--pids-limit", "256",
              "--tmpfs", f"/tmp:rw,noexec,nosuid,size={tmp_size}"]
    preflight = """from operational_wsgi import create_application
app = create_application()
flight = {"FL_DATE":"2024-01-03","OP_UNIQUE_CARRIER":"AA","OP_CARRIER_FL_NUM":1,
          "ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1100,
          "CRS_ELAPSED_TIME":180,"DISTANCE":1000}
with app.test_client() as client:
    response = client.post("/classify", json={"instances":[flight], "mode":"live", "request_id":"release-preflight"})
    if response.status_code != 200 or response.json.get("classifications", [None])[0] not in (
            "on_time", "moderate_delay", "severe_delay"):
        raise ValueError("Operational candidate preflight failed")
"""
    docker.call("run", "--rm", "--network", "none", *common,
                "--tmpfs", "/state:rw,nosuid,size=64m,mode=1777", *mounts, *environment,
                "--entrypoint", "python", info["Id"], "-c", preflight, timeout=180)
    # Test the actual persistent directory and any existing seed binding before stopping a service.
    state_check = """import os, sqlite3, tempfile
from pathlib import Path
from laia_flights.monitoring.store import check_schema
with tempfile.NamedTemporaryFile(dir="/state") as probe:
    probe.write(b"probe"); probe.flush(); os.fsync(probe.fileno())
path = Path("/state/operational.sqlite")
if path.exists():
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        check_schema(db)
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE name='operational_seed_activation'").fetchone()
        if exists:
            binding = db.execute("SELECT seed_sha256 FROM operational_seed_activation").fetchone()
            if binding is None or binding[0] != os.environ["LAIA_HISTORY_SEED_SHA256"]:
                raise ValueError("Persistent state is bound to another history seed")
        elif db.execute("SELECT 1 FROM requests LIMIT 1").fetchone():
            raise ValueError("Existing unseeded state requires a separate migration")
"""
    docker.call("run", "--rm", "--network", "none", *common,
                "--mount", state_mount, *environment,
                "--entrypoint", "python", info["Id"], "-c", state_check, timeout=180)
    if file_sha256(seed) != seed_sha:
        raise ValueError("January history seed changed during preflight")
    token = uuid.uuid4().hex[:12]
    shipper = name + "-shipper"
    names = (name,) if no_shipper else (name, shipper)
    backups = {item: item + "-previous-" + token for item in names}
    previous = {item: docker.container(item) for item in names}
    for item in names:
        if previous[item] is None:
            continue
        labels = previous[item]["Config"].get("Labels") or {}
        role = labels.get("laia.role")
        allowed = (role == ("operational-api" if item == name else "operational-shipper")
                   or (item == name and (role == "staging-service"
                                         or bool(labels.get("laia.deployment-token")))))
        if not allowed:
            raise ValueError("Existing container is not owned by the release pipeline")
    was_running = {item: bool(previous[item] and previous[item]["State"]["Running"]) for item in names}
    renamed = []
    stopped = []
    result = {"result": "failed", "service_healthy": False, "shipper_running": False,
              "monitoring_delivery_verified": False}
    try:
        for item in names:
            if previous[item] is not None:
                docker.call("stop", "--time", "10", item)
                stopped.append(item)
                docker.call("rename", item, backups[item])
                renamed.append(item)
        docker.call("run", "-d", "--name", name, "--label", "laia.deployment-token=" + token,
                    "--label", "laia.role=operational-api",
                    "--restart", "unless-stopped", *common, *mounts,
                    "--mount", state_mount, *environment,
                    "-p", f"127.0.0.1:{port}:8000", info["Id"])
        (probe or _health)(port)
        if not no_shipper:
            docker.call("run", "-d", "--name", shipper, "--label", "laia.deployment-token=" + token,
                        "--label", "laia.role=operational-shipper",
                        "--restart", "unless-stopped", "--read-only", "--cap-drop", "ALL",
                        "--security-opt", "no-new-privileges", "--pids-limit", "128", "--user", "10001:10001",
                        "--cpus", "0.5", "--memory", "512m",
                        "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
                        "--mount", state_mount,
                        "--mount", f"type=bind,src={ingest_token},dst=/run/secrets/ingest_token,readonly",
                        "--mount", f"type=bind,src={ca_file},dst=/run/certs/monitor-ca.crt,readonly",
                        "--entrypoint", "python", shipper_image, "-m", "scripts.monitoring.monitoring", "ship",
                        "--db", "/state/operational.sqlite", "--operational-store", "--target", target,
                        "--token-file", "/run/secrets/ingest_token", "--ca-file", "/run/certs/monitor-ca.crt",
                        "--interval", "5")
            status = json.loads(docker.call("exec", shipper, "python", "-m", "scripts.monitoring.monitoring",
                                            "status", "--db", "/state/operational.sqlite"))
            if any(type(status.get(key)) is not int or status[key] < 0
                   for key in ("checkpoint", "last_sequence", "pending_count")) or (
                       status["checkpoint"] > status["last_sequence"]):
                raise ValueError("Operational monitoring status is invalid")
            current_shipper = docker.container(shipper)
            if current_shipper is None or not current_shipper["State"]["Running"]:
                raise RuntimeError("Operational monitoring shipper is not running")
            result["shipper_running"] = True
        result.update(result="deployed", service_healthy=True)
    except (KeyboardInterrupt, AssertionError, KeyError, TypeError, ValueError,
            RuntimeError, OSError, subprocess.SubprocessError) as error:
        result["error"] = type(error).__name__
        try:
            for item in reversed(names):
                current = docker.container(item)
                if current is not None and (current["Config"].get("Labels") or {}).get("laia.deployment-token") == token:
                    docker.call("rm", "-f", item)
                elif current is not None and item in renamed:
                    raise RuntimeError("Operational container ownership changed")
            for item in reversed(renamed):
                docker.call("rename", backups[item], item)
            for item in reversed(stopped):
                if was_running[item]:
                    docker.call("start", item)
            if name in stopped and was_running[name]:
                (probe or _health)(port)
            result["result"] = "rolled_back" if stopped else "failed"
        except (KeyboardInterrupt, AssertionError, KeyError, TypeError, ValueError,
                RuntimeError, OSError, subprocess.SubprocessError):
            result["result"] = "rollback_failed"
        return result
    for item in renamed:
        if retain_previous:
            result.setdefault("previous_containers", {})[item] = backups[item]
            continue
        try:
            docker.call("rm", backups[item])
        except (RuntimeError, subprocess.SubprocessError):
            result["cleanup_required"] = True
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("image", "source-sha", "model-sha", "report-sha", "seed-sha", "seed", "state", "name",
                 "cpus", "memory", "tmp-size", "output"):
        parser.add_argument("--" + name, required=True)
    for name in ("read-token", "shipper-image", "ingest-token", "ca-file", "target"):
        parser.add_argument("--" + name)
    parser.add_argument("--no-shipper", action="store_true")
    parser.add_argument("--state-volume", action="store_true")
    parser.add_argument("--install-seed-in-volume", action="store_true")
    parser.add_argument("--retain-previous", action="store_true")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    args = vars(parser.parse_args())
    output = Path(args.pop("output"))
    def interrupted(_signum, _frame):
        raise InterruptedError("Operational rollout interrupted")
    previous = signal.signal(signal.SIGTERM, interrupted)
    try:
        result = rollout(**args)
    finally:
        signal.signal(signal.SIGTERM, previous)
    output.write_text(json.dumps(result, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["result"] == "deployed" and not result.get("cleanup_required") else 1


if __name__ == "__main__":
    sys.exit(main())
