"""Export cutoff-safe January history from a completed Q4 evaluation."""
import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

from laia_flights.features import fingerprint
from laia_flights.monitoring.identity import flight_key
from laia_flights.monitoring.store import utc_timestamp
from laia_operational.candidate import load_candidate
from scripts.deployment.operational_seed import file_sha256
from scripts.deployment.release import unique_keys


CUTOFF = datetime(2024, 1, 1, tzinfo=timezone.utc)


def export_seed(database, report_path, destination, config, candidate_report, trusted_report, *, max_rows):
    """Export already-indexed Q4 callbacks available strictly before 2024-01-01."""
    database, report_path, destination = map(Path, (database, report_path, destination))
    if any(path.is_symlink() or not path.is_file() for path in (database, report_path)):
        raise ValueError("Q4 database and report must be regular files")
    if (destination.exists() or destination.is_symlink() or not destination.parent.is_dir()
            or any(parent.is_symlink() for parent in destination.parents)):
        raise ValueError("Seed output must be a new path in a regular directory")
    if type(max_rows) is not int or max_rows < 1:
        raise ValueError("A positive history-row limit is required")
    if not isinstance(trusted_report, str) or re.fullmatch(r"[0-9a-f]{64}", trusted_report) is None:
        raise ValueError("A trusted candidate report checksum is required")
    q4_sha256 = file_sha256(report_path)
    report = json.loads(report_path.read_text(), object_pairs_hook=unique_keys)
    monitor_hash = report.get("monitor_sha256")
    if (report.get("scope") != "q4_inference_only"
            or report.get("trusted_candidate_report_sha256") != trusted_report
            or report.get("model_sha256") != candidate_report["model_sha256"]
            or not isinstance(monitor_hash, str) or re.fullmatch(r"[0-9a-f]{64}", monitor_hash) is None
            or file_sha256(database) != monitor_hash):
        raise ValueError("Q4 report or monitoring database identity mismatch")
    wal = Path(str(database) + "-wal")
    if wal.exists() and wal.stat().st_size:
        raise ValueError("Q4 monitoring database has an uncheckpointed WAL")
    cutoff, lower = utc_timestamp(CUTOFF), utc_timestamp(CUTOFF - timedelta(days=30))
    count = 0
    with NamedTemporaryFile(prefix=".q4-seed-", dir=destination.parent) as temp:
        with (closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as source,
              sqlite3.connect(temp.name) as target):
            metadata = source.execute(
                "SELECT config_sha256, timezone_sha256 FROM operational_metadata WHERE singleton=1"
            ).fetchone()
            if metadata != (fingerprint(config), candidate_report["airport_timezone_sha256"]):
                raise ValueError("Q4 monitoring configuration differs from the candidate")
            target.execute("""CREATE TABLE events (
                identity TEXT PRIMARY KEY, flight_date TEXT NOT NULL, arrival_at TEXT NOT NULL,
                simulated_available_at TEXT NOT NULL, instance TEXT NOT NULL,
                outcome TEXT NOT NULL, label TEXT NOT NULL
            )""")
            rows = source.execute("""
                SELECT p.features, p.flight_identity, l.classification, l.outcome,
                       l.available_at, e.arrival_at
                FROM operational_events e
                JOIN labels l USING(prediction_id)
                JOIN predictions p USING(prediction_id)
                JOIN requests r USING(request_id)
                JOIN operational_requests o USING(request_id)
                WHERE r.mode='live' AND l.available_at<? AND e.arrival_at>=? AND e.arrival_at<?
                  AND json_extract(p.features, '$.FL_DATE')<'2024-01-01'
                ORDER BY e.arrival_at, p.prediction_id
            """, (cutoff, lower, cutoff))
            for features, identity, label, outcome, available, arrival in rows:
                count += 1
                if count > max_rows:
                    raise ValueError("Q4 history exceeds the configured row limit")
                instance = json.loads(features, object_pairs_hook=unique_keys)
                identity = json.loads(identity, object_pairs_hook=unique_keys)
                instance.update(identity)
                try:
                    target.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", (
                        flight_key(identity), instance["FL_DATE"], arrival, available,
                        json.dumps(instance, sort_keys=True, allow_nan=False),
                        json.dumps(json.loads(outcome, object_pairs_hook=unique_keys), sort_keys=True, allow_nan=False),
                        label,
                    ))
                except sqlite3.IntegrityError as exc:
                    raise ValueError("Duplicate historical flight identity in Q4") from exc
            if not count:
                raise ValueError("Q4 contained no eligible history before the January cutoff")
            target.execute("CREATE INDEX events_arrival ON events(arrival_at)")
            seed_metadata = {
                "version": 1, "kind": "simulated_bts_operational_seed", "as_of": cutoff,
                "availability": "q4_simulated_callback_before_cutoff", "trusted_report_sha256": trusted_report,
                "feature_config_sha256": fingerprint(config),
                "airport_timezone_sha256": candidate_report["airport_timezone_sha256"],
                "q4_report_sha256": q4_sha256, "q4_monitor_sha256": monitor_hash,
                "source_sha256": report["source_sha256"], "counts": {"seeded": count},
            }
            target.execute("CREATE TABLE seed_metadata (metadata TEXT NOT NULL)")
            target.execute("INSERT INTO seed_metadata VALUES (?)",
                           (json.dumps(seed_metadata, sort_keys=True, allow_nan=False),))
            target.commit()
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Q4 history seed failed integrity validation")
        if (file_sha256(database) != monitor_hash or file_sha256(report_path) != q4_sha256
                or (wal.exists() and wal.stat().st_size)):
            raise ValueError("Q4 inputs changed during history export")
        os.link(temp.name, destination)
    return {"sha256": file_sha256(destination), "metadata": seed_metadata}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--trusted-report-sha256", required=True)
    parser.add_argument("--q4-report", type=Path, required=True)
    parser.add_argument("--q4-database", type=Path, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    _, config, candidate = load_candidate(args.candidate, trusted_report_sha256=args.trusted_report_sha256)
    result = export_seed(args.q4_database, args.q4_report, args.output, config, candidate,
                         args.trusted_report_sha256, max_rows=args.max_history_rows)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
