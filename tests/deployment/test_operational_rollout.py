import hashlib
import json
import os
import subprocess
import sys

import pytest

from scripts.deployment.operational_rollout import rollout


MODEL = "a" * 64
REPORT = "b" * 64
SOURCE = "c" * 40


class FakeDocker:
    def __init__(self):
        self.calls = []
        self.containers = {
            name: {"Id": "old-" + name, "State": {"Running": True},
                   "Config": {"Image": "old-image", "Labels": {
                       "laia.role": "operational-shipper" if name.endswith("-shipper") else "operational-api"}}}
            for name in ("flight-api", "flight-api-shipper")
        }
        self.fail_exec = False
        self.fail_rename = False

    def image(self, _image):
        return {"Id": "sha256:" + "d" * 64,
                "Config": {"Labels": {"org.opencontainers.image.revision": SOURCE}, "User": "10001:10001"}}

    def container(self, name):
        return self.containers.get(name)

    def call(self, *args, timeout=45):
        self.calls.append(args)
        if args[:2] == ("run", "--rm"):
            if "sha256sum" in args:
                return (MODEL if args[-1].endswith("cascade.joblib") else REPORT) + "  " + args[-1]
            return ""
        if args[:2] == ("run", "-d"):
            name = args[args.index("--name") + 1]
            token = next(value.split("=", 1)[1] for value in args if value.startswith("laia.deployment-token="))
            self.containers[name] = {"Id": "new-" + name, "State": {"Running": True},
                                     "Config": {"Labels": {"laia.deployment-token": token}}}
        elif args[0] == "exec":
            if self.fail_exec:
                raise RuntimeError("shipper failed")
            return json.dumps({"checkpoint": 0, "last_sequence": 0, "pending_count": 0})
        elif args[0] == "stop":
            self.containers[args[-1]]["State"]["Running"] = False
        elif args[0] == "rename":
            if self.fail_rename:
                self.fail_rename = False
                raise RuntimeError("rename failed")
            self.containers[args[2]] = self.containers.pop(args[1])
        elif args[0] == "start":
            self.containers[args[1]]["State"]["Running"] = True
        elif args[0] == "rm":
            del self.containers[args[-1]]
        return ""


@pytest.fixture
def options(tmp_path):
    seed = tmp_path / "seed"
    seed.write_bytes(b"synthetic history")
    state = tmp_path / "state"
    state.mkdir()
    files = []
    for name in ("read-token", "ingest-token", "ca"):
        path = tmp_path / name
        path.write_text("synthetic")
        files.append(str(path))
    return {
        "image": "ghcr.io/laia-project/laia/operational-cascade@sha256:" + "d" * 64,
        "source_sha": SOURCE, "model_sha": MODEL, "report_sha": REPORT,
        "seed_sha": hashlib.sha256(seed.read_bytes()).hexdigest(), "seed": str(seed),
        "state": str(state), "read_token": files[0], "ingest_token": files[1], "ca_file": files[2],
        "shipper_image": "ghcr.io/laia-project/laia/monitor@sha256:" + "e" * 64,
        "target": "https://monitor.example/events", "name": "flight-api", "port": 8000,
        "cpus": "1", "memory": "3g", "tmp_size": "1g", "max_history_rows": 1000000,
    }


def test_operational_rollout_replaces_api_and_monitored_shipper(options):
    docker = FakeDocker()
    result = rollout(**options, docker=docker, probe=lambda _port: None)
    assert result == {"result": "deployed", "service_healthy": True, "shipper_running": True,
                      "monitoring_delivery_verified": False}
    assert docker.containers["flight-api"]["Id"] == "new-flight-api"
    assert docker.containers["flight-api-shipper"]["Id"] == "new-flight-api-shipper"
    assert not any("-previous-" in name for name in docker.containers)
    shipper = next(call for call in docker.calls if "--operational-store" in call)
    assert "https://monitor.example/events" in shipper
    assert any(f"src={options['state']},dst=/state" in arg for arg in shipper)


