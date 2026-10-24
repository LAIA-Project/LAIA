"""Read-only Runner tool, Docker and storage checks; never install or prune."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

TOOLS = ("docker", "jq", "python3", "git", "curl", "sha256sum", "install", "mktemp")


def check_storage(path, min_bytes, min_inodes, writable=True):
    path = Path(path).resolve(strict=True)
    if not path.is_dir() or (writable and not os.access(path, os.W_OK | os.X_OK)):
        raise ValueError(f"Directory is not writable/searchable: {path}")
    free = shutil.disk_usage(path).free
    inodes = os.statvfs(path).f_favail if hasattr(os, "statvfs") else None
    if free < min_bytes or (inodes is not None and inodes < min_inodes):
        raise ValueError(f"Insufficient free space or inodes: {path}")
    return {"path": str(path), "free_bytes": free, "free_inodes": inodes}


def preflight(release_root, temp_root, min_bytes=2 * 1024**3, min_inodes=10000):
    tools = {name: shutil.which(name) for name in TOOLS}
    missing = [name for name, path in tools.items() if path is None]
    if missing:
        raise ValueError("Missing Runner tools: " + ", ".join(missing))
    template = '{"root":{{json .DockerRootDir}},"cpus":{{.NCPU}},"memory":{{.MemTotal}},"version":{{json .ServerVersion}}}'
    response = subprocess.run(["docker", "info", "--format", template], check=True,
                              capture_output=True, text=True, timeout=20)
    docker = json.loads(response.stdout)
    if docker["cpus"] < 1 or docker["memory"] < 1024**3:
        raise ValueError("Docker needs at least one CPU and 1 GiB for the current Iris job")
    storage = [check_storage(release_root, min_bytes, min_inodes),
               check_storage(temp_root, min_bytes, min_inodes),
               check_storage(docker["root"], min_bytes, min_inodes, writable=False)]
    return {"tools": tools, "docker": docker, "storage": storage}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-root", default="/srv/releases")
    parser.add_argument("--temp-root", default=os.environ.get("RUNNER_TEMP"), required="RUNNER_TEMP" not in os.environ)
    parser.add_argument("--min-free-gib", type=float, default=2)
    parser.add_argument("--min-free-inodes", type=int, default=10000)
    args = parser.parse_args()
    if args.min_free_gib < 0 or args.min_free_inodes < 0:
        parser.error("Storage thresholds must be nonnegative")
    print(json.dumps(preflight(args.release_root, args.temp_root,
                               int(args.min_free_gib * 1024**3), args.min_free_inodes)))
