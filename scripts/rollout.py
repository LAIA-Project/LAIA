"""Deploy a verified image; preserve the old container until readiness is proven."""
import argparse
import ipaddress
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import uuid

if __package__:
    from .release import emit, require
    from .smoke_api import check_service
else:
    from release import emit, require
    from smoke_api import check_service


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


def rollout(image, source_sha, model_sha, name="flight-api", port=8000,
            wait_seconds=60, docker=None, probe=None, bind_address="0.0.0.0"):
    require(image, r"(?:ghcr\.io/[a-z0-9_./-]+@sha256:|sha256:)[0-9a-f]{64}", "image digest")
    require(source_sha, r"[0-9a-f]{40}", "source SHA")
    require(model_sha, r"[0-9a-f]{64}", "model checksum")
    require(name, r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", "container name")
    if not 1 <= port <= 65535 or wait_seconds <= 0:
        raise ValueError("Invalid serving port or readiness timeout")
    if not isinstance(ipaddress.ip_address(bind_address), ipaddress.IPv4Address):
        raise ValueError("An IPv4 serving bind address is required")
    docker = docker or Docker()
    probe = probe or (lambda: check_service(f"http://127.0.0.1:{port}", wait_seconds))
    token = uuid.uuid4().hex[:12]
    backup, model_check = name + "-previous-" + token, name + "-model-" + token
    state = {"result": "failed", "previous_image": "", "previous_container": "",
             "image": image, "service_healthy": False}
    old = None
    backed_up = False
    mutated = False

    def healthy(expected_image, expected_id=None):
        current = docker.container(name)
        if (current is None or not current["State"]["Running"]
                or current["Config"]["Image"] != expected_image
                or (expected_id is not None and current["Id"] != expected_id)):
            raise RuntimeError("Running container identity mismatch")
        probe()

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
            state["previous_image"] = old["Image"]
            mutated = True
            docker.call("stop", "--time", "10", name)
            docker.call("rename", name, backup)
            backed_up = True
            state["previous_container"] = backup
        docker.call("run", "-d", "--name", name, "--label", "laia.deployment-token=" + token,
                    "--restart", "unless-stopped", "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                    "-p", f"{bind_address}:{port}:8000", info["Id"])
        healthy(info["Id"])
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
    parser.add_argument("--output", required=True)
    parser.add_argument("--github-output")
    args = parser.parse_args()
    def interrupted(_signum, _frame):
        raise InterruptedError("Deployment interrupted")
    previous_handler = signal.signal(signal.SIGTERM, interrupted)
    try:
        state = rollout(args.image, args.source_sha, args.model_sha, args.name, args.port, args.wait_seconds,
                        bind_address=args.bind_address)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
    Path(args.output).write_text(json.dumps(state, sort_keys=True) + "\n", encoding="utf-8")
    if args.github_output:
        emit(args.github_output, {key: state[key] for key in ("result", "previous_image", "previous_container")})
    print(json.dumps(state, sort_keys=True))
    return 0 if state["result"] == "deployed" and not state.get("cleanup_required") else 1


if __name__ == "__main__":
    sys.exit(main())
