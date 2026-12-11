"""Forward-chained research priors for the alternative delay pipeline."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import heapq
import math
import statistics

from laia_flights.data import severity
from laia_flights.features.historical_rates import Flight


_CLASSES = ("on_time", "moderate_delay", "severe_delay")
_PRIOR_NAMES = ("route", "carrier_origin", "origin_hour")


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Event times must be timezone-aware")
    return value.astimezone(timezone.utc)


def _carrier(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("A nonempty carrier is required")
    return value


@dataclass(frozen=True)
class ArrivalObservation:
    flight: Flight
    carrier: str
    arrived_at: datetime
    available_at: datetime
    arrival_delay: float

    def __post_init__(self):
        if not isinstance(self.flight, Flight):
            raise ValueError("An arrival observation requires a flight")
        _carrier(self.carrier)
        if _utc(self.available_at) < _utc(self.arrived_at):
            raise ValueError("Arrival observation cannot be available before arrival")
        if (type(self.arrival_delay) not in (int, float)
                or not math.isfinite(self.arrival_delay)):
            raise ValueError("Arrival delay must be finite")

    @property
    def label(self):
        label, reason = severity({
            "CANCELLED": 0, "DIVERTED": 0, "ARR_DELAY": self.arrival_delay,
        })
        if reason is not None:
            raise ValueError(f"Invalid arrival observation: {reason}")
        return label


@dataclass(frozen=True)
class PriorTarget:
    flight: Flight
    carrier: str

    def __post_init__(self):
        if not isinstance(self.flight, Flight):
            raise ValueError("A prior target requires a flight")
        _carrier(self.carrier)

    @property
    def cutoff(self):
        return _utc(self.flight.scheduled_at) - timedelta(hours=2)


def _keys(flight, carrier):
    return (
        (flight.origin, flight.destination),
        (carrier, flight.origin),
        (flight.origin, flight.scheduled_at.hour),
    )


def rolling_prior_features(targets, observations):
    """Compute approved 30-day priors and 14-day volatility at two-hour cutoffs.

    Windows use actual arrival time, include the lower boundary and exclude
    the cutoff. Arrival availability must be strictly before the cutoff.
    Volatility groups arrivals by their origin-local calendar date. Each
    target's own arrival is excluded, even if it is already available.
    """
    targets = list(targets)
    observations = list(observations)
    if any(not isinstance(target, PriorTarget) for target in targets):
        raise ValueError("Expected prior targets")
    if any(not isinstance(item, ArrivalObservation) for item in observations):
        raise ValueError("Expected arrival observations")
    identities = [item.flight.identity for item in observations]
    if len(identities) != len(set(identities)):
        raise ValueError("Arrival observations require unique flight identities")
    known = {item.flight.identity: (item.flight, item.carrier) for item in observations}
    for target in targets:
        identity = target.flight.identity
        previous = known.get(identity)
        if previous is not None and (
            previous != (target.flight, target.carrier)
            or previous[0].scheduled_at.isoformat() != target.flight.scheduled_at.isoformat()
        ):
            raise ValueError("Conflicting flight identity in prior inputs")
        known[identity] = (target.flight, target.carrier)

    ordered = sorted(enumerate(observations), key=lambda item: (_utc(item[1].available_at), item[0]))
    global_counts = Counter()
    groups = [defaultdict(Counter) for _ in _PRIOR_NAMES]
    daily = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    active_30 = {}
    active_14 = {}
    heap_30, heap_14 = [], []
    position = 0
    results = [None] * len(targets)

    def adjust_prior(item, delta):
        global_counts[item.label] += delta
        for collection, key in zip(groups, _keys(item.flight, item.carrier), strict=True):
            collection[key][item.label] += delta

    def adjust_daily(item, delta):
        local_day = item.arrived_at.astimezone(item.flight.scheduled_at.tzinfo).date()
        value = daily[item.flight.origin][local_day]
        value[0] += delta * item.arrival_delay
        value[1] += delta
        if value[1] == 0:
            del daily[item.flight.origin][local_day]

    for result_index, target in sorted(enumerate(targets), key=lambda pair: pair[1].cutoff):
        cutoff = target.cutoff
        start_30 = cutoff - timedelta(days=30)
        start_14 = cutoff - timedelta(days=14)
        while position < len(ordered) and _utc(ordered[position][1].available_at) < cutoff:
            event_index, item = ordered[position]
            arrived = _utc(item.arrived_at)
            if arrived >= start_30:
                active_30[item.flight.identity] = item
                adjust_prior(item, 1)
                heapq.heappush(heap_30, (arrived, event_index, item))
            if arrived >= start_14:
                active_14[item.flight.identity] = item
                adjust_daily(item, 1)
                heapq.heappush(heap_14, (arrived, event_index, item))
            position += 1
        while heap_30 and heap_30[0][0] < start_30:
            _, _, item = heapq.heappop(heap_30)
            del active_30[item.flight.identity]
            adjust_prior(item, -1)
        while heap_14 and heap_14[0][0] < start_14:
            _, _, item = heapq.heappop(heap_14)
            del active_14[item.flight.identity]
            adjust_daily(item, -1)

        own_30 = active_30.get(target.flight.identity)
        own_14 = active_14.get(target.flight.identity)
        if own_30:
            adjust_prior(own_30, -1)
        if own_14:
            adjust_daily(own_14, -1)
        try:
            total = sum(global_counts.values())
            keys = _keys(target.flight, target.carrier)
            result = {}
            for name, collection, key in zip(_PRIOR_NAMES, groups, keys, strict=True):
                counts = collection.get(key, {})
                count = sum(counts.values())
                for label in _CLASSES[1:]:
                    result[f"prior_{name}_{label}"] = (
                        None if not total else
                        (counts.get(label, 0) + 10 * global_counts[label] / total) / (count + 10)
                    )
            hour_counts = groups[2].get(keys[2], {})
            hour_total = sum(hour_counts.values())
            result["origin_hour_severe_rate_30d"] = (
                hour_counts.get("severe_delay", 0) / hour_total if hour_total else None
            )
            means = [value[0] / value[1] for value in daily.get(target.flight.origin, {}).values()]
            result["origin_arrival_delay_volatility_14d"] = (
                statistics.pstdev(means) if len(means) >= 2 else None
            )
            results[result_index] = result
        finally:
            if own_30:
                adjust_prior(own_30, 1)
            if own_14:
                adjust_daily(own_14, 1)
    return results
