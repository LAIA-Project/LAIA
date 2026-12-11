"""Verify an explicitly trusted local candidate before deserializing it."""
import hashlib
import importlib.metadata
from io import BytesIO
import json
from pathlib import Path
import platform
import re

from laia_flights.features import fingerprint, validate_config
from laia_flights.training.hierarchical_research import _source_tree_hash
from laia_operational.provenance import operational_source_hash


def _read(directory, name, expected):
    path = directory / name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular candidate file: {name}")
    data = path.read_bytes()
    if not isinstance(expected, str) or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Candidate checksum mismatch: {name}")
    return data


def load_candidate(directory, *, trusted_report_sha256):
    """Load only bytes bound to an independently trusted report checksum.

    The checksum must come from a trusted source; candidate directories and
    joblib files alone cannot establish that the model is safe to deserialize.
    """
    directory = Path(directory)
    if (directory.is_symlink() or not directory.is_dir()
            or not isinstance(trusted_report_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", trusted_report_sha256) is None):
        raise ValueError("A candidate directory and trusted report SHA-256 are required")
    report = json.loads(_read(directory, "report.json", trusted_report_sha256))
    if report["scope"] != "local_operational_candidate_not_released":
        raise ValueError("Expected an operational candidate report")
    runtime = {"python": platform.python_version()}
    runtime.update({name: importlib.metadata.version(name) for name in
                    ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")})
    if runtime != report["runtime"]:
        raise ValueError("Runtime differs from candidate training")
    if (_source_tree_hash() != report["research_source_sha256"]
            or operational_source_hash() != report["operational_source_sha256"]):
        raise ValueError("Source differs from candidate training")
    config = json.loads(_read(directory, "feature_config.json", report["feature_config_file_sha256"]))
    validate_config(config)
    if fingerprint(config) != report["feature_config_sha256"]:
        raise ValueError("Candidate feature configuration differs from its report")
    timezone_hash = report["airport_timezone_sha256"]
    if not isinstance(timezone_hash, str) or re.fullmatch(r"[0-9a-f]{64}", timezone_hash) is None:
        raise ValueError("Candidate must identify its airport timezone mapping")
    model_data = _read(directory, "cascade.joblib", report["model_sha256"])
    import joblib
    predictor = joblib.load(BytesIO(model_data))
    if not callable(getattr(predictor, "predict", None)):
        raise ValueError("Candidate does not contain a predictor")
    return predictor, config, report
