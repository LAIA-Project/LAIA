"""Opt-in real Docker exercise; faults stop only uniquely named test containers."""
import os
import socket
import uuid

import pytest

from scripts.rollout import Docker, rollout
from scripts.smoke_api import check_service

IMAGE = os.environ.get("LAIA_ROLLOUT_TEST_IMAGE")
pytestmark = pytest.mark.skipif(not IMAGE, reason="Set LAIA_ROLLOUT_TEST_IMAGE to a fresh fixture image")


@pytest.mark.parametrize("scenario", ["success", "rollback", "rollback_failed"])
def test_real_container_replacement_and_recovery(scenario):
    docker = Docker()
    name = "laia-rollout-test-" + uuid.uuid4().hex[:12]
    with socket.socket() as port_socket:
        port_socket.bind(("127.0.0.1", 0))
        port = port_socket.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    try:
        info = docker.image(IMAGE)
        sha = info["Config"]["Labels"]["org.opencontainers.image.revision"]
        model = docker.call("run", "--rm", "--name", name + "-hash", "--entrypoint", "sha256sum",
                            info["Id"], "model_data/model.pkl").split()[0]
        docker.call("run", "-d", "--name", name, "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                    "-e", "LAIA_TEST_PRESERVE=fixture", "-p", f"127.0.0.1:{port}:8000",
                    # Exercise a real cold start longer than the fault-probe deadline.
                    "--entrypoint", "sh", info["Id"], "-c", "sleep 3; exec python flight_app.py --model model_data/model.pkl --host 0.0.0.0 --port 8000")
        check_service(url, wait_seconds=20)
        old = docker.container(name)

        def probe():
            current = docker.container(name)
            injected_failure = scenario != "success" and (current["Id"] != old["Id"] or scenario == "rollback_failed")
            if injected_failure:
                # Real stopped-container/HTTP failure, never a production service.
                docker.call("stop", "--time", "1", name)
            # A restored healthy process needs the same startup budget as the initial
            # service. Only deliberately stopped containers use the short deadline.
            check_service(url, wait_seconds=1 if injected_failure else 20)

        result = rollout(info["Id"], sha, model, name=name, port=port, docker=docker,
                         probe=probe, bind_address="127.0.0.1")
        expected = {"success": "deployed", "rollback": "rolled_back", "rollback_failed": "rollback_failed"}
        assert result["result"] == expected[scenario], result
        current = docker.container(name)
        if scenario == "success":
            assert current["Id"] != old["Id"] and current["HostConfig"]["ReadonlyRootfs"]
        else:
            assert current["Id"] == old["Id"]
            assert current["Config"]["Env"] == old["Config"]["Env"]
            assert current["HostConfig"]["PortBindings"] == old["HostConfig"]["PortBindings"]
            assert result["service_healthy"] is (scenario == "rollback")
        assert docker.call("container", "ls", "--all", "--filter", "name=^/" + name + "-previous-",
                           "--format", "{{.Names}}") == ""
    finally:
        names = docker.call("container", "ls", "--all", "--filter", "name=^/" + name, "--format", "{{.Names}}")
        for found in names.splitlines():
            assert found == name or found.startswith(name + "-")
            docker.call("rm", "-f", found)
