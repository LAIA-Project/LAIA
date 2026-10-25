import copy
import subprocess

import pytest

from scripts.rollout import rollout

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
            if "--entrypoint" in args:
                return ("0" * 64 if self.fault == "checksum" else MODEL) + " model_data/model.pkl"
            name = args[args.index("--name") + 1]
            token = args[args.index("--label") + 1].split("=", 1)[1]
            self.containers[name] = {"Id": "new-container", "Image": IMAGE_ID,
                "Config": {"Image": args[-1], "Labels": {"laia.deployment-token": token}}, "State": {"Running": True}}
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
        return ""


def execute(docker, fail_new=False, fail_old=False):
    def probe():
        old = docker.containers["test-api"]["Id"] == "old-container"
        if (old and fail_old) or (not old and fail_new):
            raise AssertionError("Injected HTTP failure")
    return rollout(IMAGE, SHA, MODEL, "test-api", docker=docker, probe=probe)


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
