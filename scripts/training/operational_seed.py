"""Build a point-in-time operational history seed from development BTS archives."""
import argparse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

from laia_flights.data import canonical_row, iter_csv, severity
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import fingerprint
from laia_flights.monitoring.store import utc_timestamp
from laia_operational.candidate import load_candidate
from laia_operational.ingestion import received_events
from scripts.deployment.operational_seed import file_sha256
from scripts.training.operational_q4 import _one, _outcome, _request_row


def build_seed(paths, destination, config, zones, *, as_of, trusted_report_sha256, max_source_rows):
    """Create an immutable seed with explicitly simulated historical availability."""
    paths = tuple(sorted(map(Path, paths)))
    destination = Path(destination)
    if (not paths or len({path.resolve() for path in paths}) != len(paths)
            or any(path.is_symlink() or not path.is_file() for path in paths)):
        raise ValueError("Seed sources must be distinct regular files")
    if (destination.exists() or destination.is_symlink() or not destination.parent.is_dir()
            or any(parent.is_symlink() for parent in destination.parents)):
        raise ValueError("Seed output must be a new path in a regular directory")
    if type(as_of) is not date or not date(2022, 1, 1) < as_of <= date(2023, 10, 1):
        raise ValueError("Seed cutoff must be within the development period through 2023-10-01")
    if (not isinstance(trusted_report_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", trusted_report_sha256) is None):
        raise ValueError("A trusted candidate report checksum is required")
    if type(max_source_rows) is not int or max_source_rows < 1:
        raise ValueError("A positive source-row limit is required")
    sources = {path.name: file_sha256(path) for path in paths}
    if len(sources) != len(paths):
        raise ValueError("Seed source names must be distinct")
    cutoff = datetime.combine(as_of, time.min, timezone.utc)
    lower = cutoff - timedelta(days=30)
    counts = Counter()
    with NamedTemporaryFile(prefix=".operational-seed-", dir=destination.parent) as temp:
        temporary = Path(temp.name)
        with sqlite3.connect(temporary) as db:
            db.execute("""CREATE TABLE events (
                identity TEXT PRIMARY KEY, flight_date TEXT NOT NULL, arrival_at TEXT NOT NULL,
                simulated_available_at TEXT NOT NULL, instance TEXT NOT NULL,
                outcome TEXT NOT NULL, label TEXT NOT NULL
            )""")
            for raw in iter_csv(paths):
                counts["source_rows"] += 1
                if counts["source_rows"] > max_source_rows:
                    raise ValueError("Seed source-row limit exceeded")
                try:
                    day_text = _one(raw, "FL_DATE", ("FlightDate",))
                    day = date.fromisoformat(day_text)
                    if day.isoformat() != day_text:
                        raise ValueError("Noncanonical flight date")
                except (TypeError, ValueError):
                    counts["invalid_date"] += 1
                    continue
                if not date(2022, 1, 1) <= day < min(as_of, date(2023, 10, 1)):
                    counts["outside_development_or_cutoff"] += 1
                    continue
                label, reason = severity(canonical_row(raw, config))
                if reason:
                    counts["excluded_" + reason] += 1
                    continue
                instance = _request_row(raw, config, counts)
                outcome = _outcome(raw, counts)
                events, _, exclusions = received_events([{
                    "instance": instance, "outcome": outcome, "label": label,
                    "received_at": utc_timestamp(cutoff),
                }], "live", config, zones)
                if not events:
                    for name, count in exclusions.items():
                        counts["history_" + name] += count
                    continue
                event = events[0]
                arrival = event.arrival.arrived_at.astimezone(timezone.utc)
                available = max(datetime.combine(day + timedelta(days=1), time.min, timezone.utc)
                                + timedelta(hours=12), arrival + timedelta(microseconds=1))
                if not lower <= arrival < cutoff or available >= cutoff:
                    counts["outside_available_window"] += 1
                    continue
                try:
                    db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", (
                        event.outcome.identity, day.isoformat(), utc_timestamp(arrival),
                        utc_timestamp(available), json.dumps(instance, sort_keys=True, allow_nan=False),
                        json.dumps(outcome, sort_keys=True, allow_nan=False), label,
                    ))
                except sqlite3.IntegrityError as exc:
                    raise ValueError("Duplicate historical flight identity in seed") from exc
                counts["seeded"] += 1
            if not counts["seeded"]:
                raise ValueError("No eligible history events were found")
            if sources != {path.name: file_sha256(path) for path in paths}:
                raise ValueError("Seed inputs changed during construction")
            db.execute("CREATE INDEX events_arrival ON events(arrival_at)")
            metadata = {
                "version": 1, "kind": "simulated_bts_operational_seed",
                "as_of": utc_timestamp(cutoff), "availability": "simulated_day_end_and_arrival",
                "trusted_report_sha256": trusted_report_sha256,
                "feature_config_sha256": fingerprint(config),
                "airport_timezone_sha256": zones.sha256,
                "source_sha256": sources, "counts": dict(counts),
            }
            db.execute("CREATE TABLE seed_metadata (metadata TEXT NOT NULL)")
            db.execute("INSERT INTO seed_metadata VALUES (?)",
                       (json.dumps(metadata, sort_keys=True, allow_nan=False),))
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("History seed failed integrity validation")
        os.link(temporary, destination)
    return {"sha256": file_sha256(destination), "metadata": metadata}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--trusted-report-sha256", required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--data", nargs="+", type=Path, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--max-source-rows", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    _, config, report = load_candidate(args.candidate, trusted_report_sha256=args.trusted_report_sha256)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=report["airport_timezone_sha256"])
    result = build_seed(args.data, args.output, config, zones, as_of=args.as_of,
                        trusted_report_sha256=args.trusted_report_sha256, max_source_rows=args.max_source_rows)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
