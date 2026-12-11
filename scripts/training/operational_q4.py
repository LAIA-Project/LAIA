"""Inference-only, chronological Q4 evaluation for a trusted operational cascade."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import heapq
import json
import math
from pathlib import Path
import re
import sqlite3
import subprocess

from laia_flights.data import canonical_row, iter_csv, severity
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.data.historical_rates import _scheduled_flight
from laia_flights.features import parse_value
from laia_flights.features.hierarchical_priors import _utc
from laia_flights.monitoring.identity import ALIASES
from laia_flights.monitoring.store import CLASSES, MonitoringStore
from laia_operational.api import create_app
from laia_operational.candidate import load_candidate
from laia_operational.monitoring import OperationalMonitoringStore
from scripts.deployment.operational_seed import SeededOperationalStore


START = date(2023, 10, 1)
END = date(2024, 1, 1)
INPUTS = ("FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM", "ORIGIN", "DEST",
          "CRS_DEP_TIME", "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE")
OUTCOMES = {
    "DEP_TIME": "DepTime", "DEP_DELAY": "DepDelay", "TAXI_OUT": "TaxiOut",
    "WHEELS_OFF": "WheelsOff", "WHEELS_ON": "WheelsOn", "TAXI_IN": "TaxiIn",
    "ARR_TIME": "ArrTime", "ARR_DELAY": "ArrDelay", "ACTUAL_ELAPSED_TIME": "ActualElapsedTime",
    "AIR_TIME": "AirTime", "CARRIER_DELAY": "CarrierDelay", "WEATHER_DELAY": "WeatherDelay",
    "NAS_DELAY": "NASDelay", "SECURITY_DELAY": "SecurityDelay", "LATE_AIRCRAFT_DELAY": "LateAircraftDelay",
}


def _hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_dvc(pointer, paths):
    """Require the local Q4 DVC target to match its checked-out pointer."""
    pointer = Path(pointer)
    if pointer.is_symlink() or not pointer.is_file() or pointer.suffix != ".dvc":
        raise ValueError("A regular DVC pointer is required")
    root = pointer.with_suffix("").resolve()
    if any(not Path(path).resolve().is_relative_to(root) for path in paths):
        raise ValueError("Every Q4 archive must belong to the DVC target directory")
    result = subprocess.run(["dvc", "status", "--quiet", str(pointer)], capture_output=True, text=True)
    if result.returncode == 1:
        raise ValueError("Q4 DVC target differs from its pointer")
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, result.args, result.stdout, result.stderr)
    version = subprocess.run(["dvc", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    return {"pointer_sha256": _hash(pointer), "dvc_version": version}


def verify_data_manifest(manifest, expected_sha256, paths):
    """Verify Q4 archives against an independently trusted manifest digest."""
    manifest = Path(manifest)
    if (manifest.is_symlink() or not manifest.is_file()
            or not isinstance(expected_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None
            or _hash(manifest) != expected_sha256):
        raise ValueError("Q4 data manifest checksum mismatch")

    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate Q4 data manifest key")
            result[key] = value
        return result

    data = json.loads(manifest.read_text(), object_pairs_hook=unique_keys)
    if (not isinstance(data, dict) or set(data) != {"version", "archives"}
            or type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("Invalid Q4 data manifest")
    archives = data["archives"]
    if not isinstance(archives, dict) or set(archives) != {"2023-10", "2023-11", "2023-12"}:
        raise ValueError("Q4 data manifest must identify all three months")
    expected = {}
    for entry in archives.values():
        if not isinstance(entry, dict) or set(entry) != {"filename", "sha256"}:
            raise ValueError("Invalid Q4 archive entry")
        name, digest = entry["filename"], entry["sha256"]
        if (not isinstance(name, str) or not name or Path(name).name != name or name.startswith(".")
                or not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None
                or name in expected):
            raise ValueError("Invalid Q4 archive identity")
        expected[name] = digest
    files = list(map(Path, paths))
    if (len(files) != 3 or len({path.name for path in files}) != 3
            or {path.name for path in files} != set(expected)
            or any(path.is_symlink() or not path.is_file() for path in files)):
        raise ValueError("Q4 archives differ from the trusted manifest")
    actual = {path.name: _hash(path) for path in files}
    if actual != expected or _hash(manifest) != expected_sha256:
        raise ValueError("Q4 data or manifest checksum mismatch")
    return {"manifest_sha256": expected_sha256, "archive_sha256": actual}


def _one(row, name, aliases):
    present = [key for key in (name, *aliases) if key in row]
    if len(present) > 1:
        raise ValueError(f"Multiple BTS aliases for {name}")
    return row[present[0]] if present else None


def _request_row(raw, config, counts):
    result = {}
    for name in INPUTS:
        spec = config["fields"].get(name)
        aliases = spec.get("aliases", ()) if spec else ALIASES.get(name, ())
        value = _one(raw, name, aliases)
        if value is None or value == "":
            result[name] = None
            counts[f"missing_{name}"] += 1
            continue
        try:
            if name == "OP_CARRIER_FL_NUM":
                number = float(value)
                if not math.isfinite(number) or not number.is_integer() or not 1 <= number <= 999999:
                    raise ValueError("Invalid flight number")
                value = int(number)
            elif spec["type"] in ("number", "hhmm"):
                value = float(value)
                value = parse_value(value, spec)
            else:
                value = parse_value(value, spec)
        except (ValueError, TypeError, OverflowError):
            counts[f"invalid_{name}"] += 1
            value = None
        result[name] = value
    return result


def _outcome(raw, counts):
    result = {}
    for name, alias in OUTCOMES.items():
        value = _one(raw, name, (alias,))
        if value is None or value == "":
            result[name] = None
            continue
        try:
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("Nonfinite outcome")
            result[name] = number
        except (ValueError, TypeError, OverflowError):
            counts[f"invalid_outcome_{name}"] += 1
            result[name] = None
    return result


def _scores(matrix):
    support = [sum(row) for row in matrix]
    total = sum(support)
    per_class = {}
    for i, name in enumerate(CLASSES):
        tp = matrix[i][i]
        predicted = sum(row[i] for row in matrix)
        precision = tp / predicted if predicted else 0.0
        recall = tp / support[i] if support[i] else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {"precision": precision, "recall": recall, "f1": f1, "support": support[i]}
    return {"count": total, "accuracy": sum(matrix[i][i] for i in range(3)) / total if total else None,
            "macro_f1": sum(row["f1"] for row in per_class.values()) / 3 if total else None,
            "classes": per_class, "confusion_matrix": matrix}


def _matrix():
    return [[0] * len(CLASSES) for _ in CLASSES]


def evaluate_q4(paths, output, predictor, config, zones, report, *, max_source_rows,
                max_history_rows, allow_partial=False, dvc_pointer=None, trusted_report_sha256=None,
                seed=None, seed_sha256=None, data_manifest=None, data_manifest_sha256=None):
    """Evaluate every Q4 schedule, without fitting or selecting a model."""
    output = Path(output)
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Q4 output must be a new path in an existing directory")
    if type(max_source_rows) is not int or max_source_rows < 1:
        raise ValueError("A positive source-row limit is required")
    paths = sorted(map(Path, paths))
    if (not paths or len({path.resolve() for path in paths}) != len(paths)
            or any(path.is_symlink() or not path.is_file() for path in paths)):
        raise ValueError("Q4 inputs must be regular files")
    if (data_manifest is None) != (data_manifest_sha256 is None) or (
            dvc_pointer is not None and data_manifest is not None):
        raise ValueError("Choose exactly one complete Q4 data provenance method")
    if not allow_partial and ((dvc_pointer is None and data_manifest is None) or trusted_report_sha256 is None):
        raise ValueError("Full Q4 evaluation requires verified data and trusted candidate provenance")
    if (seed is None) != (seed_sha256 is None) or (seed is not None and trusted_report_sha256 is None):
        raise ValueError("A seed requires its checksum and trusted candidate report checksum")
    dvc = verify_dvc(dvc_pointer, paths) if dvc_pointer is not None else None
    manifest_evidence = (verify_data_manifest(data_manifest, data_manifest_sha256, paths)
                         if data_manifest is not None else None)
    sources = {str(path): _hash(path) for path in paths}
    output.mkdir()
    counts = Counter()
    index = sqlite3.connect(output / "q4-index.sqlite")
    index.execute("CREATE TABLE flights (day TEXT NOT NULL, seq INTEGER PRIMARY KEY, raw TEXT NOT NULL)")
    for seq, raw in enumerate(iter_csv(paths)):
        if seq >= max_source_rows:
            raise ValueError("Q4 source-row limit exceeded")
        day = _one(raw, "FL_DATE", ("FlightDate",))
        try:
            parsed = date.fromisoformat(day)
        except (ValueError, TypeError):
            counts["invalid_date"] += 1
            continue
        if parsed.isoformat() != day or not START <= parsed < END:
            counts["outside_q4"] += 1
            continue
        index.execute("INSERT INTO flights VALUES (?, ?, ?)", (day, seq, json.dumps(raw, allow_nan=False)))
        counts["q4_rows"] += 1
    index.execute("CREATE INDEX flights_day ON flights(day, seq)")
    index.commit()
    days = [row[0] for row in index.execute("SELECT DISTINCT day FROM flights ORDER BY day")]
    if not days or (not allow_partial and len(days) != (END - START).days):
        raise ValueError("Q4 input must include every calendar date")
    database = MonitoringStore(output / "monitor.sqlite")
    if seed is None:
        monitor = OperationalMonitoringStore(database, config=config, timezones=zones)
    else:
        monitor = SeededOperationalStore(
            database, config=config, timezones=zones, seed=seed, expected_sha256=seed_sha256,
            trusted_report_sha256=trusted_report_sha256,
            activated_at=datetime.combine(START, time.min, timezone.utc),
        )
        if monitor.seed_cutoff != START:
            raise ValueError("Q4 history seed must have a cutoff at the start of Q4")
    clock = [datetime.combine(START, time.min, timezone.utc)]
    app = create_app(predictor, config, zones, monitor, model_version=report["model_sha256"],
                     expected_features=report["logical_features"], max_history_rows=max_history_rows,
                     clock=lambda: clock[0])
    client = app.test_client()
    pending = []
    sequence = 0
    overall, airlines, origins = _matrix(), defaultdict(_matrix), defaultdict(_matrix)

    def deliver(through):
        while pending and pending[0][0] < through:
            available, _, payload = heapq.heappop(pending)
            clock[0] = available
            response = client.post("/labels", json=payload)
            if response.status_code != 200 or response.json["conflicts"] or response.json["unmatched"]:
                raise ValueError("Q4 callback could not be recorded")
            counts["indexed_history"] += response.json["history_indexed"]
            counts["excluded_history"] += response.json["history_excluded"]

    for day_text in days:
        day = date.fromisoformat(day_text)
        receipt = datetime.combine(day, time.min, timezone.utc) + timedelta(microseconds=1)
        deliver(receipt)
        indexed = []
        for row in index.execute("SELECT raw FROM flights WHERE day=? ORDER BY seq", (day_text,)):
            raw = json.loads(row[0])
            instance = _request_row(raw, config, counts)
            try:
                schedule = _scheduled_flight(instance, day, zones.zones, config)
                ordering = (0, _utc(schedule.scheduled_at), schedule.identity)
            except (KeyError, TypeError, ValueError):
                ordering = (1, receipt, str(len(indexed)))
            indexed.append((ordering, instance, raw))
        indexed.sort(key=lambda item: item[0])
        for start in range(0, len(indexed), config["max_batch_size"]):
            batch = indexed[start:start + config["max_batch_size"]]
            sequence += 1
            source_id = f"q4-{sequence}"
            instances = [item[1] for item in batch]
            clock[0] = receipt
            response = client.post("/classify", json={"request_id": source_id, "mode": "live",
                                                       "instances": instances})
            if response.status_code != 200:
                raise ValueError(f"Q4 classification failed with HTTP {response.status_code}")
            predictions = response.json["classifications"]
            labels, outcomes = [], []
            available = datetime.combine(day + timedelta(days=1), time.min, timezone.utc) + timedelta(hours=12)
            for (_, instance, raw), prediction in zip(batch, predictions, strict=True):
                label, reason = severity(canonical_row(raw, config))
                outcome = _outcome(raw, counts)
                labels.append(label)
                outcomes.append(outcome)
                if reason:
                    counts["excluded_" + reason] += 1
                else:
                    actual, predicted = CLASSES.index(label), CLASSES.index(prediction)
                    overall[actual][predicted] += 1
                    airlines[instance["OP_UNIQUE_CARRIER"] or "(missing)"][actual][predicted] += 1
                    origins[instance["ORIGIN"] or "(missing)"][actual][predicted] += 1
                try:
                    flight = _scheduled_flight(instance, day, zones.zones, config)
                    arrival = (_utc(flight.scheduled_at) + timedelta(minutes=outcome["DEP_DELAY"])
                               + timedelta(minutes=outcome["ACTUAL_ELAPSED_TIME"]))
                    available = max(available, arrival)
                except (KeyError, TypeError, ValueError, OverflowError):
                    counts["unverifiable_callback_timing"] += 1
            payload = {"request_id": source_id, "mode": "live", "labels": labels, "outcomes": outcomes}
            heapq.heappush(pending, (available + timedelta(microseconds=1), sequence, payload))
        print(json.dumps({"day": day_text, "requests": sequence, "scored": sum(map(sum, overall))}), flush=True)
    deliver(datetime.max.replace(tzinfo=timezone.utc))
    index.close()
    if sources != {str(path): _hash(path) for path in paths}:
        raise ValueError("Q4 source changed during evaluation")
    if dvc is not None and verify_dvc(dvc_pointer, paths) != dvc:
        raise ValueError("Q4 DVC provenance changed during evaluation")
    if manifest_evidence is not None and verify_data_manifest(data_manifest, data_manifest_sha256, paths) != (
            manifest_evidence):
        raise ValueError("Q4 manifest provenance changed during evaluation")
    if not sum(map(sum, overall)):
        raise ValueError("Q4 input contained no eligible labelled flights")
    with sqlite3.connect(output / "monitor.sqlite") as db:
        if db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] != 0:
            raise ValueError("Q4 monitoring database could not be checkpointed")
    monitor_sha256 = _hash(output / "monitor.sqlite")
    result = {
        "scope": "synthetic_partial_inference_only" if allow_partial else "q4_inference_only",
        "model_sha256": report["model_sha256"],
        "airport_timezone_sha256": zones.sha256,
        "trusted_candidate_report_sha256": trusted_report_sha256, "dvc": dvc,
        "trusted_data_manifest": manifest_evidence,
        "source_sha256": sources, "history_seed_sha256": seed_sha256,
        "counts": dict(counts), "scores": _scores(overall), "monitor_sha256": monitor_sha256,
        "airlines": {name: _scores(matrix) for name, matrix in sorted(airlines.items())},
        "origins": {name: _scores(matrix) for name, matrix in sorted(origins.items())},
        "limitations": [
            "Q4 has been used in prior project evaluations and is not a pristine independent holdout.",
            "Execution location is not attested by this report.",
            "Requests and callbacks are retrospectively simulated; evaluator lead times are unknown.",
            "Unresolvable callback times cannot contribute to historical features.",
            ("History starts cold at Q4." if seed is None else
             "Seeded historical availability is simulated, not verified historical receipt."),
        ],
    }
    (output / "report.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--trusted-report-sha256", required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    provenance = parser.add_mutually_exclusive_group(required=True)
    provenance.add_argument("--dvc-pointer", type=Path)
    provenance.add_argument("--trusted-data-manifest", type=Path)
    parser.add_argument("--trusted-data-manifest-sha256")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-source-rows", type=int, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--history-seed", type=Path)
    parser.add_argument("--history-seed-sha256")
    args = parser.parse_args(argv)
    predictor, config, report = load_candidate(args.candidate, trusted_report_sha256=args.trusted_report_sha256)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=report["airport_timezone_sha256"])
    evaluate_q4(args.data, args.output, predictor, config, zones, report,
                max_source_rows=args.max_source_rows, max_history_rows=args.max_history_rows,
                dvc_pointer=args.dvc_pointer, trusted_report_sha256=args.trusted_report_sha256,
                seed=args.history_seed, seed_sha256=args.history_seed_sha256,
                data_manifest=args.trusted_data_manifest, data_manifest_sha256=args.trusted_data_manifest_sha256)


if __name__ == "__main__":
    main()
