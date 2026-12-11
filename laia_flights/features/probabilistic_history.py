"""Kernel-weighted hierarchical estimates from time-eligible flight outcomes."""
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
import math

import numpy as np

CLASSES = ("on_time", "moderate_delay", "severe_delay")
def _number(value, name, *, minimum=None, maximum=None):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    if maximum is not None and result > maximum:
        raise ValueError(f"{name} must be at most {maximum}")
    return result


def _timestamp(value, name):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _query_fields(query):
    if not isinstance(query, Mapping):
        raise ValueError("A target flight query is required")
    origin, destination = query.get("origin"), query.get("destination")
    if any(not isinstance(value, str) or not value.strip() for value in (origin, destination)):
        raise ValueError("Target origin and destination are required")
    weekday, month = query.get("day_of_week"), query.get("month")
    if type(weekday) is not int or not 0 <= weekday <= 6:
        raise ValueError("Target weekday must be between 0 and 6")
    if type(month) is not int or not 1 <= month <= 12:
        raise ValueError("Target month must be between 1 and 12")
    departure = _number(query.get("departure_minutes"), "departure_minutes") % 1440.0
    duration = _number(query.get("predicted_duration"), "predicted_duration", minimum=0.0)
    return origin, destination, weekday, month, departure, duration


class KernelHistoryIndex:
    """Incremental exact-value aggregates for efficient forward-chained queries."""

    def __init__(self):
        self._groups = {}
        self._events = {}

    @staticmethod
    def _group_keys(row):
        origin, destination = row["origin"], row["destination"]
        weekday, month = row["day_of_week"], row["month"]
        departure, duration = row["departure_minutes"], row["predicted_duration"]
        return (
            (("route_weekday_month", origin, destination, weekday, month), (departure, duration)),
            (("route_weekday", origin, destination, weekday), (departure, duration)),
            (("route", origin, destination), (departure, duration)),
            (("origin_month", origin, month), (departure, duration)),
            (("origin", origin), duration),
            (("global",), duration),
        )

    def _adjust(self, row, amount):
        label = CLASSES.index(row["label"])
        for group, point in self._group_keys(row):
            values = self._groups.setdefault(group, {})
            counts = values.setdefault(point, [0, 0, 0])
            counts[label] += amount
            if counts == [0, 0, 0]:
                del values[point]
            if not values:
                del self._groups[group]

    def add(self, row):
        if not isinstance(row, Mapping):
            raise ValueError("Historical flight rows must be mappings")
        identity = row.get("identity")
        if identity is not None:
            if not isinstance(identity, str) or not identity:
                raise ValueError("Historical identity must be a nonempty string")
            if identity in self._events:
                raise ValueError("Duplicate historical flight identity")
        origin, destination, weekday, month, departure, duration = _query_fields(row)
        label = row.get("label")
        if label not in CLASSES:
            raise ValueError("Historical flight has an invalid class label")
        value = dict(origin=origin, destination=destination, day_of_week=weekday,
                     month=month, departure_minutes=departure, predicted_duration=duration,
                     label=label, identity=identity)
        self._adjust(value, 1)
        if identity is not None:
            self._events[identity] = value

    def remove(self, identity):
        row = self._events.pop(identity, None)
        if row is not None:
            self._adjust(row, -1)
        return row

    def restore(self, row):
        if row is not None:
            identity = row.get("identity")
            if identity is not None and identity in self._events:
                raise ValueError("Historical identity is already indexed")
            self._adjust(row, 1)
            if identity is not None:
                self._events[identity] = row

    def estimate(
        self, query, *, sigma_time=60.0, sigma_duration=20.0, m=10.0, exclude_identity=None,
    ):
        excluded = self.remove(exclude_identity) if exclude_identity is not None else None
        try:
            return self._estimate(query, sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
        finally:
            self.restore(excluded)

    def _estimate(self, query, *, sigma_time, sigma_duration, m):
        sigma_time = _number(sigma_time, "sigma_time", minimum=0.0)
        sigma_duration = _number(sigma_duration, "sigma_duration", minimum=0.0)
        m = _number(m, "m", minimum=0.0)
        if sigma_time == 0.0 or sigma_duration == 0.0 or m == 0.0:
            raise ValueError("Kernel bandwidths and smoothing weight must be positive")
        origin, destination, weekday, month, departure, duration = _query_fields(query)

        tiers = (
            (("global",), "duration"),
            (("origin", origin), "duration"),
            (("origin_month", origin, month), "time_duration"),
            (("route", origin, destination), "none"),
            (("route", origin, destination), "time"),
            (("route_weekday", origin, destination, weekday), "time"),
            (("route_weekday_month", origin, destination, weekday, month), "time"),
            (("route_weekday_month", origin, destination, weekday, month), "time_duration"),
        )
        vectors = {}
        current = None
        for group, mode in tiers:
            data = self._groups.get(group)
            if not data:
                continue
            key = id(data)
            if key not in vectors:
                points = list(data)
                counts = np.asarray(list(data.values()), dtype=np.float64)
                if isinstance(points[0], tuple):
                    point_times = np.fromiter((point[0] for point in points), dtype=np.float64)
                    point_durations = np.fromiter((point[1] for point in points), dtype=np.float64)
                    raw_time_diff = np.abs(point_times - departure)
                    circular_time_diff = np.minimum(raw_time_diff, 1440.0 - raw_time_diff)
                    time_weights = np.exp(-0.5 * (circular_time_diff / sigma_time) ** 2)
                else:
                    point_durations = np.fromiter(points, dtype=np.float64)
                    time_weights = None
                duration_weights = np.exp(-0.5 * ((point_durations - duration) / sigma_duration) ** 2)
                vectors[key] = counts, time_weights, duration_weights
            counts, time_weights, duration_weights = vectors[key]
            if mode == "time_duration":
                weights = time_weights * duration_weights
            elif mode == "time":
                weights = time_weights
            elif mode == "duration":
                weights = duration_weights
            else:
                weights = np.ones(len(counts), dtype=np.float64)
            effective_counts = (counts * weights[:, None]).sum(axis=0)
            effective_n = float(effective_counts.sum())
            if effective_n <= 0.0:
                continue
            if current is None:
                current = effective_counts / effective_n
            else:
                current = (effective_counts + m * current) / (effective_n + m)
            current = current / float(current.sum())

        if current is None:
            return None
        result = tuple(float(value) for value in current)
        if (any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in result)
                or not math.isclose(sum(result), 1.0, rel_tol=0.0, abs_tol=1e-12)):
            raise ArithmeticError("Historical probabilities are not a normalized distribution")
        return result


