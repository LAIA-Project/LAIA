"""Experiment with persisted, already-verified operational event decoding.

This codec is not connected to the operational store, serving, or a release.
Its input must come from the trusted callback-validation path.
"""
from collections import Counter
from contextlib import closing
from copy import deepcopy
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from laia_flights.features import fingerprint
from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation
from laia_flights.features.historical_rates import Flight
from laia_flights.monitoring.store import LEADERBOARD_MODES, parse_source_request_id, utc_timestamp
from laia_operational.availability import ReceivedOutcome
from laia_operational.context import OperationalDeparture
from laia_operational.ingestion import received_events
from laia_operational.ledger import _encoded
from laia_operational.priors import OperationalArrival


class MaterializedEventCodec:
    """Persist validated event fields and reconstruct them without schedule inference."""

    def __init__(self, *, config, timezones):
        self.config = deepcopy(config)
        self.timezones = timezones
        self.config_sha256 = fingerprint(self.config)

    def encode(self, row, mode):
        arrivals, departures, counts = received_events([row], mode, self.config, self.timezones)
        if counts != {"usable": 1} or len(arrivals) != 1 or len(departures) != 1:
            raise ValueError(f"Cannot materialize an unusable event: {counts}")
        observed, departed = arrivals[0], departures[0]
        flight = observed.arrival.flight
        data = {
            "version": 1, "config_sha256": self.config_sha256,
            "timezone_sha256": self.timezones.sha256, "mode": mode,
            "identity": flight.identity, "origin": flight.origin, "destination": flight.destination,
            "scheduled_at": flight.scheduled_at.isoformat(), "timezone": self.timezones.zones[flight.origin],
            "duration": flight.predicted_duration, "carrier": observed.arrival.carrier,
            "arrived_at": observed.arrival.arrived_at.isoformat(), "arrival_delay": observed.arrival.arrival_delay,
            "label": row["label"],
            "departed_at": departed.departure.departed_at.isoformat(),
            "departure_delay": departed.departure.departure_delay,
            "received_at": observed.outcome.received_at.isoformat(),
        }
        return _encoded(data)

    def decode(self, encoded_rows, mode):
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        arrivals, departures, counts, seen = [], [], Counter(), {}
        for encoded in encoded_rows:
            data = json.loads(encoded)
            if (data["version"] != 1 or data["config_sha256"] != self.config_sha256
                    or data["timezone_sha256"] != self.timezones.sha256 or data["mode"] != mode
                    or self.timezones.zones.get(data["origin"]) != data["timezone"]):
                raise ValueError("Materialized event provenance does not match")
            stored_schedule = datetime.fromisoformat(data["scheduled_at"])
            if stored_schedule.tzinfo is None or stored_schedule.utcoffset() is None:
                raise ValueError("Materialized schedule must have a timezone")
            schedule = stored_schedule.astimezone(ZoneInfo(data["timezone"]))
            if schedule.isoformat() != data["scheduled_at"]:
                raise ValueError("Materialized schedule conflicts with its timezone")
            flight = Flight(data["identity"], data["origin"], data["destination"], schedule, data["duration"])
            arrived_at = datetime.fromisoformat(data["arrived_at"])
            departed_at = datetime.fromisoformat(data["departed_at"])
            receipt = datetime.fromisoformat(data["received_at"])
            outcome = ReceivedOutcome(mode, flight.identity, flight.day, receipt, arrived_at)
            arrival = ArrivalObservation(flight, data["carrier"], arrived_at, arrived_at, data["arrival_delay"])
            if arrival.label != data["label"]:
                raise ValueError("Materialized label conflicts with arrival delay")
            departure = DepartureObservation(flight, departed_at, departed_at, data["departure_delay"])
            previous = seen.get(flight.identity)
            if previous is not None:
                if previous != (arrival, departure):
                    raise ValueError("Conflicting outcomes for the same flight identity")
                counts["duplicate_flight"] += 1
                continue
            seen[flight.identity] = (arrival, departure)
            arrivals.append(OperationalArrival(outcome, arrival))
            departures.append(OperationalDeparture(outcome, departure))
            counts["usable"] += 1
        return arrivals, departures, dict(counts)


