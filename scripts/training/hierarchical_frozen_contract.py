"""Verify research-only hierarchical artifacts without refitting them."""
import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import re


_SEEDS = range(42, 47)
_MODELS = {f"hierarchical-seed-{seed}.joblib" for seed in _SEEDS}
_FILES = _MODELS | {"feature_config.json", "report.json"}


def validate_manifest(manifest):
    if manifest.get("scope") != "offline_research_only" or manifest.get("release_permitted") is not False:
        raise ValueError("Frozen hierarchical artifacts must remain research-only")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or set(artifacts) != _FILES:
        raise ValueError("Expected five hierarchical models and their provenance")
    hashes = [manifest.get("source_tree_sha256"), *artifacts.values()]
    if any(not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None for value in hashes):
        raise ValueError("Expected SHA-256 artifact and source hashes")
    probabilities = manifest.get("smoke_probabilities")
    if not isinstance(probabilities, dict) or set(probabilities) != {str(seed) for seed in _SEEDS}:
        raise ValueError("Expected smoke probabilities for all five seeds")
    for values in probabilities.values():
        if (not isinstance(values, list) or len(values) != 3
                or any(type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1
                       for value in values)
                or not math.isclose(sum(values), 1.0, abs_tol=1e-8)):
            raise ValueError("Invalid expected probability distribution")
    if not isinstance(manifest.get("smoke_input"), dict) or len(manifest["smoke_input"]) != 30:
        raise ValueError("Expected the 30-feature synthetic smoke input")
    runtime = manifest.get("runtime")
    packages = {"python", "numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost"}
    if not isinstance(runtime, dict) or set(runtime) != packages or any(
        not isinstance(value, str) or not value for value in runtime.values()
    ):
        raise ValueError("Expected the recorded training runtime")


def verify_artifacts(manifest, directory):
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Artifact directory must be a non-symlink directory")
    if {path.name for path in directory.iterdir()} != _FILES:
        raise ValueError("Artifact directory does not match the manifest")
    for name, expected in manifest["artifacts"].items():
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing regular artifact: {name}")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"Artifact checksum mismatch: {name}")
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    if (report["scope"] != manifest["scope"] or report["release_permitted"] is not False
            or report["source_tree_sha256"] != manifest["source_tree_sha256"]
            or report["runtime"] != manifest["runtime"]
            or set(report["logical_feature_names"]) != set(manifest["smoke_input"])):
        raise ValueError("Artifact provenance differs from the frozen manifest")
    for seed in _SEEDS:
        name = f"hierarchical-seed-{seed}.joblib"
        if report["seeds"][str(seed)]["artifacts_sha256"]["hierarchical"] != manifest["artifacts"][name]:
            raise ValueError(f"Model hash differs from the original report: {name}")


def smoke_test(manifest, directory):
    from laia_flights.training.hierarchical_research import _source_tree_hash

    actual_runtime = {"python": platform.python_version()}
    actual_runtime.update({name: importlib.metadata.version(name) for name in manifest["runtime"] if name != "python"})
    if actual_runtime != manifest["runtime"]:
        raise ValueError("Smoke-test runtime differs from the recorded training runtime")
    if _source_tree_hash() != manifest["source_tree_sha256"]:
        raise ValueError("Smoke-test source differs from the recorded training source")
    import joblib
    import numpy as np

    for seed in _SEEDS:
        predictor = joblib.load(directory / f"hierarchical-seed-{seed}.joblib")
        probabilities = predictor.predict_proba([manifest["smoke_input"]])
        if probabilities.shape != (1, 3) or not np.allclose(
            probabilities[0], manifest["smoke_probabilities"][str(seed)], rtol=0, atol=1e-7
        ):
            raise ValueError(f"Prediction differs from the frozen seed {seed} reference")
        if predictor.predict([manifest["smoke_input"]]).tolist() != ["on_time"]:
            raise ValueError(f"Decision differs from the frozen seed {seed} reference")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("configs/hierarchical-research/manifest.json"))
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--smoke", action="store_true", help="Load only trusted, checksum-verified artifacts")
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    validate_manifest(manifest)
    if args.smoke and args.artifacts is None:
        parser.error("--smoke requires --artifacts")
    if args.artifacts is not None:
        verify_artifacts(manifest, args.artifacts)
    if args.smoke:
        smoke_test(manifest, args.artifacts)
    print("Hierarchical research contract verified")


if __name__ == "__main__":
    main()