def test_operational_rollout_restores_both_services_on_monitor_failure(options):
    docker = FakeDocker()
    docker.fail_exec = True
    result = rollout(**options, docker=docker, probe=lambda _port: None)
    assert result["result"] == "rolled_back"
    assert docker.containers["flight-api"]["Id"] == "old-flight-api"
    assert docker.containers["flight-api-shipper"]["Id"] == "old-flight-api-shipper"
    assert all(value["State"]["Running"] for value in docker.containers.values())


def test_operational_rollout_restarts_old_service_if_rename_fails(options):
    docker = FakeDocker()
    docker.fail_rename = True
    result = rollout(**options, docker=docker, probe=lambda _port: None)
    assert result["result"] == "rolled_back"
    assert docker.containers["flight-api"]["State"]["Running"] is True


def test_operational_rollout_rejects_bad_seed_before_touching_services(options):
    docker = FakeDocker()
    options["seed_sha"] = "0" * 64
    with pytest.raises(ValueError, match="seed checksum"):
        rollout(**options, docker=docker, probe=lambda _port: None)
    assert not docker.calls


def test_operational_rollout_refuses_unowned_container(options):
    docker = FakeDocker()
    docker.containers["flight-api-shipper"]["Config"]["Labels"] = {}
    with pytest.raises(ValueError, match="not owned"):
        rollout(**options, docker=docker, probe=lambda _port: None)
    assert not any(call[0] in ("stop", "rename", "rm") for call in docker.calls)


def test_staging_rollout_needs_no_monitoring_and_keeps_state_in_its_volume(options):
    docker = FakeDocker()
    options.update(name="laia-staging", state="laia-staging-cascade", read_token=None,
                   shipper_image=None, ingest_token=None, ca_file=None, target=None)
    result = rollout(**options, docker=docker, probe=lambda _port: None, no_shipper=True, state_volume=True)
    assert result["result"] == "deployed" and result["shipper_running"] is False
    assert docker.calls[0] == ("volume", "inspect", "laia-staging-cascade")
    assert not any("--operational-store" in call or call[0] == "exec" for call in docker.calls)
    assert any("type=volume,src=laia-staging-cascade,dst=/state" in arg
               for call in docker.calls for arg in call)


def test_production_keeps_old_containers_and_installs_verified_seed_in_volume(options, tmp_path):
    docker = FakeDocker()
    options.update(state="laia-production-spool", shipper_image=options["image"])
    result = rollout(**options, docker=docker, probe=lambda _port: None, state_volume=True,
                     install_seed_in_volume=True, retain_previous=True)
    assert result["result"] == "deployed"
    assert docker.containers[result["previous_containers"]["flight-api"]]["Id"] == "old-flight-api"
    shipper = next(call for call in docker.calls if "--operational-store" in call)
    assert "type=volume,src=laia-production-spool,dst=/state" in shipper
    assert shipper[shipper.index("--entrypoint") + 1] == "python"
    seed_copy = next(call[-1] for call in docker.calls if call[-2] == "-c" and "tempfile.mkstemp" in call[-1])
    seed_copy = seed_copy.replace('Path("/input/seed.sqlite")', f"Path({options['seed']!r})")
    seed_copy = seed_copy.replace('Path("/state")', f"Path({str(tmp_path)!r})")
    seed_copy = seed_copy.replace('dir="/state"', f"dir={str(tmp_path)!r}")
    env = {**os.environ, "SEED_SHA256": options["seed_sha"]}
    subprocess.run([sys.executable, "-c", seed_copy], env=env, check=True)
    target = tmp_path / f"seed-{options['seed_sha']}.sqlite"
    assert target.read_bytes() == b"synthetic history"
    target.write_bytes(b"unexpected content")
    assert subprocess.run([sys.executable, "-c", seed_copy], env=env, capture_output=True).returncode != 0
    assert target.read_bytes() == b"unexpected content"
