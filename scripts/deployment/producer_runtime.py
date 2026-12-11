"""Prepare the separately provisioned production shipper without replacing the API."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from urllib.parse import urlsplit

from scripts.deployment.release import emit


VOLUME = "laia-production-spool"
READ_TOKEN = "/etc/laia/secrets/read_token"
INGEST_TOKEN = "/etc/laia/secrets/ingest_token"
CA_FILE = "/etc/laia/tls/monitor-ca.crt"


def validate_configuration(config):
    """Admit only the installed, isolated shipper and the API's shared spool."""
    try:
        services = config["services"]
        shipper, initializer = services["shipper"], services["spool-init"]
        volume = config["volumes"]["producer-spool"]
        image = shipper["image"]
        command = shipper["command"]
        if not isinstance(command, list) or not all(isinstance(arg, str) for arg in command):
            raise TypeError
        target = command[command.index("--target") + 1]
        secrets = config["secrets"]
        read_token = secrets["read_token"]["file"]
        ingest_token = secrets["ingest_token"]["file"]
    except (KeyError, IndexError, TypeError, ValueError):
        raise ValueError("Incomplete production monitoring configuration") from None
    if not all(isinstance(value, dict) for value in (shipper, initializer, volume)):
        raise ValueError("Incomplete production monitoring configuration")
    if set(services) != {"spool-init", "shipper"}:
        raise ValueError("Production forwarding must not manage an API container")
    if volume.get("external") is not True or volume.get("name") != VOLUME:
        raise ValueError("Production monitoring requires its fixed external spool volume")
    if (not isinstance(image, str)
            or not re.fullmatch(r"(?:[a-z0-9][a-z0-9._:/-]*@)?sha256:[0-9a-f]{64}", image)
            or initializer.get("image") != image):
        raise ValueError("Production monitoring requires one installed immutable image")
    if read_token != READ_TOKEN or ingest_token != INGEST_TOKEN:
        raise ValueError("Production monitoring requires the provisioned credential file paths")
    if (not isinstance(target, str) or any(char.isspace() or ord(char) < 33 or ord(char) == 127
                                         for char in target) or "\\" in target):
        raise ValueError("Production monitoring requires an authenticated HTTPS route")
    try:
        url = urlsplit(target)
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or url.password is not None or "?" in target or "#" in target
                or (url.port is not None and not 1 <= url.port <= 65535)):
            raise ValueError
    except ValueError:
        raise ValueError("Production monitoring requires an authenticated HTTPS route") from None
    if "--allow-http" in command or "--ca-file" not in command:
        raise ValueError("Production forwarding must validate its HTTPS certificate")
    ca_index = command.index("--ca-file") + 1
    if ca_index >= len(command) or command[ca_index] != "/run/certs/monitor-ca.crt":
        raise ValueError("Production forwarding requires its provisioned CA mount")
    for service in (shipper, initializer):
        mounts = service.get("volumes", [])
        if not isinstance(mounts, list) or not all(isinstance(mount, dict) for mount in mounts):
            raise ValueError("Invalid production monitoring mounts")
        spool = [mount for mount in mounts if mount.get("target") == "/spool"]
        ca = [mount for mount in mounts if mount.get("target") == "/run/certs/monitor-ca.crt"]
        if (len(spool) != 1 or spool[0].get("type") != "volume"
                or spool[0].get("source") != "producer-spool" or spool[0].get("read_only", False)):
            raise ValueError("Production forwarding must share the API's writable spool")
        if (len(ca) != 1 or ca[0].get("type") != "bind" or ca[0].get("source") != CA_FILE
                or ca[0].get("read_only") is not True):
            raise ValueError("Production forwarding requires its read-only provisioned CA")
    return {"image": image, "volume": VOLUME, "read_token_file": READ_TOKEN, "target": target}


class ProducerRuntime:
    """Keep Compose output private: configuration/errors may contain credentials."""

    def __init__(self, environment, compose):
        environment, compose = map(Path, (environment, compose))
        if environment.is_symlink() or not environment.is_file() or not compose.is_file():
            raise ValueError("Expected installed production environment and Compose files")
        if os.name == "posix" and stat.S_IMODE(environment.stat().st_mode) & 0o022:
            raise ValueError("Production environment must not be group/world writable")
        self.command = ["docker", "compose", "--project-name", "laia-producer",
                        "--env-file", str(environment), "-f", str(compose)]

    def call(self, *arguments, timeout=120):
        try:
            result = subprocess.run([*self.command, *arguments], capture_output=True,
                                    text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            raise RuntimeError("Production monitoring command could not complete") from None
        if result.returncode:
            if "Monitoring database requires reinitialization" in result.stderr:
                raise RuntimeError("Monitoring spool requires reinitialization before deployment")
            raise RuntimeError("Production monitoring command failed; inspect it privately")
        return result.stdout

    def configuration(self):
        try:
            config = json.loads(self.call("config", "--format", "json"))
        except (TypeError, ValueError):
            raise ValueError("Invalid resolved production monitoring configuration") from None
        return validate_configuration(config)

    def status(self):
        try:
            value = json.loads(self.call("exec", "-T", "shipper", "python", "-m",
                                         "scripts.monitoring.monitoring", "status", "--db", "/spool/events.sqlite3"))
        except (TypeError, ValueError):
            raise ValueError("Invalid production delivery status") from None
        if (not isinstance(value, dict)
                or any(type(value.get(key)) is not int or value[key] < 0
                       for key in ("checkpoint", "last_sequence", "pending_count"))
                or value["checkpoint"] > value["last_sequence"]):
            raise ValueError("Invalid production delivery status")
        return {key: value[key] for key in ("checkpoint", "last_sequence", "pending_count")}

    def prepare(self):
        configuration = self.configuration()
        # Provisioning can initialize an empty spool. Existing stores are checked in place.
        self.call("run", "--rm", "--no-deps", "-T", "spool-init")
        self.call("up", "-d", "--no-deps", "--no-build", "--wait", "--wait-timeout", "45", "shipper")
        return configuration, self.status()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "verify"))
    parser.add_argument("--env-file", type=Path, default=Path("/etc/laia/config/producer.env"))
    parser.add_argument("--compose-file", type=Path,
                        default=Path("deploy/monitoring/compose.shipper.yaml"))
    parser.add_argument("--github-env", type=Path)
    args = parser.parse_args(argv)
    try:
        runtime = ProducerRuntime(args.env_file, args.compose_file)
        if args.command == "prepare":
            configuration, status = runtime.prepare()
        else:
            configuration, status = runtime.configuration(), runtime.status()
        if args.github_env:
            emit(args.github_env, {"PRODUCER_MONITOR_VOLUME": configuration["volume"],
                                   "PRODUCER_MONITOR_READ_TOKEN_FILE": configuration["read_token_file"],
                                   "PRODUCER_MONITOR_TARGET": configuration["target"]})
    except (ValueError, RuntimeError, OSError) as exc:
        # All surfaced diagnostics above are fixed strings, not Docker output,
        # resolved configuration, credential contents or the receiver response.
        if isinstance(exc, OSError):
            print("Production monitoring filesystem operation failed")
        else:
            print(str(exc))
        return 1
    print(json.dumps({"monitoring_image": configuration["image"],
                      "spool_volume": configuration["volume"], "delivery": status}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
