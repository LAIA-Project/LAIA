"""Recover a terminated operational replay without modifying its partial output."""
import argparse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
import sqlite3

from laia_flights.features.hierarchical_priors import _utc
from laia_flights.features.historical_rates import NaturalHistoryStore
from laia_flights.training.hierarchical_research import _source_tree_hash
from laia_operational.bts import prepare_bts_row
from laia_operational.replay import replay_day
from scripts.training import prepare_operational_features as prepare
from scripts.training.run_hierarchical_full_research import _sha, _write_json


PERCENTS = (10, 50, 100)


def _read_partial(path, allowed):
    rows = []
    seen = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.endswith("\n"):
                raise ValueError(f"Incomplete trailing record in {path.name}")
            row = json.loads(line)
            if (not isinstance(row, list) or len(row) != 5 or not isinstance(row[0], str)
                    or row[0] not in allowed or row[0] in seen
                    or not isinstance(row[4], dict) or not row[4]):
                raise ValueError(f"Invalid or duplicate record in {path.name}")
            for value in row[1:3]:
                parsed = datetime.fromisoformat(value)
                if parsed.utcoffset() is None:
                    raise ValueError(f"Naive timestamp in {path.name}")
            if row[3] not in ("on_time", "moderate_delay", "severe_delay"):
                raise ValueError(f"Invalid label in {path.name}")
            rows.append(row)
            seen.add(row[0])
    return rows


def _day_for(db, identity):
    result = db.execute("SELECT raw FROM flights WHERE identity = ?", (identity,)).fetchone()
    if result is None:
        raise ValueError("Selected target is absent from the source index")
    raw = json.loads(result[0])
    return date.fromisoformat(raw.get("FL_DATE", raw.get("FlightDate")))


def _history_at(db, day, config, zones, limit, max_arrival_gap=None):
    threshold = datetime.combine(day, time.min, timezone.utc) - timedelta(days=32)
    if max_arrival_gap is None:
        max_arrival_gap = db.execute(
            "SELECT MAX(actual_arrival - scheduled_departure) FROM flights"
        ).fetchone()[0]
    if not isinstance(max_arrival_gap, int):
        raise ValueError("Replay index has no verifiable arrival gap")
    threshold_us = NaturalHistoryStore._us(threshold)
    # The global maximum arrival gap keeps exceptionally late flights while
    # allowing an indexed departure range instead of scanning the entire index.
    query = """SELECT identity, raw, actual_arrival FROM flights
               WHERE actual_arrival >= ? AND scheduled_departure >= ? AND scheduled_departure < ?"""
    args = (threshold_us, threshold_us - max_arrival_gap,
            NaturalHistoryStore._us(datetime.combine(day + timedelta(days=1), time.min, timezone.utc)))
    items = []
    for identity, encoded, stored_arrival in db.execute(query, args):
        raw = json.loads(encoded)
        raw_day = date.fromisoformat(raw.get("FL_DATE", raw.get("FlightDate")))
        if not prepare.START <= raw_day < day:
            continue
        prepared = prepare_bts_row(raw, config, zones, history_start=prepare.START,
                                   history_end=prepare.END, include_base=False)
        item = prepared.history
        if (item is None or item.target.flight.identity != identity
                or NaturalHistoryStore._us(item.arrival.arrived_at) != stored_arrival):
            raise ValueError("Reconstructed history differs from the verified index")
        items.append(item)
        if len(items) > limit:
            raise ValueError("Reconstructed history exceeds its row limit")
    items.sort(key=lambda item: (item.target.flight.day,
                                 _utc(item.target.flight.scheduled_at),
                                 item.target.flight.identity))
    return items


def _payload(item):
    return [item.identity, item.cutoff.isoformat(), item.label_available_at.isoformat(),
            item.label, item.features]


