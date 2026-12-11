"""Run a bounded offline, simulated-BTS hierarchical research comparison."""
import argparse
from datetime import date, datetime
import hashlib
import json
from pathlib import Path

import joblib

from laia_flights.data import iter_csv
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.training.hierarchical_research import run_bts_research


def _sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="+", type=Path, required=True,
                        help="Local development BTS CSV/ZIP files; this does not establish DVC lineage")
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--airport-source-sha256", required=True)
    parser.add_argument("--history-start", type=date.fromisoformat, required=True)
    parser.add_argument("--history-end", type=date.fromisoformat, required=True)
    parser.add_argument("--schedule-publication-at", type=datetime.fromisoformat, required=True,
                        help="Explicit simulated availability time for final BTS schedules")
    parser.add_argument("--boundaries", type=datetime.fromisoformat, nargs=4, required=True,
                        metavar=("TRAIN_END", "CALIBRATION_END", "DECISION_END", "EVALUATION_END"))
    parser.add_argument("--max-source-rows", type=int, required=True)
    parser.add_argument("--target-ids", type=Path,
                        help="Optional newline-separated target flight identities; context still uses all rows")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, required=True,
                        help="New research-only output directory; existing paths are never overwritten")
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink():
        parser.error("Output must be a new path")
    if not args.output.parent.is_dir():
        parser.error("Output parent directory must already exist")
    target_ids = None
    target_hash = None
    if args.target_ids is not None:
        data = args.target_ids.read_bytes()
        target_ids = data.decode("utf-8").splitlines()
        if len(target_ids) != len(set(target_ids)):
            parser.error("Target identity file contains duplicates")
        target_hash = hashlib.sha256(data).hexdigest()

    script_path = Path(__file__).resolve()
    script_hash = _sha(script_path)
    feature_config = load_config(args.features)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
    models, report = run_bts_research(
        iter_csv(args.data), feature_config, zones,
        history_start=args.history_start, history_end=args.history_end,
        schedule_publication_at=args.schedule_publication_at, max_source_rows=args.max_source_rows,
        boundaries=args.boundaries, target_identities=target_ids, seed=args.seed,
    )
    if _sha(script_path) != script_hash:
        raise ValueError("Research entrypoint changed during execution")
    args.output.mkdir()
    artifact_hashes = {}
    for name, predictor in models.items():
        destination = args.output / f"{name}.joblib"
        joblib.dump(predictor, destination)
        artifact_hashes[name] = _sha(destination)
    report["entrypoint_sha256"] = script_hash
    report["target_identity_file_sha256"] = target_hash
    report["artifacts_sha256"] = artifact_hashes
    report["release_permitted"] = False
    report["lineage"] = "explicit_local_inputs_not_dvc_verified"
    with (args.output / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"status": "completed", "report": str(args.output / "report.json"),
                      "release_permitted": False}))


if __name__ == "__main__":
    main()
