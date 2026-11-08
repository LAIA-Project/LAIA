"""Opt-in real Docker exercise; faults stop only uniquely named test containers."""
import os
import json
import socket
import uuid

import pytest

from scripts.deployment.rollout import Docker, _check_monitoring_ready, rollout
from scripts.deployment.smoke_api import SAMPLES, check_service, request_json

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


def test_monitored_release_and_rollback_preserve_spool_without_recording_synthetic_smoke(tmp_path):
    docker = Docker()
    name = "laia-rollout-monitor-test-" + uuid.uuid4().hex[:12]
    volume = name + "-spool"
    with socket.socket() as port_socket:
        port_socket.bind(("127.0.0.1", 0))
        port = port_socket.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    token = tmp_path / "read_token"
    token.write_text("isolated-test-read-token-" + "x" * 32, encoding="utf-8")
    info = docker.image(IMAGE)
    image = info["Id"]
    source = info["Config"]["Labels"]["org.opencontainers.image.revision"]
    user = info["Config"]["User"].split(":")
    uid, gid = int(user[0]), int(user[-1])
    model = docker.call("run", "--rm", "--name", name + "-hash", "--entrypoint", "sha256sum",
                        image, "model_data/model.pkl").split()[0]
    options = {"name": name, "port": port, "docker": docker, "bind_address": "127.0.0.1",
               "monitor_volume": volume, "monitor_read_token_file": str(token)}
    try:
        docker.call("volume", "create", volume)
        initialize = ("import os;from pathlib import Path;from laia_flights.monitoring.store import MonitoringStore;"
                      "MonitoringStore('/spool/events.sqlite3');Path('/spool/preserve.txt').write_text('durable');"
                      f"[os.chown(path,{uid},{gid}) for path in Path('/spool').iterdir()];"
                      f"os.chown('/spool',{uid},{gid})")
        docker.call("run", "--rm", "--name", name + "-initialize", "--user", "0:0", "--network", "none",
                    "--mount", f"type=volume,src={volume},dst=/spool", "--entrypoint", "python",
                    image, "-c", initialize)

        first = rollout(image, source, model, **options)
        assert first["result"] == "deployed", first
        counts_code = ("import json,sqlite3;from pathlib import Path;"
                       "c=sqlite3.connect('file:/spool/events.sqlite3?mode=ro',uri=True);"
                       "print(json.dumps({'requests':c.execute('SELECT count(*) FROM requests').fetchone()[0],"
                       "'predictions':c.execute('SELECT count(*) FROM predictions').fetchone()[0],"
                       "'sentinel':Path('/spool/preserve.txt').read_text()}))")
        def counts():
            return json.loads(docker.call("exec", name, "python", "-c", counts_code))

        # Candidate smoke runs without monitoring. The real monitored endpoint
        # receives GET readiness requests only, so its ledger starts empty.
        assert counts() == {"requests": 0, "predictions": 0, "sentinel": "durable"}
        request_json(base, "/classify", {"instances": [{**SAMPLES[0], "OP_CARRIER_FL_NUM": "123"}]})
        assert counts()["predictions"] == 1
        first_id = docker.container(name)["Id"]

        second = rollout(image, source, model, **options)
        assert second["result"] == "deployed", second
        assert docker.container(name)["Id"] != first_id
        assert counts() == {"requests": 1, "predictions": 1, "sentinel": "durable"}
        previous = docker.container(name)

        def fail_candidate():
            if docker.container(name)["Id"] != previous["Id"]:
                raise AssertionError("Injected candidate failure")
            _check_monitoring_ready(base, 20)

        recovered = rollout(image, source, model, probe=fail_candidate, **options)
        assert recovered["result"] == "rolled_back" and recovered["service_healthy"], recovered
        current = docker.container(name)
        assert current["Id"] == previous["Id"]

        def mounts(container):
            # Docker inspect does not guarantee the order of "Mounts"; compare by destination.
            return sorted(container["Mounts"], key=lambda mount: mount["Destination"])

        assert mounts(current) == mounts(previous)
        assert counts() == {"requests": 1, "predictions": 1, "sentinel": "durable"}
    finally:
        names = docker.call("container", "ls", "--all", "--filter", "name=^/" + name, "--format", "{{.Names}}")
        for found in names.splitlines():
            assert found == name or found.startswith(name + "-")
            docker.call("rm", "-f", found)
        docker.call("volume", "rm", volume)
