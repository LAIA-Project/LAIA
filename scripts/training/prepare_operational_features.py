"""Materialize day-ordered operational examples from a verified BTS index."""
import argparse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import fingerprint, load_config
from laia_flights.features.hierarchical_priors import _utc
from laia_flights.features.historical_rates import NaturalHistoryStore
from laia_flights.training.hierarchical_research import _source_tree_hash
from laia_operational.bts import prepare_bts_row
from laia_operational.provenance import operational_source_hash as _operational_hash
from laia_operational.replay import replay_day
from scripts.training.run_hierarchical_full_research import _sha, _write_json


START = date(2022, 1, 1)
END = date(2023, 10, 1)


def _sources(args):
    if _sha(args.evidence) != args.evidence_sha256:
        raise ValueError("Recovery evidence checksum mismatch")
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    recovery = evidence["recovery"]
    if _sha(args.index) != recovery["index_sha256"]:
        raise ValueError("Replay index checksum mismatch")
    if _sha(args.targets) != recovery["target_identities_sha256"]:
        raise ValueError("Target identities checksum mismatch")
    if _source_tree_hash() != evidence["source_tree_sha256"]:
        raise ValueError("Research source tree differs from recovery evidence")
    if {name: _sha(Path(name)) for name in evidence["source_archives_sha256"]} != evidence[
        "source_archives_sha256"
    ]:
        raise ValueError("Source archives differ from recovery evidence")
    config = load_config(args.features)
    if fingerprint(config) != evidence["feature_config_sha256"]:
        raise ValueError("Feature configuration differs from recovery evidence")
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=evidence["airport_timezone_sha256"])
    populations = json.loads(args.targets.read_text(encoding="utf-8"))
    if [len(group) for group in populations] != evidence["partition_counts"] or len(populations) != 4:
        raise ValueError("Target partition counts differ from recovery evidence")
    membership = {}
    for number, group in enumerate(populations):
        for identity in group:
            if not isinstance(identity, str) or not identity or identity in membership:
                raise ValueError("Target identities must be unique nonempty strings")
            membership[identity] = number
    return evidence, config, zones, membership


def _day_rows(db, day, *, max_source_rows):
    start = datetime.combine(day, time.min, timezone.utc)
    query = """SELECT identity, raw FROM flights
               WHERE scheduled_departure >= ? AND scheduled_departure < ?
               ORDER BY scheduled_departure, identity"""
    params = (NaturalHistoryStore._us(start - timedelta(days=1)),
              NaturalHistoryStore._us(start + timedelta(days=2)))
    count = 0
    for identity, encoded in db.execute(query, params):
        raw = json.loads(encoded)
        raw_day = raw.get("FL_DATE", raw.get("FlightDate"))
        if raw_day != day.isoformat():
            continue
        count += 1
        if count > max_source_rows:
            raise ValueError("Replay exceeded its per-day source-row limit")
        yield identity, raw


def _covered(identity, percent):
    value = int.from_bytes(hashlib.sha256(identity.encode("utf-8")).digest()[:8], "big")
    return value * 100 < percent * (1 << 64)


