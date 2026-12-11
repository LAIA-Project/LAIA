"""Point-in-time historical severity rates for natural-population inputs.

This research foundation is not connected to training or serving. Callers must
establish source provenance and eligibility, and identify simulated timestamps.
"""
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import tempfile
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from laia_flights.features import load_config, parse_value

CLASSES = ("on_time", "moderate_delay", "severe_delay")
Group = Literal["route", "route_time", "route_weekday", "route_month", "route_joint"]
GROUPS = frozenset(("route", "route_time", "route_weekday", "route_month", "route_joint"))


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A timezone-aware timestamp is required")
    return value.astimezone(timezone.utc)


@lru_cache(maxsize=1)
def _input_fields() -> dict:
    return load_config()["fields"]


class AmbiguousLocalDeparture(ValueError):
    """A local departure corresponds to more than one UTC instant."""


class UnverifiableArrivalTime(ValueError):
    """Actual-arrival data cannot establish a trustworthy availability time."""


def _local_departure_candidates(scheduled_local: datetime, timezone_name: str) -> tuple[datetime, ...]:
    if (not isinstance(scheduled_local, datetime) or scheduled_local.tzinfo is not None
            or scheduled_local.second or scheduled_local.microsecond):
        raise ValueError("Scheduled local departure must be naive and have minute precision")
    if not isinstance(timezone_name, str) or not timezone_name or timezone_name != timezone_name.strip():
        raise ValueError("An origin timezone is required")
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown origin timezone") from exc
    valid: dict[datetime, datetime] = {}
    for fold in (0, 1):
        candidate = scheduled_local.replace(tzinfo=zone, fold=fold)
        instant = candidate.astimezone(timezone.utc)
        if instant.astimezone(zone).replace(tzinfo=None) == scheduled_local:
            valid.setdefault(instant, candidate)
    if not valid:
        raise ValueError("Scheduled local departure does not exist in this timezone")
    return tuple(valid[key] for key in sorted(valid))


def local_departure(scheduled_local: datetime, timezone_name: str) -> datetime:
    """Resolve an origin-local schedule without guessing DST gaps or folds."""
    candidates = _local_departure_candidates(scheduled_local, timezone_name)
    if len(candidates) != 1:
        raise AmbiguousLocalDeparture("Scheduled local departure is ambiguous in this timezone")
    return candidates[0]


