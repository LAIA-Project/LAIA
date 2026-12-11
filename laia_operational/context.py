"""Request-bounded schedule and callback-derived operational context."""
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
import math

from laia_flights.features.hierarchical_context import DepartureObservation, _federal_holidays
from laia_flights.features.hierarchical_priors import _utc
from laia_flights.features.historical_rates import Flight
from laia_operational.availability import ReceivedOutcome
from laia_operational.priors import OperationalTarget

CONTEXT_FEATURES = (
    "origin_scheduled_departures", "origin_scheduled_arrivals",
    "destination_scheduled_departures", "destination_scheduled_arrivals",
    "origin_departure_delay_mean_2h", "departure_minute_sin", "departure_minute_cos",
    "days_to_us_federal_holiday",
)


@dataclass(frozen=True)
class OperationalDeparture:
    outcome: ReceivedOutcome
    departure: DepartureObservation

    def __post_init__(self):
        if not isinstance(self.outcome, ReceivedOutcome) or not isinstance(self.departure, DepartureObservation):
            raise ValueError("A received outcome and departure observation are required")
        flight = self.departure.flight
        if self.outcome.identity != flight.identity or self.outcome.flight_date != flight.day:
            raise ValueError("Received outcome conflicts with its departure observation")
        if _utc(self.departure.available_at) != _utc(self.departure.departed_at):
            raise ValueError("Departure observation must use event time; receipt uses the separate server clock")


def request_context_features(targets, schedules, departures):
    """Calculate context from one request's schedules and received callbacks.

    Counts describe only schedules in this request, not the complete airport
    schedule. Departures require an earlier flight date and callback receipt.
    """
    targets, schedules, departures = list(targets), list(schedules), list(departures)
    if any(not isinstance(item, OperationalTarget) for item in targets):
        raise ValueError("Expected operational targets")
    if any(not isinstance(item, Flight) or item.predicted_duration is None for item in schedules):
        raise ValueError("Expected scheduled flights with duration")
    if any(not isinstance(item, OperationalDeparture) for item in departures):
        raise ValueError("Expected operational departures")
    if not targets:
        return []
    request_key = (targets[0].context.mode, _utc(targets[0].context.received_at))
    if any((item.context.mode, _utc(item.context.received_at)) != request_key for item in targets):
        raise ValueError("Targets must belong to one mode and request receipt")
    by_id = {item.identity: item for item in schedules}
    if len(by_id) != len(schedules):
        raise ValueError("Request schedules require unique flight identities")
    for item in targets:
        flight = item.target.flight
        scheduled = by_id.get(flight.identity)
        if (scheduled != flight or scheduled is None
                or scheduled.scheduled_at.isoformat() != flight.scheduled_at.isoformat()):
            raise ValueError("Target conflicts with the request schedule")

    schedule_index = defaultdict(list)
    for item in schedules:
        departure = _utc(item.scheduled_at)
        arrival = departure + timedelta(minutes=item.predicted_duration)
        schedule_index[("departure", item.origin)].append(departure)
        schedule_index[("arrival", item.destination)].append(arrival)
    for times in schedule_index.values():
        times.sort()

    departure_indexes = {}
    for day in {item.context.flight_date for item in targets}:
        by_origin = defaultdict(list)
        for observed in departures:
            outcome, event = observed.outcome, observed.departure
            if (outcome.mode == request_key[0] and outcome.flight_date < day
                    and _utc(outcome.received_at) < request_key[1]):
                by_origin[event.flight.origin].append(event)
        for origin, events in by_origin.items():
            events.sort(key=lambda event: _utc(event.departed_at))
            times = [_utc(event.departed_at) for event in events]
            totals = [0.0]
            identities = defaultdict(list)
            for index, event in enumerate(events):
                totals.append(totals[-1] + event.departure_delay)
                identities[event.flight.identity].append(index)
            departure_indexes[(day, origin)] = (times, totals, identities, events)

    results = []
    holiday_distances = {}
    for item in targets:
        flight, context = item.target.flight, item.context
        scheduled = _utc(flight.scheduled_at)
        arrival = scheduled + timedelta(minutes=flight.predicted_duration)
        counts = {}
        for prefix, airport, center in (
            ("origin", flight.origin, scheduled), ("destination", flight.destination, arrival),
        ):
            for kind in ("departure", "arrival"):
                times = schedule_index.get((kind, airport), ())
                counts[f"{prefix}_scheduled_{kind}s"] = (
                    bisect_left(times, center + timedelta(hours=1))
                    - bisect_left(times, center - timedelta(hours=1))
                )
        total, count = 0.0, 0
        index = departure_indexes.get((context.flight_date, flight.origin))
        if index is not None:
            times, totals, identities, events = index
            start = bisect_left(times, scheduled - timedelta(hours=2))
            end = bisect_left(times, scheduled)
            total, count = totals[end] - totals[start], end - start
            for position in identities.get(flight.identity, ()):
                if start <= position < end:
                    total -= events[position].departure_delay
                    count -= 1
        day = flight.day
        if day not in holiday_distances:
            holidays = (
                holiday for year in (day.year - 1, day.year, day.year + 1)
                for holiday in _federal_holidays(year)
            )
            holiday_distances[day] = min(abs((holiday - day).days) for holiday in holidays)
        minute = flight.scheduled_at.hour * 60 + flight.scheduled_at.minute
        results.append({
            **counts,
            "origin_departure_delay_mean_2h": total / count if count else None,
            "departure_minute_sin": math.sin(2 * math.pi * minute / 1440),
            "departure_minute_cos": math.cos(2 * math.pi * minute / 1440),
            "days_to_us_federal_holiday": holiday_distances[day],
        })
    return results