def estimate_probabilities(
    query: Mapping[str, object],
    historical: Iterable[Mapping[str, object]],
    *,
    available_before: datetime,
    sigma_time: float = 60.0,
    sigma_duration: float = 20.0,
    m: float = 10.0,
) -> tuple[float, float, float] | None:
    """Estimate three class probabilities; return None if no weighted history exists.

    History is filtered strictly before ``available_before``. Offline callers
    pass the target's scheduled departure and use actual-arrival availability;
    live callers pass request time and use label-receipt availability.
    """
    sigma_time = _number(sigma_time, "sigma_time", minimum=0.0)
    sigma_duration = _number(sigma_duration, "sigma_duration", minimum=0.0)
    m = _number(m, "m", minimum=0.0)
    if sigma_time == 0.0 or sigma_duration == 0.0 or m == 0.0:
        raise ValueError("Kernel bandwidths and smoothing weight must be positive")
    cutoff = _timestamp(available_before, "available_before")
    _query_fields(query)
    index = KernelHistoryIndex()
    identity = query.get("identity")
    for item in historical:
        if not isinstance(item, Mapping):
            raise ValueError("Historical flight rows must be mappings")
        event_at = _timestamp(item.get("available_at"), "available_at")
        event_origin, event_destination = item.get("origin"), item.get("destination")
        if any(not isinstance(value, str) or not value.strip()
               for value in (event_origin, event_destination)):
            raise ValueError("Historical origin and destination are required")
        event_weekday, event_month = item.get("day_of_week"), item.get("month")
        if type(event_weekday) is not int or not 0 <= event_weekday <= 6:
            raise ValueError("Historical weekday must be between 0 and 6")
        if type(event_month) is not int or not 1 <= event_month <= 12:
            raise ValueError("Historical month must be between 1 and 12")
        event_departure = _number(item.get("departure_minutes"), "departure_minutes") % 1440.0
        event_duration = _number(item.get("predicted_duration"), "predicted_duration", minimum=0.0)
        label = item.get("label")
        if label not in CLASSES:
            raise ValueError("Historical flight has an invalid class label")
        if event_at >= cutoff or (identity is not None and item.get("identity") == identity):
            continue
        index.add(dict(
            identity=item.get("identity"),
            origin=event_origin,
            destination=event_destination,
            day_of_week=event_weekday,
            month=event_month,
            departure_minutes=event_departure,
            predicted_duration=event_duration,
            label=label,
        ))
    return index.estimate(query, sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
