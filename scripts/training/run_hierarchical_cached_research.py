"""Fit the hierarchical research comparison from verified feature caches."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from laia_flights.training.hierarchical_research import ResearchExample, _source_tree_hash
from scripts.training.run_hierarchical_full_research import (
    _content_hash, _progress, _sha, _write_json, save_seed_results,
)


def load_partition(path, *, expected_file_sha256, expected_content_sha256, expected_count):
    if _sha(path) != expected_file_sha256:
        raise ValueError(f"Cached partition file checksum mismatch: {path.name}")
    examples = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            identity, cutoff, available, label, features = json.loads(line)
            examples.append(ResearchExample(
                identity, datetime.fromisoformat(cutoff), datetime.fromisoformat(available), label, features,
            ))
    if len(examples) != expected_count or _content_hash(examples) != expected_content_sha256:
        raise ValueError(f"Cached partition content mismatch: {path.name}")
    return examples


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output", type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    if args.threads < 1:
        parser.error("Threads must be positive")
    evidence_path = args.source_output / "input_evidence.json"
    if _sha(evidence_path) != args.evidence_sha256:
        raise ValueError("Feature-cache evidence has changed")
    base = json.loads(evidence_path.read_text(encoding="utf-8"))
    if base["partition_counts"] != [200000, 10000, 10000, 10000] or base["seeds"]:
        raise ValueError("Expected verified pre-training full-run evidence")
    if base["partition_content_sha256"] != base["recovery"]["recovered_partition_content_sha256"]:
        raise ValueError("Recovered partitions do not match the original full run")
    if _source_tree_hash() != base["source_tree_sha256"]:
        raise ValueError("Research source tree differs from verified feature recovery")
    full_runner = Path("scripts/training/run_hierarchical_full_research.py")
    if _sha(full_runner) != base["recovery"]["full_runner_sha256"]:
        raise ValueError("Full-run training code differs from verified feature recovery")
    if {name: _sha(Path(name)) for name in base["source_archives_sha256"]} != base["source_archives_sha256"]:
        raise ValueError("Source archives have changed since feature recovery")
    entrypoint_sha = _sha(Path(__file__).resolve())
    _progress("verifying_partition_cache")
    partitions = [
        load_partition(
            args.source_output / f"partition-{number}.jsonl",
            expected_file_sha256=base["recovery"]["partition_jsonl_sha256"][number],
            expected_content_sha256=base["partition_content_sha256"][number],
            expected_count=base["partition_counts"][number],
        )
        for number in range(4)
    ]
    if _source_tree_hash() != base["source_tree_sha256"] or _sha(full_runner) != base["recovery"]["full_runner_sha256"]:
        raise ValueError("Research source changed while loading feature caches")
    args.output.mkdir()
    base["cached_training"] = {
        "source_output": str(args.source_output),
        "source_evidence_sha256": args.evidence_sha256,
        "entrypoint_sha256": entrypoint_sha,
        "threads": args.threads,
    }
    base["threads_per_model"] = args.threads
    _write_json(args.output / "input_evidence.json", base)
    for seed in range(42, 47):
        save_seed_results(args.output, base, partitions, seed=seed, threads=args.threads)
    if (_source_tree_hash() != base["source_tree_sha256"] or _sha(full_runner) != base["recovery"]["full_runner_sha256"]
            or _sha(Path(__file__).resolve()) != entrypoint_sha):
        raise ValueError("Research source changed during training")
    _write_json(args.output / "report.json", base)
    _progress("completed", report=str(args.output / "report.json"))


if __name__ == "__main__":
    main()
