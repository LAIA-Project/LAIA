"""Fit one local cascade from verified operational replay partitions."""
import argparse
from datetime import datetime
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil

import joblib

from laia_flights.features import fingerprint, load_config
from laia_flights.training.hierarchical_research import ResearchExample, _source_tree_hash
from laia_operational.training import score, train_and_validate
from scripts.training.prepare_operational_features import _operational_hash
from scripts.training.run_hierarchical_full_research import _sha, _write_json


def _load(path, expected_sha, expected_count):
    if _sha(path) != expected_sha:
        raise ValueError(f"Replay partition checksum mismatch: {path.name}")
    result = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            identity, cutoff, available, label, features = json.loads(line)
            result.append(ResearchExample(identity, datetime.fromisoformat(cutoff),
                                          datetime.fromisoformat(available), label, features))
    if len(result) != expected_count:
        raise ValueError(f"Replay partition count mismatch: {path.name}")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    if args.threads < 1:
        parser.error("Threads must be positive")
    evidence_path = args.prepared / "input_evidence.json"
    if _sha(evidence_path) != args.evidence_sha256:
        raise ValueError("Operational replay evidence checksum mismatch")
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    if evidence["scope"] != "local_operational_replay_not_release":
        raise ValueError("Expected local operational replay evidence")
    if (_source_tree_hash() != evidence["research_source_sha256"]
            or _operational_hash() != evidence["operational_source_sha256"]):
        raise ValueError("Source differs from operational replay evidence")
    feature_path = args.prepared / "feature_config.json"
    if (_sha(feature_path) != evidence["feature_config_file_sha256"]
            or fingerprint(load_config(feature_path)) != evidence["feature_config_sha256"]):
        raise ValueError("Prepared feature configuration differs from replay evidence")
    if len(evidence["partition_counts"]) != 4 or len(evidence["partition_sha256"]) != 4:
        raise ValueError("Expected four replay partitions")
    partitions = [
        _load(args.prepared / f"partition-{i}.jsonl",
              evidence["partition_sha256"][i], evidence["partition_counts"][i])
        for i in range(4)
    ]
    coverage = {
        str(percent): _load(args.prepared / f"coverage-{percent}.jsonl",
                            evidence["coverage_sha256"][str(percent)],
                            evidence["coverage_counts"][str(percent)])
        for percent in (10, 50, 100)
    }
    identities = [[item.identity for item in coverage[str(percent)]] for percent in (10, 50, 100)]
    if not identities[0] or identities[0] != identities[1] or identities[0] != identities[2]:
        raise ValueError("Coverage populations must be nonempty and identically ordered")
    validation_by_id = {item.identity: item for item in partitions[3]}
    if not set(identities[0]) <= set(validation_by_id):
        raise ValueError("Coverage cases must come from the validation partition")
    for percent, examples in coverage.items():
        for item in examples:
            baseline = validation_by_id[item.identity]
            if (item.cutoff != baseline.cutoff or item.label_available_at != baseline.label_available_at
                    or item.label != baseline.label or (percent == "100" and item.features != baseline.features)):
                raise ValueError("Coverage cases differ from their validation targets")
    source_sha, entrypoint_sha = _operational_hash(), _sha(Path(__file__).resolve())
    args.output.mkdir()
    print(json.dumps({"stage": "fitting", "seed": args.seed, "threads": args.threads}), flush=True)
    predictor, validation = train_and_validate(partitions, seed=args.seed, threads=args.threads)
    coverage_metrics = {key: score(predictor, examples) for key, examples in coverage.items()}
    if (_source_tree_hash() != evidence["research_source_sha256"] or _operational_hash() != source_sha
            or _sha(Path(__file__).resolve()) != entrypoint_sha or _sha(evidence_path) != args.evidence_sha256):
        raise ValueError("Replay evidence or source changed during model fitting")
    for i, expected in enumerate(evidence["partition_sha256"]):
        if _sha(args.prepared / f"partition-{i}.jsonl") != expected:
            raise ValueError("Replay partition changed during model fitting")
    for percent in (10, 50, 100):
        if _sha(args.prepared / f"coverage-{percent}.jsonl") != evidence["coverage_sha256"][str(percent)]:
            raise ValueError("Coverage partition changed during model fitting")
    if _sha(feature_path) != evidence["feature_config_file_sha256"]:
        raise ValueError("Feature configuration changed during model fitting")
    model_path = args.output / "cascade.joblib"
    with model_path.open("xb") as stream:
        joblib.dump(predictor, stream)
    shutil.copyfile(feature_path, args.output / "feature_config.json")
    if _sha(args.output / "feature_config.json") != evidence["feature_config_file_sha256"]:
        raise ValueError("Copied feature configuration differs from replay evidence")
    report = {
        "scope": "local_operational_candidate_not_released",
        "prepared_evidence_sha256": args.evidence_sha256,
        "research_source_sha256": evidence["research_source_sha256"],
        "operational_source_sha256": source_sha,
        "entrypoint_sha256": entrypoint_sha,
        "model_sha256": _sha(model_path),
        "feature_config_sha256": evidence["feature_config_sha256"],
        "feature_config_file_sha256": _sha(args.output / "feature_config.json"),
        "airport_timezone_sha256": evidence["airport_timezone_sha256"],
        "logical_features": sorted(partitions[0][0].features),
        "seed": args.seed,
        "threads": args.threads,
        "runtime": {
            "python": platform.python_version(),
            **{name: importlib.metadata.version(name) for name in
               ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")},
        },
        "validation": validation,
        "coverage": coverage_metrics,
        "coverage_days": evidence["coverage_days"],
        "limitations": evidence["assumptions"],
    }
    _write_json(args.output / "report.json", report)
    print(json.dumps({"stage": "complete", "report": str(args.output / "report.json")}), flush=True)


if __name__ == "__main__":
    main()
