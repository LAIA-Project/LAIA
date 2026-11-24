import copy
import json
import subprocess

import pytest

from scripts.deployment.rollout import _check_monitoring_ready, rollout

SHA, MODEL, IMAGE_ID = "a" * 40, "c" * 64, "sha256:" + "d" * 64
IMAGE = "ghcr.io/laia-project/laia/ml-flask-app@sha256:" + "e" * 64


class FakeDocker:
    def __init__(self, old=True, fault=None):
        self.fault, self.calls = fault, []
        self.containers = {}
        self.info = {"Id": IMAGE_ID, "Config": {"User": "10001:10001", "Labels": {"org.opencontainers.image.revision": SHA}}}
        if old:
            self.containers["test-api"] = {"Id": "old-container", "Image": "old-image-id",
                "Config": {"Image": "old-image-reference", "Env": ["PRESERVE=fixture"], "Labels": {}},
                "HostConfig": {"PortBindings": {"8000/tcp": [{"HostPort": "8000"}]}}, "State": {"Running": True}}

    def container(self, name):
        return copy.deepcopy(self.containers.get(name))

    def image(self, image):
        return copy.deepcopy(self.info)

    def call(self, *args, **kwargs):
        self.calls.append(args)
        if args[0] == "pull":
            if self.fault == "pull":
                raise RuntimeError("Injected pull failure")
        elif args[0] == "run":
            if "--entrypoint" in args and args[args.index("--entrypoint") + 1] == "sha256sum":
                return ("0" * 64 if self.fault == "checksum" else MODEL) + " model_data/model.pkl"
            if "--entrypoint" in args and "-c" in args:
                if self.fault == "monitor_preflight":
                    raise RuntimeError("Injected incompatible monitoring schema")
                return json.dumps({"config_sha256": "f" * 64})
            name = args[args.index("--name") + 1]
            token = args[args.index("--label") + 1].split("=", 1)[1]
            image_index = args.index(IMAGE_ID)
            mounts = []
            for index, argument in enumerate(args):
                if argument == "--mount":
                    parts = dict(item.split("=", 1) if "=" in item else (item, True)
                                 for item in args[index + 1].split(","))
                    mounts.append({"Type": parts["type"], "Name": parts.get("src"),
                                   "Destination": parts["dst"], "RW": "readonly" not in parts})
            self.containers[name] = {"Id": "new-container", "Image": IMAGE_ID,
                "Config": {"Image": args[image_index], "Cmd": list(args[image_index + 1:]),
                           "Labels": {"laia.deployment-token": token}},
                "Mounts": mounts, "State": {"Running": True}}
            if self.fault == "mount_missing":
                self.containers[name]["Mounts"] = []
            if self.fault == "monitor_not_enabled":
                self.containers[name]["Config"]["Cmd"] = []
            if self.fault == "start_new":
                raise RuntimeError("Injected new-container start failure")
            if self.fault == "timeout":
                raise subprocess.TimeoutExpired("docker", 1)
            if self.fault == "interrupt":
                raise InterruptedError("Injected cancellation")
        elif args[0] == "stop":
            self.containers[args[-1]]["State"]["Running"] = False
        elif args[0] == "rename":
            if self.fault == "rename" and args[1] == "test-api":
                raise RuntimeError("Injected rename failure")
            self.containers[args[2]] = self.containers.pop(args[1])
        elif args[0] == "start":
            if self.fault == "start_old":
                raise RuntimeError("Injected rollback start failure")
            self.containers[args[-1]]["State"]["Running"] = True
        elif args[0] == "rm":
            if self.fault == "cleanup_io" and "-previous-" in args[-1]:
                raise OSError("Injected post-readiness interruption")
            if self.fault == "cleanup" and "-previous-" in args[-1]:
                raise RuntimeError("Injected backup cleanup failure")
            self.containers.pop(args[-1], None)
        elif args[0] == "volume":
            if self.fault == "missing_volume":
                raise RuntimeError("Monitoring volume does not exist")
            return json.dumps([{"Name": args[-1]}])
        return ""


def execute(docker, fail_new=False, fail_old=False, **kwargs):
    def probe():
        old = docker.containers["test-api"]["Id"] == "old-container"
        if (old and fail_old) or (not old and fail_new):
            raise AssertionError("Injected HTTP failure")
    return rollout(IMAGE, SHA, MODEL, "test-api", docker=docker, probe=probe, **kwargs)


@pytest.mark.parametrize("fault", ["pull", "checksum"])
def test_preflight_failure_keeps_old_service_untouched(fault):
    docker = FakeDocker(fault=fault)
    original = docker.container("test-api")
    assert execute(docker)["result"] == "failed"
    assert docker.container("test-api") == original
    assert not any(call[0] in ("stop", "rename", "rm") for call in docker.calls)


