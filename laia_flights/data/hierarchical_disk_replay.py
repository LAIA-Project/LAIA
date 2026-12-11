"""Disk-indexed context for bounded point-in-time hierarchical research."""
from collections import Counter
from datetime import timedelta
import hashlib
import json
import math
import sqlite3

from laia_flights.data import canonical_row, severity
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.data.historical_rates import (
    UnverifiableHistorySchedule, _one_value, prepare_history_row, prepare_scheduled_history_flight,
)
from laia_flights.data.hierarchical_replay import prepare_bts_replay
from laia_flights.features import input_fields
from laia_flights.features.hierarchical_priors import _utc
from laia_flights.features.historical_rates import NaturalHistoryStore, UnverifiableArrivalTime
from laia_flights.monitoring.identity import ALIASES, IDENTITY_FIELDS, IneligibleFlight


_EVENT_FIELDS = {
    "DEP_DELAY", "DepDelay", "ACTUAL_ELAPSED_TIME", "ActualElapsedTime", "ARR_TIME", "ArrTime",
}


def _retained_fields(config):
    fields = set(_EVENT_FIELDS)
    for name in IDENTITY_FIELDS:
        fields.add(name)
        fields.update(ALIASES[name])
    required = set(input_fields(config)) | {
        "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "ARR_DELAY", "CANCELLED", "DIVERTED",
    }
    for name in required:
        spec = config["fields"][name]
        fields.add(name)
        fields.update(spec.get("aliases", []))
    return fields


