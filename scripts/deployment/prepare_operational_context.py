"""Create a minimal operational image context; the candidate stays outside the image."""
import argparse
from pathlib import Path
import shutil

from scripts.deployment.prepare_build_context import ROOT, RUNTIME_PACKAGES


def prepare_context(destination, source=ROOT):
    destination, source = map(Path, (destination, source))
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
        raise ValueError("Context must be a new path in an existing directory")
    files = {
        "Dockerfile": source / "deploy/operational/Dockerfile",
        "requirements.txt": source / "requirements.txt",
        "requirements-operational.txt": source / "requirements-operational.txt",
        "operational_wsgi.py": source / "scripts/deployment/operational_wsgi.py",
        "scripts/__init__.py": source / "scripts/__init__.py",
        "scripts/deployment/__init__.py": source / "scripts/deployment/__init__.py",
        "scripts/deployment/release.py": source / "scripts/deployment/release.py",
        "scripts/deployment/operational_seed.py": source / "scripts/deployment/operational_seed.py",
        "scripts/monitoring/__init__.py": source / "scripts/monitoring/__init__.py",
        "scripts/monitoring/monitoring.py": source / "scripts/monitoring/monitoring.py",
        "configs/flight_features.json": source / "configs/flight_features.json",
    }
    for package in RUNTIME_PACKAGES:
        paths = sorted((source / package).rglob("*.py"))
        if not paths:
            raise ValueError(f"Missing operational runtime package: {package}")
        for path in paths:
            if "__pycache__" not in path.parts:
                files[path.relative_to(source).as_posix()] = path
    if any(path.is_symlink() or not path.is_file() for path in files.values()):
        raise ValueError("Operational context inputs must be regular files")
    destination.mkdir()
    for name, path in files.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(prepare_context(args.output))
