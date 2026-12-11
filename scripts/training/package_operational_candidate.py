"""Prepare a local DVC-ready operational bundle without retraining or publication."""
import argparse
import hashlib
import json
from pathlib import Path

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_operational.candidate import load_candidate


def _verified_bytes(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular input file: {path.name}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Input checksum mismatch: {path.name}")
    return data


def package(candidate, output, timezones, trusted_report_sha256):
    candidate, output, timezones = map(Path, (candidate, output, timezones))
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Bundle output must be a new path in an existing directory")
    _, _, report = load_candidate(candidate, trusted_report_sha256=trusted_report_sha256)
    load_airport_timezones(timezones, expected_sha256=report["airport_timezone_sha256"])
    inputs = {
        "report.json": _verified_bytes(candidate / "report.json", trusted_report_sha256),
        "feature_config.json": _verified_bytes(candidate / "feature_config.json", report["feature_config_file_sha256"]),
        "cascade.joblib": _verified_bytes(candidate / "cascade.joblib", report["model_sha256"]),
        "airport_timezones.csv": _verified_bytes(timezones, report["airport_timezone_sha256"]),
    }
    output.mkdir()
    for name, data in inputs.items():
        (output / name).write_bytes(data)
    metadata = {
        "scope": "local_dvc_ready_candidate_not_released",
        "trusted_report_sha256": trusted_report_sha256,
        "files_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in inputs.items()},
    }
    (output / "bundle.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    return metadata


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--trusted-report-sha256", required=True)
    args = parser.parse_args(argv)
    package(args.candidate, args.output, args.airport_timezones, args.trusted_report_sha256)


if __name__ == "__main__":
    main()