def test_success_only_removes_backup_after_readiness():
    docker = FakeDocker()
    state = execute(docker)
    assert state["result"] == "deployed" and state["service_healthy"]
    assert list(docker.containers) == ["test-api"]
    assert docker.containers["test-api"]["Id"] == "new-container"
    assert docker.calls[-1][0] == "rm"


@pytest.mark.parametrize("fault", [None, "start_new", "timeout", "interrupt"])
def test_bad_candidate_restores_exact_old_container_and_configuration(fault):
    docker = FakeDocker(fault=fault)
    original = docker.container("test-api")
    state = execute(docker, fail_new=True)
    assert state["result"] == "rolled_back" and state["service_healthy"]
    assert docker.container("test-api") == original
    assert list(docker.containers) == ["test-api"]


@pytest.mark.parametrize("fault,fail_old", [(None, True), ("start_old", False)])
def test_failed_recovery_is_never_reported_as_success(fault, fail_old):
    docker = FakeDocker(fault=fault)
    state = execute(docker, fail_new=True, fail_old=fail_old)
    assert state["result"] == "rollback_failed" and not state["service_healthy"]


def test_first_deployment_failure_does_not_claim_rollback():
    docker = FakeDocker(old=False)
    state = execute(docker, fail_new=True)
    assert state["result"] == "failed"
    assert docker.containers == {}


def test_rename_failure_recovers_original_service_without_claiming_deployment():
    docker = FakeDocker(fault="rename")
    state = execute(docker)
    assert state["result"] == "failed" and state["service_healthy"]
    assert docker.containers["test-api"]["State"]["Running"]


def test_backup_cleanup_failure_is_explicit():
    state = execute(FakeDocker(fault="cleanup"))
    assert state["result"] == "deployed" and state["cleanup_required"]


def test_post_readiness_interruption_keeps_healthy_new_service():
    docker = FakeDocker(fault="cleanup_io")
    state = execute(docker)
    assert state["result"] == "deployed" and state["cleanup_required"]
    assert docker.container("test-api")["Id"] == "new-container"


@pytest.mark.parametrize("user", ["", "0", "root", "0:0", "00:00"])
def test_root_runtime_is_rejected_before_stopping_old_service(user):
    docker = FakeDocker()
    docker.info["Config"]["User"] = user
    assert execute(docker)["result"] == "failed"
    assert not any(call[0] == "stop" for call in docker.calls)


def test_legacy_container_without_labels_can_be_restored():
    docker = FakeDocker(fault="rename")
    docker.containers["test-api"]["Config"]["Labels"] = None
    state = execute(docker)
    assert state["result"] == "failed" and state["service_healthy"]
    assert docker.container("test-api")["State"]["Running"]


def monitored_old(docker, volume="production-spool"):
    old = docker.containers["test-api"]
    old["Config"]["Cmd"] = ["python", "flight_app.py", "--monitor-db", "/spool/events.sqlite3"]
    old["Mounts"] = [{"Type": "volume", "Name": volume, "Destination": "/spool", "RW": True}]
    return docker.container("test-api")


def test_monitoring_release_preserves_the_initialized_spool_and_mounts_token_read_only(tmp_path):
    docker = FakeDocker()
    token_file = tmp_path / "read_token"
    token_value = "synthetic-token-" + "x" * 32
    token_file.write_text(token_value, encoding="utf-8")
    state = execute(docker, monitor_volume="production-spool", monitor_read_token_file=str(token_file))
    assert state["result"] == "deployed" and state["monitoring_requested"]
    current = docker.container("test-api")
    assert current["Mounts"] == [
        {"Type": "volume", "Name": "production-spool", "Destination": "/spool", "RW": True},
        {"Type": "bind", "Name": str(token_file), "Destination": "/run/secrets/read_token", "RW": False}]
    command = current["Config"]["Cmd"]
    assert command[command.index("--monitor-db") + 1] == "/spool/events.sqlite3"
    assert command[command.index("--monitor-read-token-file") + 1] == "/run/secrets/read_token"
    assert token_value not in json.dumps(state) and token_value not in str(docker.calls)
    assert any(call[:2] == ("volume", "inspect") for call in docker.calls)
    assert not any(call[:2] in (("volume", "create"), ("volume", "rm")) for call in docker.calls)


def test_first_monitored_deployment_uses_the_initialized_spool(monkeypatch):
    docker = FakeDocker(old=False)
    probed = []

    def readiness(_base, _wait, expected=None):
        assert docker.container("test-api")["Id"] == "new-container"
        probed.append(expected)

    monkeypatch.setattr("scripts.deployment.rollout._check_monitoring_ready", readiness)
    state = rollout(IMAGE, SHA, MODEL, "test-api", docker=docker, monitor_volume="production-spool")
    assert state["result"] == "deployed" and state["service_healthy"]
    assert state["previous_container"] == ""
    assert probed == ["f" * 64]
    assert not any(call[0] in {"stop", "rename"} for call in docker.calls)