def resolve_ambiguous_departure(
    scheduled_local: datetime,
    origin_timezone: str,
    destination_timezone: str,
    *,
    arrival_clock: int,
    elapsed_minutes: float,
) -> datetime:
    """Resolve a DST fold using only a uniquely consistent published schedule."""
    candidates = _local_departure_candidates(scheduled_local, origin_timezone)
    if len(candidates) != 2:
        raise ValueError("Schedule inference requires an ambiguous departure")
    if (type(arrival_clock) is not int or not 0 <= arrival_clock <= 2359
            or arrival_clock % 100 >= 60):
        raise ValueError("Invalid scheduled arrival clock")
    try:
        valid_elapsed = (type(elapsed_minutes) in (int, float) and math.isfinite(elapsed_minutes)
                         and elapsed_minutes > 0 and int(elapsed_minutes) == elapsed_minutes)
    except OverflowError:
        valid_elapsed = False
    if not valid_elapsed:
        raise ValueError("Scheduled elapsed time must be positive whole minutes")
    if (not isinstance(destination_timezone, str) or not destination_timezone
            or destination_timezone != destination_timezone.strip()):
        raise ValueError("A destination timezone is required")
    try:
        destination = ZoneInfo(destination_timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown destination timezone") from exc
    matches = []
    for candidate in candidates:
        try:
            arrival = (_utc(candidate) + timedelta(minutes=elapsed_minutes)).astimezone(destination)
        except OverflowError as exc:
            raise ValueError("Scheduled timing is outside the supported range") from exc
        if arrival.hour * 100 + arrival.minute == arrival_clock:
            matches.append(candidate)
    if len(matches) != 1:
        raise AmbiguousLocalDeparture("Ambiguous departure has no unique consistent schedule")
    return matches[0]


@dataclass(frozen=True)
class Flight:
    """A stable flight identity and scheduled origin-local context."""

    identity: str
    origin: str
    destination: str
    scheduled_at: datetime
    predicted_duration: float | None = None

    def __post_init__(self):
        if not isinstance(self.identity, str) or not self.identity or self.identity != self.identity.strip():
            raise ValueError("A stable nonempty flight identity is required")
        _utc(self.scheduled_at)
        if self.scheduled_at.second or self.scheduled_at.microsecond:
            raise ValueError("Scheduled departure must have minute precision")
        fields = _input_fields()
        parse_value(self.origin, fields["ORIGIN"])
        parse_value(self.destination, fields["DEST"])
        if self.predicted_duration is not None:
            try:
                valid_duration = (type(self.predicted_duration) in (int, float)
                                  and math.isfinite(self.predicted_duration)
                                  and self.predicted_duration > 0)
            except OverflowError:
                valid_duration = False
            if not valid_duration:
                raise ValueError("Scheduled flight duration must be positive and finite")

    @property
    def day(self) -> date:
        return self.scheduled_at.date()

    @property
    def time_bucket(self) -> int:
        return self.scheduled_at.hour // 6

    @property
    def departure_minutes(self) -> int:
        return self.scheduled_at.hour * 60 + self.scheduled_at.minute


@dataclass(frozen=True)
class LabeledFlight:
    """One eligible flight with an explicit observed or simulated availability."""

    flight: Flight
    label: str
    outcome_at: datetime
    available_at: datetime


@dataclass(frozen=True)
class FitSupervision:
    admitted: tuple[LabeledFlight, ...]
    unavailable_count: int


def supervision_at_fit(records: Iterable[LabeledFlight], *, fit_at: datetime) -> FitSupervision:
    """Keep only training labels received strictly before the model fit."""
    boundary = _utc(fit_at)
    admitted = []
    unavailable = 0
    identities: set[str] = set()
    for item in records:
        scheduled = _utc(item.flight.scheduled_at)
        if scheduled >= boundary:
            raise ValueError("Training flight must depart before the fit boundary")
        if item.flight.identity in identities:
            raise ValueError("Duplicate training flight identity")
        identities.add(item.flight.identity)
        if item.label not in CLASSES:
            raise ValueError("Unknown severity label")
        outcome, available = _utc(item.outcome_at), _utc(item.available_at)
        if outcome > available:
            raise ValueError("Label availability cannot precede the outcome")
        if available < boundary:
            admitted.append(item)
        else:
            unavailable += 1
    return FitSupervision(tuple(admitted), unavailable)


@dataclass(frozen=True)
class LocalDateSupervision:
    fit_at: datetime
    admitted: tuple[LabeledFlight, ...]
    departures_at_or_after_fit: int
    unavailable_count: int


def local_date_supervision(
    training: Iterable[LabeledFlight],
    holdout: Iterable[Flight],
    *,
    holdout_start: date,
    holdout_end: date,
) -> LocalDateSupervision:
    """Set one global fit time from the complete local-date holdout population.

    Holdout must contain all valid scheduled flights before outcome eligibility
    checks or sampling. Labels are neither accepted nor inspected here.
    """
    if (type(holdout_start) is not date or type(holdout_end) is not date
            or holdout_start >= holdout_end):
        raise ValueError("A valid local-date holdout interval is required")
    seen: set[str] = set()
    fit_at: datetime | None = None
    for flight in holdout:
        if not holdout_start <= flight.day < holdout_end:
            raise ValueError("Holdout flight is outside its local-date interval")
        if flight.identity in seen:
            raise ValueError("Duplicate flight identity in fold")
        seen.add(flight.identity)
        scheduled = _utc(flight.scheduled_at)
        fit_at = scheduled if fit_at is None else min(fit_at, scheduled)
    if fit_at is None:
        raise ValueError("The complete holdout population must not be empty")
    candidates = []
    after_fit = 0
    for item in training:
        flight = item.flight
        if flight.day >= holdout_start:
            raise ValueError("Training flight must precede the local-date holdout")
        if flight.identity in seen:
            raise ValueError("Duplicate flight identity in fold")
        seen.add(flight.identity)
        if _utc(flight.scheduled_at) >= fit_at:
            after_fit += 1
        else:
            candidates.append(item)
    supervised = supervision_at_fit(candidates, fit_at=fit_at)
    return LocalDateSupervision(fit_at, supervised.admitted, after_fit, supervised.unavailable_count)


def simulate_arrival_label(
    flight: Flight,
    label: str,
    *,
    departure_delay_minutes: float,
    actual_elapsed_minutes: float,
) -> LabeledFlight:
    """Simulate receipt on arrival using a caller-verified scheduled instant.

    Departure delay and elapsed duration are outcome data for the history
    builder only, never predictors for the same flight. The caller must
    resolve the origin's timezone, DST and data provenance before calling.
    """
    if label not in CLASSES:
        raise ValueError("Unknown severity label")
    for value in (departure_delay_minutes, actual_elapsed_minutes):
        try:
            valid = type(value) in (int, float) and math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError("Flight durations must be finite numbers")
    if actual_elapsed_minutes <= 0:
        raise ValueError("Actual elapsed duration must be positive")
    try:
        departure = _utc(flight.scheduled_at) + timedelta(minutes=departure_delay_minutes)
        arrival = departure + timedelta(minutes=actual_elapsed_minutes)
    except OverflowError as exc:
        raise ValueError("Flight timing is outside the supported range") from exc
    return LabeledFlight(flight, label, arrival, arrival)


def observed_arrival_label(
    flight: Flight,
    label: str,
    *,
    departure_delay_minutes: float,
    actual_elapsed_minutes: float,
    actual_arrival_clock: int,
    destination_timezone: str,
) -> LabeledFlight:
    """Resolve BTS ground-truth arrival into UTC and verify its destination-local clock."""
    if label not in CLASSES:
        raise ValueError("Unknown severity label")
    if type(actual_arrival_clock) is int and actual_arrival_clock == 2400:
        actual_arrival_clock = 0
    if (type(actual_arrival_clock) is not int or not 0 <= actual_arrival_clock <= 2359
            or actual_arrival_clock % 100 >= 60):
        raise UnverifiableArrivalTime("Invalid actual arrival clock")
    if not isinstance(destination_timezone, str) or not destination_timezone.strip():
        raise ValueError("A destination timezone is required")
    try:
        destination = ZoneInfo(destination_timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown destination timezone") from exc
    for value in (departure_delay_minutes, actual_elapsed_minutes):
        try:
            valid = type(value) in (int, float) and math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise UnverifiableArrivalTime("Flight durations must be finite numbers")
    if actual_elapsed_minutes <= 0:
        raise UnverifiableArrivalTime("Actual elapsed duration must be positive")
    try:
        departure = _utc(flight.scheduled_at) + timedelta(minutes=departure_delay_minutes)
        arrival = departure + timedelta(minutes=actual_elapsed_minutes)
    except OverflowError as exc:
        raise UnverifiableArrivalTime("Flight timing is outside the supported range") from exc
    local_arrival = arrival.astimezone(destination)
    if local_arrival.hour * 100 + local_arrival.minute != actual_arrival_clock:
        raise UnverifiableArrivalTime("Actual arrival clock conflicts with destination-local ground truth")
    return LabeledFlight(flight, label, arrival, arrival)


@dataclass(frozen=True)
class Rate:
    probabilities: tuple[float, float, float] | None
    count: int
    level: str


@dataclass(frozen=True)
class Prediction:
    flight: Flight
    requested_at: datetime


@dataclass(frozen=True)
class FoldRate:
    rate: Rate
    snapshot_sha256: str


@dataclass(frozen=True)
class FoldRates:
    training: tuple[FoldRate, ...]
    holdout: tuple[FoldRate, ...]


@dataclass(frozen=True)
class NaturalHistoryEstimate:
    probabilities: tuple[float, float, float] | None
    count: int
    level: str
    snapshot_sha256: str


class NaturalHistoryStore:
    """SQLite-backed natural-population history for scalable point-in-time estimates."""

    def __init__(self, *, availability_source: str, _directory: Path | None = None):
        _validate_source(availability_source)
        self.availability_source = availability_source
        self._temp = tempfile.NamedTemporaryFile(
            prefix="laia-history-", suffix=".sqlite3", dir=_directory, delete=False)
        self._temp.close()
        try:
            self._db = sqlite3.connect(self._temp.name)
            self._db.execute("PRAGMA temp_store=FILE")
            self._db.execute(
                """CREATE TABLE history (
                       identity TEXT PRIMARY KEY,
                       available_us INTEGER NOT NULL,
                       scheduled_us INTEGER NOT NULL,
                       origin TEXT NOT NULL,
                       destination TEXT NOT NULL,
                       weekday INTEGER NOT NULL,
                       month INTEGER NOT NULL,
                       time_bucket INTEGER NOT NULL,
                       label TEXT NOT NULL,
                       departure_minutes INTEGER NOT NULL,
                       predicted_duration REAL
                   ) WITHOUT ROWID"""
            )
            self._db.execute("CREATE INDEX history_available ON history(available_us)")
            self._db.execute("CREATE INDEX history_route ON history(origin, destination)")
        except BaseException:
            self.close()
            raise
        self._count = 0

    @classmethod
    def _open_readonly(cls, path: Path, *, availability_source: str):
        _validate_source(availability_source)
        store = cls.__new__(cls)
        store.availability_source = availability_source
        store._db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        store._count = 0
        return store

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        if getattr(self, "_db", None) is not None:
            self._db.close()
            self._db = None
        path = getattr(self, "_temp", None)
        if path is not None:
            try:
                import os
                os.unlink(path.name)
            except FileNotFoundError:
                pass
            self._temp = None

    @staticmethod
    def _us(value: datetime) -> int:
        utc = _utc(value)
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return int((utc - epoch).total_seconds() * 1_000_000)

    @property
    def count(self) -> int:
        return self._count

    def add(self, item: LabeledFlight) -> None:
        if not isinstance(item, LabeledFlight):
            raise ValueError("Natural history requires a labeled flight")
        flight = item.flight
        available = _utc(item.available_at)
        outcome = _utc(item.outcome_at)
        scheduled = _utc(flight.scheduled_at)
        if outcome > available:
            raise ValueError("Label availability cannot precede the outcome")
        if item.label not in CLASSES:
            raise ValueError("Unknown severity label")
        record = (flight.identity, self._us(available), self._us(scheduled), flight.origin,
                  flight.destination, flight.day.isoweekday(), flight.day.month,
                  flight.time_bucket, item.label, flight.departure_minutes,
                  flight.predicted_duration)
        try:
            cursor = self._db.execute(
                "INSERT INTO history VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", record)
        except sqlite3.IntegrityError as exc:
            raise ValueError("Duplicate historical flight identity") from exc
        if cursor.rowcount != 1:
            raise ValueError("Duplicate historical flight identity")
        self._count += 1

    def batch_probabilities(
        self,
        requests: list[tuple[Flight, datetime]],
        *,
        sigma_time: float = 60.0,
        sigma_duration: float = 20.0,
        m: float = 10.0,
    ) -> list[tuple[float, float, float] | None]:
        """Estimate ordered targets while admitting labels strictly before each cutoff."""
        from laia_flights.features.probabilistic_history import KernelHistoryIndex

        if not isinstance(requests, list):
            raise ValueError("Historical requests must be a list")
        if any(not isinstance(request, tuple) or len(request) != 2
               or not isinstance(request[0], Flight) for request in requests):
            raise ValueError("Each historical request requires a flight and cutoff")
        if not requests:
            return []
        index = KernelHistoryIndex()
        cursor = self._db.execute(
            "SELECT available_us, identity, origin, destination, weekday, month, "
            "departure_minutes, predicted_duration, label "
            "FROM history ORDER BY available_us, identity")
        next_row = cursor.fetchone()
        ordered = sorted((self._us(cutoff), position, target)
                         for position, (target, cutoff) in enumerate(requests))
        results: list[tuple[float, float, float] | None] = [None] * len(requests)
        for cutoff_us, position, target in ordered:
            while next_row is not None and next_row[0] < cutoff_us:
                if next_row[7] is None:
                    raise ValueError("Historical flight is missing scheduled duration")
                index.add(dict(
                    identity=next_row[1], origin=next_row[2], destination=next_row[3],
                    day_of_week=next_row[4] - 1, month=next_row[5],
                    departure_minutes=next_row[6], predicted_duration=next_row[7],
                    label=next_row[8],
                ))
                next_row = cursor.fetchone()
            if target.predicted_duration is None:
                raise ValueError("Target flight is missing scheduled duration")
            query = dict(
                identity=target.identity, origin=target.origin, destination=target.destination,
                day_of_week=target.day.weekday(), month=target.day.month,
                departure_minutes=target.departure_minutes,
                predicted_duration=target.predicted_duration,
            )
            results[position] = index.estimate(
                query, sigma_time=sigma_time, sigma_duration=sigma_duration, m=m,
                exclude_identity=target.identity)
        return results

    def batch_estimates(
        self,
        requests: list[tuple[Flight, datetime]],
        *,
        alpha: float,
        min_support: int,
    ) -> list[dict[str, object]]:
        """Return route and route/coarse-time estimates by forward chaining."""
        if not isinstance(requests, list):
            raise ValueError("Historical requests must be a list")
        try:
            valid_alpha = type(alpha) in (int, float) and math.isfinite(alpha) and alpha > 0
        except OverflowError:
            valid_alpha = False
        if not valid_alpha:
            raise ValueError("Smoothing strength must be positive and finite")
        if type(min_support) is not int or min_support < 1:
            raise ValueError("Minimum support must be a positive integer")
        if not requests:
            return []
        if any(not isinstance(request, tuple) or len(request) != 2
               or not isinstance(request[0], Flight) for request in requests):
            raise ValueError("Each historical request requires a flight and cutoff")
        history = _History()
        cursor = self._db.execute(
            "SELECT available_us, origin, destination, time_bucket, label "
            "FROM history ORDER BY available_us, identity"
        )
        next_row = cursor.fetchone()
        ordered = sorted((self._us(cutoff), index, target)
                         for index, (target, cutoff) in enumerate(requests))
        results: list[dict[str, object] | None] = [None] * len(requests)

        def adjust(row: tuple, amount: int) -> None:
            _, origin, destination, bucket, label = row
            keys = (("global",), ("origin", origin), ("route", origin, destination),
                    ("route_time", origin, destination, bucket))
            for key in keys:
                counts = history.counts.setdefault(key, Counter())
                counts[label] += amount

        def advance(cutoff_us: int) -> None:
            nonlocal next_row
            while next_row is not None and next_row[0] < cutoff_us:
                adjust(next_row, 1)
                next_row = cursor.fetchone()

        for cutoff_us, index, target in ordered:
            advance(cutoff_us)
            own = self._db.execute(
                "SELECT available_us, origin, destination, time_bucket, label "
                "FROM history WHERE identity = ? AND available_us < ?",
                (target.identity, cutoff_us),
            ).fetchone()
            if own is not None:
                adjust(own, -1)
            try:
                route = history.estimate(target, "route", alpha, min_support)
                route_time = history.estimate(target, "route_time", alpha, min_support)
            finally:
                if own is not None:
                    adjust(own, 1)
            values: dict[str, object] = {}
            for prefix, estimate in (("ROUTE", route), ("ROUTE_TIME", route_time)):
                if estimate.probabilities is None:
                    values[f"HISTORY_{prefix}_P_ON_TIME"] = 0.0
                    values[f"HISTORY_{prefix}_P_MODERATE_DELAY"] = 0.0
                    values[f"HISTORY_{prefix}_P_SEVERE_DELAY"] = 0.0
                else:
                    values[f"HISTORY_{prefix}_P_ON_TIME"] = estimate.probabilities[0]
                    values[f"HISTORY_{prefix}_P_MODERATE_DELAY"] = estimate.probabilities[1]
                    values[f"HISTORY_{prefix}_P_SEVERE_DELAY"] = estimate.probabilities[2]
                values[f"HISTORY_{prefix}_COUNT"] = estimate.count
                values[f"HISTORY_{prefix}_UNAVAILABLE"] = int(estimate.level == "unavailable")
            results[index] = values
        return [value for value in results if value is not None]

    def _counts(self, cutoff: datetime, target: Flight, *, origin=None,
                destination=None, route_time=None, weekday=None, month=None) -> tuple[int, tuple[int, int, int]]:
        cutoff_us = self._us(cutoff)
        conditions = ["available_us < ?", "identity != ?"]
        parameters: list = [cutoff_us, target.identity]
        if origin is not None:
            conditions.append("origin = ?")
            parameters.append(origin)
        if destination is not None:
            conditions.append("destination = ?")
            parameters.append(destination)
        if route_time is not None:
            conditions.append("time_bucket = ?")
            parameters.append(route_time)
        if weekday is not None:
            conditions.append("weekday = ?")
            parameters.append(weekday)
        if month is not None:
            conditions.append("month = ?")
            parameters.append(month)
        sql = "SELECT label, COUNT(*) FROM history WHERE " + " AND ".join(conditions) + " GROUP BY label"
        counts = {label: 0 for label in CLASSES}
        for label, count in self._db.execute(sql, parameters):
            counts[label] = count
        values: tuple[int, int, int] = (counts[CLASSES[0]], counts[CLASSES[1]], counts[CLASSES[2]])
        return sum(values), values

    def _snapshot(self, cutoff: datetime, target: Flight) -> str:
        rows = self._db.execute(
            "SELECT * FROM history WHERE available_us < ? AND identity != ? ORDER BY identity",
            (self._us(cutoff), target.identity),
        )
        snapshot = hashlib.sha256()
        for row in rows:
            snapshot.update(json.dumps(row, separators=(",", ":"), ensure_ascii=True).encode())
            snapshot.update(b"\n")
        return snapshot.hexdigest()

    def estimate(
        self,
        target: Flight,
        *,
        cutoff: datetime,
        group: Group,
        alpha: float,
        min_support: int,
    ) -> NaturalHistoryEstimate:
        if not isinstance(target, Flight):
            raise ValueError("A target flight is required")
        if group not in GROUPS:
            raise ValueError("Unknown historical group")
        try:
            valid_alpha = type(alpha) in (int, float) and math.isfinite(alpha) and alpha > 0
        except OverflowError:
            valid_alpha = False
        if not valid_alpha:
            raise ValueError("Smoothing strength must be positive and finite")
        if type(min_support) is not int or min_support < 1:
            raise ValueError("Minimum support must be a positive integer")
        cutoff = _utc(cutoff)
        global_n, global_counts = self._counts(cutoff, target)
        snapshot = self._snapshot(cutoff, target)
        if global_n == 0:
            identity = dict(
                version=5, cutoff=cutoff.isoformat(), group=group,
                availability_source=self.availability_source, target=target.identity,
                snapshot=snapshot, alpha=alpha, min_support=min_support,
            )
            digest = hashlib.sha256(json.dumps(
                identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
            return NaturalHistoryEstimate(None, 0, "unavailable", digest)
        global_probs = tuple(global_counts[i] / global_n for i in range(3))
        level = "global"
        n, counts = global_n, global_counts
        route_n, route_counts = self._counts(
            cutoff, target, origin=target.origin, destination=target.destination)
        if route_n >= min_support:
            level = "route"
            n, counts = route_n, route_counts
        if group == "route_time" and level == "route":
            time_n, time_counts = self._counts(
                cutoff, target, origin=target.origin, destination=target.destination,
                route_time=target.time_bucket)
            if time_n >= min_support:
                level = "route_time"
                n, counts = time_n, time_counts
        elif group == "route_weekday" and level == "route":
            weekday_n, weekday_counts = self._counts(
                cutoff, target, origin=target.origin, destination=target.destination,
                weekday=target.day.isoweekday())
            if weekday_n >= min_support:
                level = "route_weekday"
                n, counts = weekday_n, weekday_counts
        elif group == "route_month" and level == "route":
            month_n, month_counts = self._counts(
                cutoff, target, origin=target.origin, destination=target.destination,
                month=target.day.month)
            if month_n >= min_support:
                level = "route_month"
                n, counts = month_n, month_counts
        elif group == "route_joint" and level == "route":
            joint_n, joint_counts = self._counts(
                cutoff, target, origin=target.origin, destination=target.destination,
                weekday=target.day.isoweekday(), month=target.day.month,
                route_time=target.time_bucket)
            if joint_n >= min_support:
                level = "route_joint"
                n, counts = joint_n, joint_counts
        if level == "global":
            origin_n, origin_counts = self._counts(cutoff, target, origin=target.origin)
            if origin_n >= min_support:
                level = "origin"
                n, counts = origin_n, origin_counts
        probabilities: tuple[float, float, float] = (
            (counts[0] + alpha * global_probs[0]) / (n + alpha),
            (counts[1] + alpha * global_probs[1]) / (n + alpha),
            (counts[2] + alpha * global_probs[2]) / (n + alpha),
        )
        identity = dict(
            version=5, cutoff=cutoff.isoformat(), group=group,
            availability_source=self.availability_source, target=target.identity,
            snapshot=snapshot, alpha=alpha, min_support=min_support,
            result=[*probabilities], count=n, level=level,
        )
        snapshot_sha256 = hashlib.sha256(json.dumps(
            identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        return NaturalHistoryEstimate(probabilities, n, level, snapshot_sha256)


def _key(flight: Flight, group: str) -> tuple:
    route = (flight.origin, flight.destination)
    if group == "route":
        return route
    if group == "route_time":
        return (*route, flight.time_bucket)
    if group == "route_weekday":
        return (*route, flight.day.isoweekday())
    if group == "route_month":
        return (*route, flight.day.month)
    if group == "route_joint":
        return (*route, flight.day.isoweekday(), flight.day.month, flight.time_bucket)
    raise ValueError("Unknown historical group")


def _validate_source(source: str) -> None:
    if not isinstance(source, str) or not source.strip() or source != source.strip():
        raise ValueError("An explicit availability evidence source is required")


def _history_keys(flight: Flight) -> list[tuple]:
    keys = [("global",), ("origin", flight.origin)]
    keys.extend((group, *_key(flight, group)) for group in sorted(GROUPS))
    return keys


def _history_record(item: LabeledFlight) -> tuple:
    return (item.flight.identity, item.flight.origin, item.flight.destination,
            item.flight.scheduled_at.isoformat(), _utc(item.outcome_at).isoformat(),
            _utc(item.available_at).isoformat(), item.label)


def _check_target_identity(target: Flight, historical: Flight) -> None:
    if (target.origin != historical.origin or target.destination != historical.destination
            or _utc(target.scheduled_at) != _utc(historical.scheduled_at)
            or target.scheduled_at.replace(tzinfo=None) != historical.scheduled_at.replace(tzinfo=None)
            or (target.predicted_duration is not None and historical.predicted_duration is not None
                and target.predicted_duration != historical.predicted_duration)):
        raise ValueError("The target flight identity has conflicting scheduled context")


class _History:
    def __init__(self) -> None:
        self.counts: dict[tuple, Counter[str]] = {}
        self.identities: set[str] = set()

    def add(self, item: LabeledFlight) -> tuple:
        available = _utc(item.available_at)
        outcome = _utc(item.outcome_at)
        if outcome > available:
            raise ValueError("Label availability cannot precede the outcome")
        if item.label not in CLASSES:
            raise ValueError("Unknown severity label")
        if item.flight.identity in self.identities:
            raise ValueError("Duplicate historical flight identity")
        self.identities.add(item.flight.identity)
        for key in _history_keys(item.flight):
            self.counts.setdefault(key, Counter())[item.label] += 1
        return (item.flight.identity, item.flight.origin, item.flight.destination,
                item.flight.scheduled_at.isoformat(), outcome.isoformat(),
                available.isoformat(), item.label)

    def remove(self, item: LabeledFlight) -> None:
        self.identities.remove(item.flight.identity)
        for key in _history_keys(item.flight):
            self.counts[key][item.label] -= 1

    def estimate(self, flight: Flight, group: Group, alpha: float, min_support: int) -> Rate:
        if flight.identity in self.identities:
            raise ValueError("The target flight is present in historical data")
        if group not in GROUPS:
            raise ValueError("Unknown historical group")
        try:
            valid_alpha = type(alpha) in (int, float) and math.isfinite(alpha) and alpha > 0
        except OverflowError:
            valid_alpha = False
        if not valid_alpha:
            raise ValueError("Smoothing strength must be positive and finite")
        if type(min_support) is not int or min_support < 1:
            raise ValueError("Minimum support must be a positive integer")
        global_counts = self.counts.get(("global",), Counter())
        total = sum(global_counts.values())
        if not total:
            return Rate(None, 0, "unavailable")
        prior = (global_counts[CLASSES[0]] / total, global_counts[CLASSES[1]] / total,
                 global_counts[CLASSES[2]] / total)
        keys = [(group, *_key(flight, group))]
        if group != "route":
            keys.append(("route", *_key(flight, "route")))
        keys.extend([("origin", flight.origin), ("global",)])
        for key in keys:
            counts = self.counts.get(key, Counter())
            n = sum(counts.values())
            if n >= min_support or key == ("global",):
                if key == ("global",):
                    return Rate(prior, n, "global")
                values = tuple((counts[label] + alpha * prior[i]) / (n + alpha)
                               for i, label in enumerate(CLASSES))
                return Rate((values[0], values[1], values[2]), n, str(key[0]))
        raise AssertionError("Global history must be available")


class HistoricalSnapshot:
    """An immutable-by-interface snapshot, built from labels available before its cutoff."""

    def __init__(
        self,
        records: Iterable[LabeledFlight],
        *,
        cutoff: datetime,
        history_end: datetime,
        availability_source: str,
    ):
        self._cutoff = _utc(cutoff)
        self._history_end = _utc(history_end)
        if self._history_end > self._cutoff:
            raise ValueError("History boundary cannot be later than the snapshot cutoff")
        _validate_source(availability_source)
        self._source = availability_source
        self._history = _History()
        admitted = []
        latest = None
        for item in records:
            scheduled = _utc(item.flight.scheduled_at)
            if scheduled >= self._history_end:
                continue
            available = _utc(item.available_at)
            if available >= self._cutoff:
                continue
            admitted.append(self._history.add(item))
            latest = max(latest, available) if latest is not None else available
        self._latest_available_at = latest
        identity = dict(version=1, cutoff=self._cutoff.isoformat(), history_end=self._history_end.isoformat(),
                        availability_source=self._source, records=sorted(admitted))
        self._sha256 = hashlib.sha256(json.dumps(
            identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

    @property
    def sha256(self) -> str:
        return self._sha256

    @property
    def latest_available_at(self) -> datetime | None:
        return self._latest_available_at

    def estimate(
        self,
        flight: Flight,
        *,
        requested_at: datetime,
        group: Group,
        alpha: float,
        min_support: int,
    ) -> Rate:
        """Return smoothed rates using the strongest adequately supported group."""
        request = _utc(requested_at)
        departure = _utc(flight.scheduled_at)
        if self._cutoff > min(request, departure):
            raise ValueError("Snapshot is newer than the prediction cutoff")
        return self._history.estimate(flight, group, alpha, min_support)


def _fold_rows(
    *,
    training: Iterable[Prediction],
    holdout: Iterable[Prediction],
    fit_at: datetime,
) -> tuple[datetime, tuple[Prediction, ...], tuple[Prediction, ...]]:
    boundary = _utc(fit_at)
    train_rows, holdout_rows = tuple(training), tuple(holdout)
    if not train_rows and not holdout_rows:
        raise ValueError("A fold must contain at least one prediction")
    seen: set[str] = set()
    for is_training, rows in ((True, train_rows), (False, holdout_rows)):
        for prediction in rows:
            request = _utc(prediction.requested_at)
            departure = _utc(prediction.flight.scheduled_at)
            if is_training and (request >= boundary or departure >= boundary):
                raise ValueError("Training predictions must precede the fit boundary")
            if not is_training and (request < boundary or departure < boundary):
                raise ValueError("Holdout predictions must not precede the fit boundary")
            if prediction.flight.identity in seen:
                raise ValueError("Duplicate target flight identity in fold")
            seen.add(prediction.flight.identity)
    return boundary, train_rows, holdout_rows


def build_fold_rates(
    records: Iterable[LabeledFlight],
    *,
    training: Iterable[Prediction],
    holdout: Iterable[Prediction],
    fit_at: datetime,
    availability_source: str,
    group: Group,
    alpha: float,
    min_support: int,
) -> FoldRates:
    """Build per-row training rates and fixed-history holdout rates.

    This deliberately simple reference materializes and rescans the history for
    each training row. It is not suitable for large datasets. Callers must
    independently verify history eligibility, timestamps and fit-label
    availability, and choose a defensible prediction clock and warm-up.
    """
    boundary, train_rows, holdout_rows = _fold_rows(
        training=training, holdout=holdout, fit_at=fit_at,
    )

    history = tuple(records)

    def lookup(cutoff: datetime, prediction: Prediction) -> FoldRate:
        _validate_source(availability_source)
        state = _History()
        admitted = []
        target_record = None
        for item in history:
            if _utc(item.available_at) >= cutoff:
                continue
            record = state.add(item)
            if item.flight.identity == prediction.flight.identity:
                _check_target_identity(prediction.flight, item.flight)
                target_record = item
            else:
                admitted.append(record)
        if target_record is not None:
            state.remove(target_record)
        identity = dict(version=3, cutoff=cutoff.isoformat(), availability_source=availability_source,
                        records=sorted(admitted))
        snapshot_sha256 = hashlib.sha256(json.dumps(
            identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        return FoldRate(state.estimate(prediction.flight, group, alpha, min_support), snapshot_sha256)

    training_rates = []
    for prediction in train_rows:
        cutoff = min(_utc(prediction.requested_at), _utc(prediction.flight.scheduled_at))
        training_rates.append(lookup(cutoff, prediction))

    holdout_rates: list[FoldRate] = []
    if holdout_rows:
        holdout_rates.extend(lookup(boundary, prediction) for prediction in holdout_rows)
    return FoldRates(tuple(training_rates), tuple(holdout_rates))


def build_fold_rates_incremental(
    records: Iterable[LabeledFlight],
    *,
    training: Iterable[Prediction],
    holdout: Iterable[Prediction],
    fit_at: datetime,
    availability_source: str,
    group: Group,
    alpha: float,
    min_support: int,
    update_holdout: bool = False,
) -> FoldRates:
    """Incrementally build fold rates; v3 snapshot identities differ from the reference.

    Histories are sorted in memory by availability. This avoids repeated
    scans but remains bounded by available RAM.
    By default holdout history is frozen at the fit boundary. If explicitly
    enabled, holdout history also advances using available labels; model
    parameters are not refitted. Provenance, eligibility, fit-label
    availability and clocks remain the caller's responsibility.
    """
    boundary, train_rows, holdout_rows = _fold_rows(
        training=training, holdout=holdout, fit_at=fit_at,
    )
    _validate_source(availability_source)
    if type(update_holdout) is not bool:
        raise ValueError("Holdout update policy must be a boolean")
    targets = sorted(
        (min(_utc(row.requested_at), _utc(row.flight.scheduled_at)), i, row)
        for i, row in enumerate(train_rows)
    )
    holdout_targets = sorted(
        (min(_utc(row.requested_at), _utc(row.flight.scheduled_at)), i, row)
        for i, row in enumerate(holdout_rows)
    )
    if update_holdout and holdout_targets:
        last_cutoff = holdout_targets[-1][0]
    else:
        last_cutoff = boundary if holdout_rows else targets[-1][0]
    candidates = []
    for item in records:
        available = _utc(item.available_at)
        if available >= last_cutoff:
            continue
        candidates.append((available, item.flight.identity, item))
    candidates.sort(key=lambda candidate: (candidate[0], candidate[1]))
    history = _History()
    digest = hashlib.sha256(b"laia-historical-rate-records-v3\n")
    target_ids = {row.flight.identity for row in (*train_rows, *holdout_rows)}
    target_prefixes = {}
    position = 0

    def update_digest(target_digest, record: tuple) -> None:
        target_digest.update(json.dumps(record, separators=(",", ":"), ensure_ascii=True).encode())
        target_digest.update(b"\n")

    def advance(cutoff: datetime) -> None:
        nonlocal position
        while position < len(candidates) and candidates[position][0] < cutoff:
            item = candidates[position][2]
            if item.flight.identity in target_ids and _utc(item.available_at) < _utc(item.flight.scheduled_at):
                target_prefixes[item.flight.identity] = (digest.copy(), position, item)
            record = history.add(item)
            update_digest(digest, record)
            position += 1

    def lookup(cutoff: datetime, prediction: Prediction) -> FoldRate:
        prefix = target_prefixes.get(prediction.flight.identity)
        effective_digest = digest
        if prefix is not None:
            effective_digest, start, item = prefix
            _check_target_identity(prediction.flight, item.flight)
            effective_digest = effective_digest.copy()
            # Replay only the suffix after the excluded target's digest checkpoint.
            for index in range(start + 1, position):
                update_digest(effective_digest, _history_record(candidates[index][2]))
            history.remove(item)
            try:
                rate = history.estimate(prediction.flight, group, alpha, min_support)
            finally:
                history.add(item)
        else:
            rate = history.estimate(prediction.flight, group, alpha, min_support)
        identity = dict(version=3, cutoff=cutoff.isoformat(),
                        availability_source=availability_source, records_sha256=effective_digest.hexdigest())
        snapshot_sha256 = hashlib.sha256(json.dumps(
            identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        return FoldRate(rate, snapshot_sha256)

    training_rates: dict[int, FoldRate] = {}
    for cutoff, index, prediction in targets:
        advance(cutoff)
        training_rates[index] = lookup(cutoff, prediction)
    holdout_rates: dict[int, FoldRate] = {}
    if holdout_rows and update_holdout:
        for cutoff, index, prediction in holdout_targets:
            advance(cutoff)
            holdout_rates[index] = lookup(cutoff, prediction)
    elif holdout_rows:
        advance(boundary)
        holdout_rates = {
            index: lookup(boundary, row)
            for index, row in enumerate(holdout_rows)
        }
    return FoldRates(tuple(training_rates[i] for i in range(len(train_rows))),
                     tuple(holdout_rates[i] for i in range(len(holdout_rows))))