class IndexedBTSReplay:
    """Index complete source context on disk; query only events relevant to each batch.

    The index must be created at a new path and is not resumable. An incomplete
    index is never accepted for feature construction.
    """

    def __init__(self, path, config, timezones, *, history_start, history_end,
                 schedule_publication_at, max_source_rows):
        if path.exists() or path.is_symlink():
            raise FileExistsError("Replay index path already exists")
        if not isinstance(timezones, AirportTimezones):
            raise ValueError("A verified airport timezone mapping is required")
        if type(max_source_rows) is not int or max_source_rows < 1:
            raise ValueError("A positive source-row budget is required")
        _utc(schedule_publication_at)
        self.path = path
        self.config = config
        self.timezones = timezones
        self.history_start = history_start
        self.history_end = history_end
        self.schedule_publication_at = schedule_publication_at
        self.max_source_rows = max_source_rows
        self.complete = False
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE flights (
            seq INTEGER PRIMARY KEY, identity TEXT NOT NULL, raw TEXT NOT NULL,
            scheduled_departure INTEGER NOT NULL, scheduled_arrival INTEGER NOT NULL,
            actual_departure INTEGER, actual_arrival INTEGER
        )""")

    @classmethod
    def open_readonly(cls, path, config, timezones, *, history_start, history_end,
                      schedule_publication_at, max_source_rows):
        """Open an existing index; callers must verify reconstructed partition hashes."""
        if not path.is_file() or path.is_symlink():
            raise ValueError("An existing non-symlink replay index is required")
        if not isinstance(timezones, AirportTimezones):
            raise ValueError("A verified airport timezone mapping is required")
        if type(max_source_rows) is not int or max_source_rows < 1:
            raise ValueError("A positive source-row budget is required")
        _utc(schedule_publication_at)
        result = cls.__new__(cls)
        result.path = path
        result.config = config
        result.timezones = timezones
        result.history_start = history_start
        result.history_end = history_end
        result.schedule_publication_at = schedule_publication_at
        result.max_source_rows = max_source_rows
        result.db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        result.complete = True
        return result

    def flight(self, identity):
        """Resolve a saved target identity back to its indexed schedule."""
        if not self.complete:
            raise ValueError("Replay index is incomplete")
        row = self.db.execute("SELECT raw FROM flights WHERE identity = ?", (identity,)).fetchone()
        if row is None:
            raise ValueError("Target is absent from the source index")
        return prepare_scheduled_history_flight(
            json.loads(row[0]), config=self.config, origin_timezones=self.timezones.zones,
            history_start=self.history_start, history_end=self.history_end,
        )

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def ingest(self, rows, *, on_eligible=None, on_progress=None):
        """Index all source rows and optionally observe each eligible flight."""
        if self.complete:
            raise ValueError("Replay index has already been completed")
        options = dict(config=self.config, origin_timezones=self.timezones.zones,
                       history_start=self.history_start, history_end=self.history_end)
        fields = _retained_fields(self.config)
        digest = hashlib.sha256()
        counts = Counter()
        us = NaturalHistoryStore._us
        for raw in rows:
            counts["source_rows"] += 1
            if counts["source_rows"] > self.max_source_rows:
                raise ValueError("BTS replay exceeded its source-row budget")
            encoded = json.dumps(raw, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                                 allow_nan=False).encode("utf-8")
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
            try:
                flight = prepare_scheduled_history_flight(raw, **options)
            except UnverifiableHistorySchedule:
                counts["invalid_schedule"] += 1
                continue
            value = _one_value(raw, ("DEP_DELAY", "DepDelay"))
            try:
                delay = float(value)
            except (TypeError, ValueError):
                delay = float("nan")
            if math.isfinite(delay):
                departed = _utc(flight.scheduled_at) + timedelta(minutes=delay)
            else:
                counts["invalid_departure_delay"] += 1
                departed = None

            canonical = canonical_row(raw, self.config)
            label, reason = severity(canonical)
            observed = None
            if reason:
                counts[f"outcome_{reason}"] += 1
            else:
                try:
                    observed = prepare_history_row(raw, **options)
                except IneligibleFlight:
                    counts["ineligible"] += 1
                except UnverifiableArrivalTime:
                    counts["unverifiable_arrival"] += 1
            if observed is not None and _utc(observed.available_at) != _utc(observed.outcome_at):
                raise ValueError("Indexed replay requires simulated receipt at arrival")
            retained = {name: raw[name] for name in fields if name in raw}
            self.db.execute(
                "INSERT INTO flights VALUES (?, ?, ?, ?, ?, ?, ?)",
                (counts["source_rows"], flight.identity,
                 json.dumps(retained, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                            allow_nan=False),
                 us(flight.scheduled_at),
                 us(_utc(flight.scheduled_at) + timedelta(minutes=flight.predicted_duration)),
                 None if departed is None else us(departed),
                 None if observed is None else us(observed.outcome_at)),
            )
            if observed is not None and on_eligible is not None:
                on_eligible(raw, flight, observed, label)
            if counts["source_rows"] % 25000 == 0:
                self.db.commit()
            if on_progress is not None and counts["source_rows"] % 500000 == 0:
                on_progress(counts["source_rows"])
        self.db.commit()
        self.db.execute("CREATE UNIQUE INDEX flights_identity ON flights(identity)")
        for column in ("scheduled_departure", "scheduled_arrival", "actual_departure", "actual_arrival"):
            self.db.execute(f"CREATE INDEX flights_{column} ON flights({column})")
        self.db.commit()
        self.complete = True
        return {
            "counts": dict(counts),
            "source_rows_sha256": digest.hexdigest(),
            "source_hash_kind": "ordered_canonical_rows_v1",
        }

    def prepare_batch(self, targets, *, max_context_rows):
        """Reproduce in-memory features using all events relevant to these targets.

        Each target is a previously indexed scheduled ``Flight``. Arrival
        windows are selected by actual event time, not scheduled flight date.
        """
        if not self.complete:
            raise ValueError("Replay index is incomplete")
        if not targets or type(max_context_rows) is not int or max_context_rows < 1:
            raise ValueError("A nonempty target batch and context-row limit are required")
        identities = [flight.identity for flight in targets]
        if len(identities) != len(set(identities)):
            raise ValueError("Target batch contains duplicate identities")
        for flight in targets:
            indexed = self.flight(flight.identity)
            if indexed != flight or indexed.scheduled_at.isoformat() != flight.scheduled_at.isoformat():
                raise ValueError("Target conflicts with the indexed schedule")
        utc = [_utc(flight.scheduled_at) for flight in targets]
        cutoff_min = min(utc) - timedelta(hours=2)
        cutoff_max = max(utc) - timedelta(hours=2)
        arrivals = [time + timedelta(minutes=flight.predicted_duration)
                    for time, flight in zip(utc, targets, strict=True)]
        schedule_start = min(*utc, *arrivals) - timedelta(hours=1)
        schedule_end = max(*utc, *arrivals) + timedelta(hours=1)
        us = NaturalHistoryStore._us
        query = """SELECT raw FROM flights
                   WHERE (actual_arrival >= ? AND actual_arrival < ?)
                      OR (actual_departure >= ? AND actual_departure < ?)
                      OR (scheduled_departure >= ? AND scheduled_departure < ?)
                      OR (scheduled_arrival >= ? AND scheduled_arrival < ?)
                   ORDER BY seq"""
        parameters = (
            us(cutoff_min - timedelta(days=30)), us(cutoff_max),
            us(cutoff_min - timedelta(hours=2)), us(cutoff_max),
            us(schedule_start), us(schedule_end),
            us(schedule_start), us(schedule_end),
        )
        rows = (json.loads(row[0]) for row in self.db.execute(query, parameters))
        return prepare_bts_replay(
            rows, self.config, self.timezones, history_start=self.history_start,
            history_end=self.history_end, schedule_publication_at=self.schedule_publication_at,
            max_source_rows=max_context_rows, target_identities=identities,
        )