def recover(db, config, zones, membership, partial, *, max_source_rows, max_history_rows,
            coverage_days):
    """Rebuild only missing dates and check overlap against the original rows."""
    groups = [{identity for identity, part in membership.items() if part == n} for n in range(4)]
    expected_coverage = {
        identity for identity in groups[3] if _day_for(db, identity) in coverage_days
    }
    if not expected_coverage:
        raise ValueError("Coverage population is empty")
    expected = groups + [expected_coverage] * 3
    rows = [_read_partial(partial / f"partition-{n}.jsonl", groups[n]) for n in range(4)]
    rows += [_read_partial(partial / f"coverage-{n}.jsonl", expected_coverage) for n in PERCENTS]
    existing = [{row[0]: row for row in group} for group in rows]
    if any([row[0] for row in rows[4]] != [row[0] for row in group] for group in rows[5:]):
        raise ValueError("Partial coverage populations are not identically ordered")
    for row in rows[6]:
        if row != existing[3].get(row[0]):
            raise ValueError("Full-coverage rows do not match validation")
    missing = [ids - set(found) for ids, found in zip(expected, existing, strict=True)]
    days = sorted({_day_for(db, identity) for group in missing for identity in group})
    for group, absent in zip(rows, missing, strict=True):
        if group and absent and min(_day_for(db, item) for item in absent) < _day_for(db, group[-1][0]):
            raise ValueError("Missing records are not a trailing suffix")
    additions = [[] for _ in rows]
    checked = Counter()
    history = []
    previous = None
    max_arrival_gap = db.execute(
        "SELECT MAX(actual_arrival - scheduled_departure) FROM flights"
    ).fetchone()[0]
    if not isinstance(max_arrival_gap, int):
        raise ValueError("Replay index has no verifiable arrival gap")
    for day in days:
        if previous is None or day != previous + timedelta(days=1):
            history = _history_at(db, day, config, zones, max_history_rows, max_arrival_gap)
        else:
            threshold = datetime.combine(day, time.min, timezone.utc) - timedelta(days=32)
            history = [item for item in history if _utc(item.arrival.arrived_at) >= threshold]
        schedules, targets, new_history = [], [], []
        for identity, raw in prepare._day_rows(db, day, max_source_rows=max_source_rows):
            item = prepare_bts_row(raw, config, zones, history_start=prepare.START,
                                   history_end=prepare.END, include_base=identity in membership)
            if item.schedule is None or item.schedule.identity != identity:
                raise ValueError("Indexed schedule identity changed")
            schedules.append(item.schedule)
            if item.history is not None:
                new_history.append(item.history)
            if identity in membership:
                if item.history is None or item.history.base_features is None:
                    raise ValueError("Selected target is no longer eligible")
                targets.append(item.history)
        if targets:
            replayed = [[] for _ in rows]
            for item in replay_day(targets, history, day_schedules=schedules):
                replayed[membership[item.identity]].append(_payload(item))
            validation = [item for item in targets if membership[item.target.flight.identity] == 3]
            if day in coverage_days and validation:
                target_ids = {item.target.flight.identity for item in validation}
                for offset, percent in enumerate(PERCENTS, 4):
                    sampled_history = [item for item in history
                                       if prepare._covered(item.target.flight.identity, percent)]
                    sampled_schedules = [item for item in schedules
                                         if item.identity in target_ids or prepare._covered(item.identity, percent)]
                    replayed[offset] = [_payload(item) for item in replay_day(
                        validation, sampled_history, day_schedules=sampled_schedules)]
            for index, batch in enumerate(replayed):
                seen_missing = False
                for row in batch:
                    identity = row[0]
                    if identity in existing[index]:
                        if seen_missing or existing[index][identity] != row:
                            raise ValueError("Replayed overlap differs from the original output")
                        checked[str(index)] += 1
                    elif identity in missing[index]:
                        seen_missing = True
                        additions[index].append(row)
                        missing[index].remove(identity)
                    else:
                        raise ValueError("Replayed target differs from selected populations")
        history.extend(new_history)
        if len(history) > max_history_rows:
            raise ValueError("Replay exceeded its history-row limit")
        previous = day
        print(json.dumps({"recovered_day": day.isoformat(), "history": len(history)}), flush=True)
    if any(missing):
        raise ValueError("Some missing selected targets could not be reconstructed")
    return [old + new for old, new in zip(rows, additions, strict=True)], dict(checked)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("index", "evidence", "targets", "features", "airport-timezones", "partial", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--evidence-sha256", required=True)
    parser.add_argument("--max-source-rows-per-day", type=int, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--coverage-days", nargs="+", type=date.fromisoformat, required=True)
    args = parser.parse_args(argv)
    if (args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir()
            or args.partial.is_symlink() or not args.partial.is_dir()):
        parser.error("Use an existing partial directory and a new output path")
    if (args.max_source_rows_per_day < 1 or args.max_history_rows < 1
            or not 1 <= len(args.coverage_days) <= 3
            or len(set(args.coverage_days)) != len(args.coverage_days)
            or any(not date(2023, 1, 1) <= day < prepare.END for day in args.coverage_days)):
        parser.error("Invalid resource limits or coverage days")
    evidence, config, zones, membership = prepare._sources(args)
    source_sha = prepare._operational_hash()
    prepare_sha = _sha(Path(prepare.__file__).resolve())
    recovery_sha = _sha(Path(__file__).resolve())
    names = [f"partition-{n}.jsonl" for n in range(4)] + [f"coverage-{n}.jsonl" for n in PERCENTS]
    partial_sha = {name: _sha(args.partial / name) for name in names}
    if _sha(args.partial / "feature_config.json") != _sha(args.features):
        # The original writer normalizes the configuration, so compare its fingerprint instead.
        from laia_flights.features import fingerprint, load_config
        if fingerprint(load_config(args.partial / "feature_config.json")) != evidence["feature_config_sha256"]:
            raise ValueError("Partial replay feature configuration changed")
    args.output.mkdir()
    db = sqlite3.connect(f"{args.index.resolve().as_uri()}?mode=ro", uri=True)
    try:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Replay index failed integrity check")
        rows, checked = recover(db, config, zones, membership, args.partial,
                                max_source_rows=args.max_source_rows_per_day,
                                max_history_rows=args.max_history_rows,
                                coverage_days=set(args.coverage_days))
    finally:
        db.close()
    if (_sha(args.index) != evidence["recovery"]["index_sha256"]
            or _source_tree_hash() != evidence["source_tree_sha256"]
            or prepare._operational_hash() != source_sha
            or _sha(Path(prepare.__file__).resolve()) != prepare_sha
            or _sha(Path(__file__).resolve()) != recovery_sha
            or {name: _sha(args.partial / name) for name in names} != partial_sha):
        raise ValueError("Source, index or original partial output changed during recovery")
    for name, group in zip(names, rows, strict=True):
        with (args.output / name).open("x", encoding="utf-8") as stream:
            for row in group:
                stream.write(json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    _write_json(args.output / "feature_config.json", config)
    report = {
        "scope": "local_operational_replay_not_release",
        "evidence_sha256": args.evidence_sha256,
        "index_sha256": evidence["recovery"]["index_sha256"],
        "targets_sha256": evidence["recovery"]["target_identities_sha256"],
        "feature_config_sha256": evidence["feature_config_sha256"],
        "feature_config_file_sha256": _sha(args.output / "feature_config.json"),
        "airport_timezone_sha256": zones.sha256,
        "research_source_sha256": evidence["source_tree_sha256"],
        "operational_source_sha256": source_sha,
        "entrypoint_sha256": prepare_sha,
        "partition_counts": [len(group) for group in rows[:4]],
        "partition_sha256": [_sha(args.output / name) for name in names[:4]],
        "coverage_days": [day.isoformat() for day in args.coverage_days],
        "coverage_counts": {str(n): len(rows[i]) for i, n in enumerate(PERCENTS, 4)},
        "coverage_sha256": {str(n): _sha(args.output / names[i]) for i, n in enumerate(PERCENTS, 4)},
        "limits": {"source_rows_per_day": args.max_source_rows_per_day, "history_rows": args.max_history_rows},
        "recovery": {"partial_sha256": partial_sha, "overlap_rows_verified": checked,
                     "recovery_entrypoint_sha256": recovery_sha},
        "assumptions": [
            "Requests are simulated as same-date batches of at most 1000 scheduled flights.",
            "Receipt is simulated at UTC day start; callbacks occur after global date end and arrival.",
            "Callbacks can lag an extra day under daily sampling; actual evaluator lead times are unknown.",
            "Schedule counts cover only the simulated request, not the complete airport schedule.",
            "Source archives are local hash-verified inputs, not verified DVC lineage.",
            "Coverage scenarios deterministically sample schedules and historical callbacks, retaining evaluation targets.",
            "Interrupted output was recovered from verified inputs and overlap checks; its original operational source hash was not persisted.",
            "Original replay exclusion counters were not recoverable.",
        ],
    }
    if report["partition_counts"] != evidence["partition_counts"]:
        raise ValueError("Recovered partition counts differ from selected populations")
    _write_json(args.output / "input_evidence.json", report)
    print(json.dumps({"stage": "complete", "report": str(args.output / "input_evidence.json")}), flush=True)


if __name__ == "__main__":
    main()
