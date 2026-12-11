"""Verify and recover an interrupted full hierarchical research comparison."""
import argparse
from datetime import date, datetime
import json
from pathlib import Path

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.data.hierarchical_disk_replay import IndexedBTSReplay
from laia_flights.features import fingerprint, load_config
from laia_flights.training.hierarchical_research import _source_tree_hash
from scripts.training.run_hierarchical_full_research import (
    _content_hash, _progress, _sha, _write_json, materialize, save_seed_results,
)


def write_partition_cache(output, partitions):
    hashes = []
    for number, partition in enumerate(partitions):
        path = output / f"partition-{number}.jsonl"
        with path.open("x", encoding="utf-8") as stream:
            for item in partition:
                stream.write(json.dumps(
                    [item.identity, item.cutoff.isoformat(), item.label_available_at.isoformat(),
                     item.label, item.features], sort_keys=True, separators=(",", ":"), allow_nan=False,
                ) + "\n")
        hashes.append(_sha(path))
    return hashes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output", type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--targets-sha256", required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    if args.threads < 1:
        parser.error("Threads must be positive")
    previous = args.source_output
    evidence_path = previous / "input_evidence.json"
    targets_path = previous / "targets.json"
    index_path = previous / "context.sqlite"
    if _sha(evidence_path) != args.evidence_sha256 or _sha(targets_path) != args.targets_sha256:
        raise ValueError("Previous evidence or target identities have changed")
    base = json.loads(evidence_path.read_text(encoding="utf-8"))
    if base["partition_counts"] != [200000, 10000, 10000, 10000] or base["seeds"]:
        raise ValueError("Expected the interrupted pre-training full-run evidence")
    targets = json.loads(targets_path.read_text(encoding="utf-8"))
    if [len(items) for items in targets] != base["partition_counts"]:
        raise ValueError("Saved target counts conflict with previous evidence")
    features = load_config(previous / "feature_config.json")
    if fingerprint(features) != base["feature_config_sha256"]:
        raise ValueError("Saved feature configuration does not match previous evidence")
    zones = load_airport_timezones(
        args.airport_timezones, expected_sha256=base["airport_timezone_sha256"],
    )
    archives = {name: _sha(Path(name)) for name in base["source_archives_sha256"]}
    if archives != base["source_archives_sha256"]:
        raise ValueError("Source archives have changed since the interrupted run")
    source_tree_sha = _source_tree_hash()
    full_runner = Path("scripts/training/run_hierarchical_full_research.py")
    runner_sha = _sha(full_runner)
    entrypoint_sha = _sha(Path(__file__).resolve())
    _progress("verifying_index")
    index_sha = _sha(index_path)
    args.output.mkdir()
    with IndexedBTSReplay.open_readonly(
        index_path, features, zones,
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime.fromisoformat(base["schedule_publication_at"]),
        max_source_rows=base["source_row_budget"],
    ) as index:
        if index.db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Saved replay index failed SQLite integrity check")
        populations = [[index.flight(identity) for identity in group] for group in targets]
        partitions = materialize(index, populations, max_context_rows=base["context_row_budget_per_batch"])
    hashes = [_content_hash(items) for items in partitions]
    if hashes != base["partition_content_sha256"]:
        raise ValueError("Recovered feature partitions differ from the interrupted run")
    if _sha(index_path) != index_sha:
        raise ValueError("Saved replay index changed during recovery")
    if (_source_tree_hash() != source_tree_sha or _sha(full_runner) != runner_sha
            or _sha(Path(__file__).resolve()) != entrypoint_sha):
        raise ValueError("Research source changed during recovery")
    base["recovery"] = {
        "interrupted_output": str(previous),
        "interrupted_evidence_sha256": args.evidence_sha256,
        "target_identities_sha256": args.targets_sha256,
        "index_sha256": index_sha,
        "previous_source_tree_sha256": base["source_tree_sha256"],
        "recovered_partition_content_sha256": hashes,
        "full_runner_sha256": runner_sha,
    }
    base["source_tree_sha256"] = source_tree_sha
    base["entrypoint_sha256"] = entrypoint_sha
    base["threads_per_model"] = args.threads
    base["lightgbm_parameters"] = {}
    base["catboost_parameters"] = {"loss_function": "Logloss"}
    base["recovery"]["partition_jsonl_sha256"] = write_partition_cache(args.output, partitions)
    _write_json(args.output / "input_evidence.json", base)
    for seed in range(42, 47):
        save_seed_results(args.output, base, partitions, seed=seed, threads=args.threads)
    if (_source_tree_hash() != source_tree_sha or _sha(full_runner) != runner_sha
            or _sha(Path(__file__).resolve()) != entrypoint_sha):
        raise ValueError("Research source changed during training")
    _write_json(args.output / "report.json", base)
    _progress("completed", report=str(args.output / "report.json"))


if __name__ == "__main__":
    main()