@pytest.mark.parametrize("fault", ["missing_volume", "monitor_preflight"])
def test_monitoring_preflight_failure_never_stops_existing_service(fault):
    docker = FakeDocker(fault=fault)
    original = monitored_old(docker)
    state = execute(docker, monitor_volume="production-spool")
    assert state["result"] == "failed" and docker.container("test-api") == original
    assert not any(call[0] in {"stop", "rename"} for call in docker.calls)


@pytest.mark.parametrize("fault", [None, "start_new", "mount_missing", "monitor_not_enabled"])
def test_monitoring_failed_release_recovers_same_spool_and_exact_previous_service(fault):
    docker = FakeDocker(fault=fault)
    original = monitored_old(docker)
    state = execute(docker, fail_new=True, monitor_volume="production-spool")
    assert state["result"] == "rolled_back" and state["service_healthy"]
    assert docker.container("test-api") == original
    assert not any(call[:2] == ("volume", "rm") for call in docker.calls)


def test_actual_mount_or_command_mismatch_triggers_recovery_even_when_http_is_healthy():
    for fault in ("mount_missing", "monitor_not_enabled"):
        docker = FakeDocker(fault=fault)
        original = monitored_old(docker)
        state = execute(docker, monitor_volume="production-spool")
        assert state["result"] == "rolled_back" and docker.container("test-api") == original


@pytest.mark.parametrize("incoming", [None, "different-spool"])
def test_existing_spool_cannot_be_silently_disabled_or_replaced(incoming):
    docker = FakeDocker()
    original = monitored_old(docker)
    state = execute(docker, monitor_volume=incoming)
    assert state["result"] == "failed" and docker.container("test-api") == original
    assert not any(call[0] == "stop" for call in docker.calls)


@pytest.mark.parametrize("volume", ["", "-option", "/host/path", "has space", "a,b", "a\nb", "x" * 129])
def test_invalid_volume_name_is_rejected_without_docker_mutation(volume):
    docker = FakeDocker()
    with pytest.raises(ValueError, match="monitoring volume"):
        execute(docker, monitor_volume=volume)
    assert docker.calls == []


def test_read_token_requires_an_explicit_spool(tmp_path):
    token_file = tmp_path / "read_token"
    token_file.write_text("synthetic-token-" + "x" * 32, encoding="utf-8")
    docker = FakeDocker()
    with pytest.raises(ValueError, match="requires a monitoring volume"):
        execute(docker, monitor_read_token_file=str(token_file))
    assert docker.calls == []


@pytest.mark.parametrize("filename", ["read,token", "read\ntoken"])
def test_token_mount_options_cannot_be_injected_through_a_path(tmp_path, filename):
    docker = FakeDocker()
    with pytest.raises(ValueError, match="token file path"):
        execute(docker, monitor_volume="production-spool", monitor_read_token_file=str(tmp_path / filename))
    assert docker.calls == []


@pytest.mark.parametrize("source", ["relative", "missing", "directory"])
def test_token_bind_source_must_already_be_an_absolute_regular_file(tmp_path, source):
    value = {"relative": "read_token", "missing": str(tmp_path / "missing"), "directory": str(tmp_path)}[source]
    docker = FakeDocker()
    with pytest.raises(ValueError, match="absolute regular file"):
        execute(docker, monitor_volume="production-spool", monitor_read_token_file=value)
    assert docker.calls == []


def test_monitored_readiness_only_reads_health_and_checks_expected_configuration(monkeypatch):
    calls = []
    config = "f" * 64
    def request(base, path, **kwargs):
        calls.append((base, path, kwargs))
        return {"ready": True, "monitoring_ready": True, "config_sha256": config}
    monkeypatch.setattr("scripts.deployment.rollout.request_json", request)
    assert _check_monitoring_ready("http://127.0.0.1:8000", 0, config) == config
    assert len(calls) == 1 and calls[0][1] == "/health" and "payload" not in calls[0][2]


@pytest.mark.parametrize("health", [
    {"ready": True, "config_sha256": "f" * 64},
    {"ready": True, "monitoring_ready": False, "config_sha256": "f" * 64},
    {"ready": True, "monitoring_ready": True, "config_sha256": "e" * 64},
    {"ready": True, "monitoring_ready": True, "config_sha256": "invalid"},
])
def test_monitoring_or_configuration_mismatch_fails_readiness(monkeypatch, health):
    monkeypatch.setattr("scripts.deployment.rollout.request_json", lambda *args, **kwargs: health)
    with pytest.raises(AssertionError, match="did not become ready"):
        _check_monitoring_ready("http://127.0.0.1:8000", 0, "f" * 64)
