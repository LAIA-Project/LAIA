"""Create and remove only marked, job-owned children of RUNNER_TEMP."""
import argparse
import os
from pathlib import Path
import shutil
import re
import subprocess
import tempfile

KINDS = ("training", "staging", "deployment")
MARKER = ".laia-workspace"


def create(root, kind):
    if kind not in KINDS:
        raise ValueError("Unknown workspace kind")
    root = Path(root).resolve(strict=True)
    path = Path(tempfile.mkdtemp(prefix=f"laia-{kind}.", dir=root))
    try:
        (path / MARKER).write_text(kind, encoding="ascii")
    except BaseException:
        shutil.rmtree(path)
        raise
    return path


def cleanup(root, path, kind):
    root, path = Path(root).resolve(strict=True), Path(path)
    if kind not in KINDS or path.is_symlink():
        raise ValueError("Refusing an unknown or symlinked workspace")
    if path.resolve().parent != root or not path.name.startswith(f"laia-{kind}."):
        raise ValueError("Workspace must be a direct child of the declared temporary root")
    if not path.exists():
        return
    marker = path / MARKER
    if marker.is_symlink() or not marker.is_file() or marker.read_text(encoding="ascii") != kind:
        raise ValueError("Refusing an unmarked workspace")
    if hasattr(os, "getuid") and path.stat().st_uid != os.getuid():
        raise ValueError("Workspace belongs to another user")
    shutil.rmtree(path)


def cleanup_container(name, job):
    if not re.fullmatch(r"(?:training|staging|staging-model|staging-registry)-[1-9][0-9]*-[1-9][0-9]*", name):
        raise ValueError("Unknown temporary container name")
    if not re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", job):
        raise ValueError("Invalid job identity")
    found = subprocess.run(["docker", "container", "ls", "--all", "--filter", "name=^/" + name + "$",
                            "--format", "{{.Names}}"], check=True, capture_output=True, text=True, timeout=20).stdout.strip()
    if not found:
        return
    if found != name:
        raise ValueError("Ambiguous temporary container")
    label = subprocess.run(["docker", "container", "inspect", "--format", '{{index .Config.Labels "laia.job"}}', name],
                           check=True, capture_output=True, text=True, timeout=20).stdout.strip()
    if label != job:
        raise ValueError("Temporary container belongs to another job")
    subprocess.run(["docker", "rm", "-f", name], check=True, timeout=30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "cleanup", "cleanup-container"))
    parser.add_argument("--root")
    parser.add_argument("--kind", choices=KINDS)
    parser.add_argument("--path")
    parser.add_argument("--name")
    parser.add_argument("--job")
    args = parser.parse_args()
    if args.operation == "cleanup-container":
        cleanup_container(args.name, args.job)
    elif not args.root or not args.kind:
        parser.error("Workspace operations require --root and --kind")
    elif args.operation == "create":
        print(create(args.root, args.kind))
    elif args.path:
        cleanup(args.root, args.path, args.kind)
    else:
        parser.error("cleanup requires --path")