def materialize(db, config, zones, membership, streams, *, max_source_rows, max_history_rows,
                coverage_streams=None, coverage_days=()):
    """Write partition JSONL from the verified index, keeping a bounded history."""
    history = []
    seen = set()
    counts = Counter()
    day = START
    while day < END:
        threshold = datetime.combine(day, time.min, timezone.utc) - timedelta(days=32)
        history = [item for item in history if _utc(item.arrival.arrived_at) >= threshold]
        schedules, targets, additions = [], [], []
        for identity, raw in _day_rows(db, day, max_source_rows=max_source_rows):
            counts["source_rows"] += 1
            prepared = prepare_bts_row(raw, config, zones, history_start=START, history_end=END,
                                       include_base=identity in membership)
            if prepared.exclusion:
                counts[prepared.exclusion] += 1
            if prepared.schedule is None:
                if identity in membership:
                    raise ValueError("Selected target has an invalid schedule")
                continue
            if prepared.schedule.identity != identity:
                raise ValueError("Indexed identity differs from reconstructed schedule")
            schedules.append(prepared.schedule)
            if prepared.history is not None:
                additions.append(prepared.history)
            if identity in membership:
                if prepared.history is None or prepared.history.base_features is None:
                    raise ValueError("Selected target is no longer eligible")
                targets.append(prepared.history)
                seen.add(identity)
        if targets:
            for item in replay_day(targets, history, day_schedules=schedules):
                payload = [item.identity, item.cutoff.isoformat(), item.label_available_at.isoformat(),
                           item.label, item.features]
                streams[membership[item.identity]].write(
                    json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
                )
                counts[f"partition_{membership[item.identity]}"] += 1
            validation_targets = [item for item in targets if membership[item.target.flight.identity] == 3]
            if day in coverage_days and validation_targets and coverage_streams is not None:
                target_ids = {item.target.flight.identity for item in validation_targets}
                for percent, stream in coverage_streams.items():
                    sampled_history = [item for item in history if _covered(item.target.flight.identity, percent)]
                    sampled_schedules = [
                        item for item in schedules if item.identity in target_ids or _covered(item.identity, percent)
                    ]
                    for item in replay_day(validation_targets, sampled_history, day_schedules=sampled_schedules):
                        payload = [item.identity, item.cutoff.isoformat(), item.label_available_at.isoformat(),
                                   item.label, item.features]
                        stream.write(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
                                     + "\n")
                        counts[f"coverage_{percent}"] += 1
        history.extend(additions)
        if len(history) > max_history_rows:
            raise ValueError("Replay exceeded its history-row limit")
        print(json.dumps({"day": day.isoformat(), "targets": len(targets), "history": len(history)}), flush=True)
        day += timedelta(days=1)
    if seen != set(membership):
        raise ValueError("Some selected targets were not found in the index")
    return dict(counts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("index", "evidence", "targets", "features", "airport-timezones", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--max-source-rows-per-day", type=int, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--coverage-days", nargs="+", type=date.fromisoformat, required=True)
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    if args.max_source_rows_per_day < 1 or args.max_history_rows < 1:
        parser.error("Explicit positive row limits are required")
    if (len(args.coverage_days) > 3 or len(set(args.coverage_days)) != len(args.coverage_days)
            or any(not date(2023, 1, 1) <= day < END for day in args.coverage_days)):
        parser.error("Use at most three distinct January–September 2023 coverage dates")
    evidence, config, zones, membership = _sources(args)
    operational_sha, entrypoint_sha = _operational_hash(), _sha(Path(__file__).resolve())
    args.output.mkdir()
    _write_json(args.output / "feature_config.json", config)
    db = sqlite3.connect(f"{args.index.resolve().as_uri()}?mode=ro", uri=True)
    streams = []
    try:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Replay index failed integrity check")
        for number in range(4):
            streams.append((args.output / f"partition-{number}.jsonl").open("x", encoding="utf-8"))
        coverage_streams = {}
        for percent in (10, 50, 100):
            stream = (args.output / f"coverage-{percent}.jsonl").open("x", encoding="utf-8")
            streams.append(stream)
            coverage_streams[percent] = stream
        counts = materialize(db, config, zones, membership, streams,
                             max_source_rows=args.max_source_rows_per_day,
                             max_history_rows=args.max_history_rows,
                             coverage_streams=coverage_streams, coverage_days=set(args.coverage_days))
    finally:
        for stream in streams:
            stream.close()
        db.close()
    if (_sha(args.index) != evidence["recovery"]["index_sha256"]
            or _source_tree_hash() != evidence["source_tree_sha256"]
            or _operational_hash() != operational_sha or _sha(Path(__file__).resolve()) != entrypoint_sha):
        raise ValueError("Source or index changed during replay")
    report = {
        "scope": "local_operational_replay_not_release",
        "evidence_sha256": args.evidence_sha256,
        "index_sha256": evidence["recovery"]["index_sha256"],
        "targets_sha256": evidence["recovery"]["target_identities_sha256"],
        "feature_config_sha256": evidence["feature_config_sha256"],
        "feature_config_file_sha256": _sha(args.output / "feature_config.json"),
        "airport_timezone_sha256": zones.sha256,
        "research_source_sha256": evidence["source_tree_sha256"],
        "operational_source_sha256": operational_sha,
        "entrypoint_sha256": entrypoint_sha,
        "partition_counts": [counts.get(f"partition_{number}", 0) for number in range(4)],
        "partition_sha256": [_sha(args.output / f"partition-{number}.jsonl") for number in range(4)],
        "coverage_days": [day.isoformat() for day in args.coverage_days],
        "coverage_counts": {str(n): counts.get(f"coverage_{n}", 0) for n in (10, 50, 100)},
        "coverage_sha256": {str(n): _sha(args.output / f"coverage-{n}.jsonl") for n in (10, 50, 100)},
        "counts": counts,
        "limits": {"source_rows_per_day": args.max_source_rows_per_day, "history_rows": args.max_history_rows},
        "assumptions": [
            "Requests are simulated as same-date batches of at most 1000 scheduled flights.",
            "Receipt is simulated at UTC day start; callbacks occur after global date end and arrival.",
            "Callbacks can lag an extra day under daily sampling; actual evaluator lead times are unknown.",
            "Schedule counts cover only the simulated request, not the complete airport schedule.",
            "Source archives are local hash-verified inputs, not verified DVC lineage.",
            "Coverage scenarios deterministically sample schedules and historical callbacks, retaining evaluation targets.",
        ],
    }
    if report["partition_counts"] != evidence["partition_counts"]:
        raise ValueError("Replay output counts differ from selected target populations")
    if not report["coverage_counts"]["100"] or len(set(report["coverage_counts"].values())) != 1:
        raise ValueError("Coverage scenarios require matching, nonempty validation target populations")
    _write_json(args.output / "input_evidence.json", report)
    print(json.dumps({"stage": "complete", "report": str(args.output / "input_evidence.json")}), flush=True)


if __name__ == "__main__":
    main()
