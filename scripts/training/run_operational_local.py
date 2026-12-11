"""Run the bounded local operational replay, cascade fit and validation."""
import argparse
import json
from pathlib import Path
import resource
import subprocess
import sys
from time import monotonic

from scripts.training.run_hierarchical_full_research import _sha, _write_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("index", "evidence", "targets", "features", "airport-timezones", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--coverage-days", nargs="+", required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--max-source-rows-per-day", type=int, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--memory-gib", type=int, default=48)
    parser.add_argument("--timeout-seconds", type=int, default=14400)
    args = parser.parse_args(argv)
    if not 1 <= args.memory_gib <= 48 or not 1 <= args.timeout_seconds <= 14400:
        parser.error("Resource limits must not exceed 48 GiB and four hours")
    if args.threads < 1 or args.max_source_rows_per_day < 1 or args.max_history_rows < 1:
        parser.error("Threads and row limits must be positive")
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    args.output.mkdir()
    deadline = monotonic() + args.timeout_seconds
    memory = args.memory_gib * 1024**3

    def limit_memory():
        _, maximum = resource.getrlimit(resource.RLIMIT_AS)
        if maximum != resource.RLIM_INFINITY and maximum < memory:
            raise ValueError("Existing address-space limit is lower than the requested budget")
        resource.setrlimit(resource.RLIMIT_AS, (memory, maximum))

    def run(command):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("Local operational run exceeded its time budget")
        subprocess.run(command, check=True, timeout=remaining, preexec_fn=limit_memory)

    features = args.output / "features"
    candidate = args.output / "candidate"
    prepare = [
        sys.executable, "-m", "scripts.training.prepare_operational_features",
        "--index", str(args.index), "--evidence", str(args.evidence),
        "--evidence-sha256", args.evidence_sha256, "--targets", str(args.targets),
        "--features", str(args.features), "--airport-timezones", str(args.airport_timezones),
        "--output", str(features), "--max-source-rows-per-day", str(args.max_source_rows_per_day),
        "--max-history-rows", str(args.max_history_rows),
        "--coverage-days", *args.coverage_days,
    ]
    run(prepare)
    feature_evidence = features / "input_evidence.json"
    evidence_sha = _sha(feature_evidence)
    train = [
        sys.executable, "-m", "scripts.training.train_operational_cascade",
        "--prepared", str(features), "--evidence-sha256", evidence_sha,
        "--output", str(candidate), "--threads", str(args.threads),
    ]
    run(train)
    if monotonic() >= deadline:
        raise TimeoutError("Local operational run exceeded its time budget")
    _write_json(args.output / "run.json", {
        "scope": "local_operational_candidate_not_released",
        "elapsed_seconds": args.timeout_seconds - max(0, deadline - monotonic()),
        "address_space_limit_gib": args.memory_gib,
        "timeout_seconds": args.timeout_seconds,
        "feature_evidence_sha256": evidence_sha,
        "candidate_report_sha256": _sha(candidate / "report.json"),
    })
    print(json.dumps({"stage": "complete", "report": str(candidate / "report.json")}), flush=True)


if __name__ == "__main__":
    main()
