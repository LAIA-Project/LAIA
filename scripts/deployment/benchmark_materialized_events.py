"""Compare isolated feature paths using the retained synthetic stress database."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import resource
import sqlite3
from time import perf_counter

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import fingerprint, load_config
from laia_flights.monitoring.store import utc_timestamp
from laia_operational import serving
from scripts.deployment.operational_materialized_event_prototype import MaterializedEventStore
from scripts.training.run_hierarchical_full_research import _sha, _write_json


class SyntheticSource:
    """Read one synthetic request prefix with the operational history boundaries."""

    def __init__(self, path, request_id):
        self.path = path
        self.request_id = request_id
        self.last_position = -1

    def received_history(self, mode, flight_date, received_before, *, max_rows,
                         earliest_event_at=None, latest_event_at=None):
        lower = utc_timestamp(earliest_event_at) if earliest_event_at is not None else "0001-01-01"
        upper = utc_timestamp(latest_event_at) if latest_event_at is not None else "9999-12-31"
        query = """
            SELECT r.source_request_id, p.row_index, p.features, p.flight_identity,
                   l.classification, l.outcome, l.available_at
            FROM predictions p
            JOIN labels l USING(prediction_id)
            JOIN operational_events e USING(prediction_id)
            JOIN requests r USING(request_id)
            JOIN operational_requests o USING(request_id)
            WHERE p.request_id=? AND p.row_index<=? AND r.mode=? AND l.available_at<?
              AND p.flight_identity IS NOT NULL AND json_extract(p.features, '$.FL_DATE')<?
              AND e.arrival_at>=? AND e.arrival_at<?
            ORDER BY l.available_at, r.sequence, p.row_index LIMIT ?
        """
        with closing(sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(query, (
                self.request_id, self.last_position, mode, utc_timestamp(received_before),
                flight_date.isoformat(), lower, upper, max_rows + 1,
            )).fetchall()
        if len(rows) > max_rows:
            raise ValueError("Synthetic history exceeds the configured row limit")
        result = []
        for row in rows:
            instance = json.loads(row["features"])
            instance.update(json.loads(row["flight_identity"]))
            result.append({
                "request_id": row["source_request_id"], "position": row["row_index"],
                "instance": instance, "label": row["classification"],
                "outcome": json.loads(row["outcome"]) if row["outcome"] else {},
                "received_at": row["available_at"],
            })
        return result


class MaterializedAdapter:
    """Supply the same history bounds to a benchmark-only decoder."""

    def __init__(self, store):
        self.store = store
        self.arguments = None

    def received_history(self, mode, flight_date, received_before, **kwargs):
        self.arguments = mode, flight_date, received_before, kwargs
        return []

    def decode(self, rows, mode, config, timezones):
        if rows or self.arguments is None or self.arguments[0] != mode:
            raise ValueError("Invalid benchmark decoder call")
        saved_mode, day, receipt, kwargs = self.arguments
        return self.store.read(saved_mode, day, receipt, **kwargs)


def _measure(instances, config, zones, ledger, received_at, *, max_rows, decoder=None):
    original = serving.received_events
    try:
        if decoder is not None:
            serving.received_events = decoder
        started = perf_counter()
        result = serving.build_request_features(
            instances, "live", received_at, config, zones, ledger, max_history_rows=max_rows,
        )
        return result, perf_counter() - started
    finally:
        serving.received_events = original


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("synthetic-db", "features", "airport-timezones", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--airport-timezones-sha256", required=True)
    parser.add_argument("--history-sizes", nargs="+", type=int, default=[100000, 500001])
    args = parser.parse_args(argv)
    if (args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir()
            or args.synthetic_db.is_symlink() or not args.synthetic_db.is_file()):
        parser.error("Use an existing synthetic database and a new output directory")
    if (not args.history_sizes or args.history_sizes != sorted(set(args.history_sizes))
            or args.history_sizes[0] < 1):
        parser.error("History sizes must be distinct, positive, and increasing")
    config = load_config(args.features)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_timezones_sha256)
    source_sha = _sha(args.synthetic_db)
    args.output.mkdir()
    store = MaterializedEventStore(args.output / "events.sqlite", config=config, timezones=zones,
                                   max_events=args.history_sizes[-1])
    adapter = MaterializedAdapter(store)
    receipt = datetime(2026, 12, 11, tzinfo=timezone.utc)
    reports = []
    with closing(sqlite3.connect(f"{args.synthetic_db.resolve().as_uri()}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        metadata = db.execute(
            "SELECT config_sha256, timezone_sha256 FROM operational_metadata WHERE singleton=1"
        ).fetchone()
        if metadata is None or tuple(metadata) != (fingerprint(config), zones.sha256):
            raise ValueError("Synthetic fixture identity differs from the configuration")
        requests = db.execute(
            "SELECT request_id, sequence FROM requests WHERE mode='live' AND source_request_id='seed'"
        ).fetchall()
        if len(requests) != 1:
            raise ValueError("Expected the retained synthetic seed request")
        request_id, sequence = requests[0]
        targets = db.execute("""
            SELECT p.features, p.flight_identity FROM predictions p
            JOIN requests r USING(request_id) LEFT JOIN labels l USING(prediction_id)
            WHERE r.mode='live' AND r.source_request_id='prototype-500k' AND l.prediction_id IS NULL
            ORDER BY p.row_index
        """).fetchall()
        instances = []
        for row in targets:
            instance = json.loads(row["features"])
            instance.update(json.loads(row["flight_identity"]))
            instances.append(instance)
        if len(instances) != 1000:
            raise ValueError("Expected 1,000 synthetic target flights")
        source = SyntheticSource(args.synthetic_db, request_id)
        cursor = db.execute("""
            SELECT p.row_index, p.features, p.flight_identity, l.classification, l.outcome, l.available_at
            FROM predictions p JOIN labels l USING(prediction_id) JOIN operational_events e USING(prediction_id)
            WHERE p.request_id=? ORDER BY p.row_index
        """, (request_id,))
        count = 0
        for size in args.history_sizes:
            started = perf_counter()
            while count < size:
                batch = []
                for row in cursor.fetchmany(min(1000, size - count)):
                    instance = json.loads(row["features"])
                    instance.update(json.loads(row["flight_identity"]))
                    entry = {
                        "request_id": "seed", "position": row["row_index"], "instance": instance,
                        "label": row["classification"], "outcome": json.loads(row["outcome"]),
                        "received_at": row["available_at"],
                    }
                    batch.append((sequence, entry))
                    source.last_position = row["row_index"]
                if not batch:
                    raise ValueError("Synthetic history is smaller than requested")
                counts = store.put_many("live", batch)
                if counts != {"inserted": len(batch), "duplicates": 0}:
                    raise ValueError("Synthetic materialization inserted an unexpected population")
                count += len(batch)
            materialize_seconds = perf_counter() - started
            expected, original_seconds = _measure(instances, config, zones, source, receipt, max_rows=size)
            gc.collect()
            actual, materialized_seconds = _measure(
                instances, config, zones, adapter, receipt, max_rows=size, decoder=adapter.decode,
            )
            if actual != expected or actual[1].get("history_usable") != size:
                raise ValueError("Materialized features or selected population differ from the original path")
            gc.collect()
            warm, warm_seconds = _measure(
                instances, config, zones, adapter, receipt, max_rows=size, decoder=adapter.decode,
            )
            if warm != expected:
                raise ValueError("Repeated materialized features differ from the original path")
            report = {
                "history_events": size, "targets": len(instances), "features_identical": True,
                "materialize_additional_seconds": materialize_seconds,
                "original_feature_seconds": original_seconds,
                "materialized_first_feature_seconds": materialized_seconds,
                "materialized_repeat_feature_seconds": warm_seconds,
                "process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "database_bytes": (args.output / "events.sqlite").stat().st_size,
            }
            reports.append(report)
            print(json.dumps(report), flush=True)
    if _sha(args.synthetic_db) != source_sha:
        raise ValueError("Synthetic source database changed during the benchmark")
    _write_json(args.output / "report.json", {
        "scope": "isolated_synthetic_feature_benchmark_not_release",
        "source_sha256": source_sha,
        "config_sha256": fingerprint(config),
        "timezone_sha256": zones.sha256,
        "measurements": reports,
        "limitations": [
            "Concentrated cloned callbacks are a stress case, not representative production traffic.",
            "Feature timings exclude HTTP, monitoring writes and model inference.",
            "First reads do not imply cold operating-system or SQLite caches.",
            "Materialized path is not connected atomically to the operational ledger.",
            "Process peak RSS is cumulative and includes all benchmark stages.",
        ],
    })


if __name__ == "__main__":
    main()