class MaterializedEventStore:
    """Isolated prototype database; never open a production operational store."""

    def __init__(self, path, *, config, timezones, max_events):
        if type(max_events) is not int or max_events < 1:
            raise ValueError("A positive event capacity is required")
        if not str(path) or str(path) == ":memory:" or str(path).startswith("file:"):
            raise ValueError("A filesystem database path is required")
        self.path = Path(path)
        self.codec = MaterializedEventCodec(config=config, timezones=timezones)
        self.max_events = max_events
        expected = {"prototype_metadata", "prototype_requests", "prototype_events"}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )}
            if tables and tables != expected:
                raise ValueError("Not an isolated materialized-event prototype database")
            if not tables:
                db.execute("CREATE TABLE prototype_metadata (config_sha256 TEXT NOT NULL, timezone_sha256 TEXT NOT NULL)")
                db.execute("""CREATE TABLE prototype_requests (
                    mode TEXT NOT NULL, source_request_id TEXT NOT NULL, sequence INTEGER NOT NULL UNIQUE,
                    PRIMARY KEY (mode, source_request_id))""")
                db.execute("""CREATE TABLE prototype_events (
                    mode TEXT NOT NULL, source_request_id TEXT NOT NULL, position INTEGER NOT NULL,
                    sequence INTEGER NOT NULL, flight_date TEXT NOT NULL, available_at TEXT NOT NULL,
                    arrival_at TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL,
                    PRIMARY KEY (mode, source_request_id, position))""")
                db.execute("CREATE INDEX prototype_arrival ON prototype_events(mode, arrival_at)")
                db.execute("INSERT INTO prototype_metadata VALUES (?, ?)",
                           (self.codec.config_sha256, timezones.sha256))
            metadata = db.execute("SELECT config_sha256, timezone_sha256 FROM prototype_metadata").fetchall()
            if metadata != [(self.codec.config_sha256, timezones.sha256)]:
                raise ValueError("Materialized prototype configuration or timezone differs")
            db.execute("CREATE INDEX IF NOT EXISTS prototype_receipt_order "
                       "ON prototype_events(mode, available_at, sequence, position)")

    @staticmethod
    def _digest(values):
        return hashlib.sha256(_encoded(values).encode()).hexdigest()

    def put_many(self, mode, entries):
        """Insert a whole validated batch or none; never prune on capacity pressure."""
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        prepared = []
        for sequence, row in entries:
            if type(sequence) is not int or sequence < 1 or type(row["position"]) is not int or row["position"] < 0:
                raise ValueError("A positive sequence and nonnegative position are required")
            source = parse_source_request_id(row["request_id"])
            payload = self.codec.encode(row, mode)
            arrivals, _, _ = self.codec.decode([payload], mode)
            event = arrivals[0]
            values = (mode, source, row["position"], sequence, event.outcome.flight_date.isoformat(),
                      utc_timestamp(event.outcome.received_at), utc_timestamp(event.arrival.arrived_at), payload)
            prepared.append((*values, self._digest(values)))

        inserted = duplicates = 0
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute("SELECT COUNT(*) FROM prototype_events").fetchone()[0]
            for entry in prepared:
                current = db.execute(
                    "SELECT sequence FROM prototype_requests WHERE mode=? AND source_request_id=?", entry[:2],
                ).fetchone()
                if current is None:
                    db.execute("INSERT INTO prototype_requests VALUES (?, ?, ?)", (entry[0], entry[1], entry[3]))
                elif current[0] != entry[3]:
                    raise ValueError("Request sequence conflicts with existing history")
                existing = db.execute(
                    "SELECT mode, source_request_id, position, sequence, flight_date, available_at, "
                    "arrival_at, payload, digest FROM prototype_events INDEXED BY prototype_receipt_order "
                    "WHERE mode=? AND source_request_id=? AND position=?", entry[:3],
                ).fetchone()
                if existing is not None:
                    if existing != entry:
                        raise ValueError("Materialized event conflicts with existing history")
                    duplicates += 1
                else:
                    if count >= self.max_events:
                        raise ValueError("Materialized event capacity exceeded")
                    db.execute("INSERT INTO prototype_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", entry)
                    count += 1
                    inserted += 1
        return {"inserted": inserted, "duplicates": duplicates}

    def read(self, mode, flight_date, received_before, *, max_rows,
             earliest_event_at=None, latest_event_at=None):
        """Apply the original receipt/date/event boundaries before decoding."""
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        if type(flight_date) is not date or type(max_rows) is not int or max_rows < 1:
            raise ValueError("A flight date and positive history-row limit are required")
        receipt = utc_timestamp(received_before)
        lower = utc_timestamp(earliest_event_at) if earliest_event_at is not None else "0001-01-01"
        upper = utc_timestamp(latest_event_at) if latest_event_at is not None else "9999-12-31"
        if lower >= upper:
            raise ValueError("Event-time bounds must be increasing")
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                "SELECT mode, source_request_id, position, sequence, flight_date, available_at, "
                "arrival_at, payload, digest FROM prototype_events "
                "WHERE mode=? AND available_at<? AND flight_date<? AND arrival_at>=? AND arrival_at<? "
                "ORDER BY available_at, sequence, position LIMIT ?",
                (mode, receipt, flight_date.isoformat(), lower, upper, max_rows + 1),
            ).fetchall()
        if len(rows) > max_rows:
            raise ValueError("Received history exceeds the configured row limit")
        if any(self._digest(row[:-1]) != row[-1] for row in rows):
            raise ValueError("Materialized event integrity check failed")
        return self.codec.decode([row[-2] for row in rows], mode)
