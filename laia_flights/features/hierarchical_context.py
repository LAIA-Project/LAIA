"""Scheduled-load and departure-event features for research replay."""
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import calendar
import math
import sqlite3

from laia_flights.features.hierarchical_priors import PriorTarget, _utc
from laia_flights.features.historical_rates import Flight, NaturalHistoryStore


@dataclass(frozen=True)
class ScheduleObservation:
    flight: Flight
    available_at: datetime

    def __post_init__(self):
        if not isinstance(self.flight, Flight) or self.flight.predicted_duration is None:
            raise ValueError("A scheduled flight and its duration are required")
        _utc(self.available_at)


@dataclass(frozen=True)
class DepartureObservation:
    flight: Flight
    departed_at: datetime
    available_at: datetime
    departure_delay: float

    def __post_init__(self):
        if not isinstance(self.flight, Flight):
            raise ValueError("A departure observation requires a flight")
        if _utc(self.available_at) < _utc(self.departed_at):
            raise ValueError("Departure observation cannot be available before departure")
        if (type(self.departure_delay) not in (int, float)
                or not math.isfinite(self.departure_delay)):
            raise ValueError("Departure delay must be finite")
        expected = _utc(self.flight.scheduled_at) + timedelta(minutes=self.departure_delay)
        if _utc(self.departed_at) != expected:
            raise ValueError("Departure event conflicts with scheduled time and delay")


def _nth_weekday(year, month, weekday, nth):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (nth - 1))


def _last_weekday(year, month, weekday):
    last = date(year, month, calendar.monthrange(year, month)[1])
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _federal_holidays(year):
    # Actual holiday dates, including weekend dates; observed days are not substituted.
    return (
        date(year, 1, 1), _nth_weekday(year, 1, 0, 3), _nth_weekday(year, 2, 0, 3),
        _last_weekday(year, 5, 0), date(year, 6, 19), date(year, 7, 4),
        _nth_weekday(year, 9, 0, 1), _nth_weekday(year, 10, 0, 2),
        date(year, 11, 11), _nth_weekday(year, 11, 3, 4), date(year, 12, 25),
    )


def _same_flight(left, right):
    return left == right and left.scheduled_at.isoformat() == right.scheduled_at.isoformat()


def schedule_context_features(targets, schedules, departures, *, source):
    """Return two-hour-cutoff features using explicitly simulated BTS schedules.

    Traffic windows are [center - 1h, center + 1h), centered on scheduled
    departure for origin and scheduled arrival for destination. Departures
    use [cutoff - 2h, cutoff), excluding the target and late receipts.
    """
    if source != "simulated_bts_final_schedule":
        raise ValueError("Only explicitly simulated BTS final schedules are supported")
    targets, schedules, departures = list(targets), list(schedules), list(departures)
    if any(not isinstance(item, PriorTarget) for item in targets):
        raise ValueError("Expected prior targets")
    if any(not isinstance(item, ScheduleObservation) for item in schedules):
        raise ValueError("Expected scheduled observations")
    if any(not isinstance(item, DepartureObservation) for item in departures):
        raise ValueError("Expected departure observations")
    schedule_by_id = {item.flight.identity: item for item in schedules}
    if len(schedule_by_id) != len(schedules):
        raise ValueError("Scheduled flights require unique identities")
    departure_ids = [item.flight.identity for item in departures]
    if len(departure_ids) != len(set(departure_ids)):
        raise ValueError("Departure observations require unique identities")
    for item in departures:
        schedule = schedule_by_id.get(item.flight.identity)
        if schedule is None or not _same_flight(item.flight, schedule.flight):
            raise ValueError("Departure does not match an observed schedule")
    for target in targets:
        schedule = schedule_by_id.get(target.flight.identity)
        if (schedule is None or not _same_flight(target.flight, schedule.flight)
                or _utc(schedule.available_at) >= target.cutoff):
            raise ValueError("Target schedule is unavailable or conflicts with its identity")

    microseconds = NaturalHistoryStore._us
    with closing(sqlite3.connect("")) as db:
        db.execute("""CREATE TABLE schedules (
            origin TEXT, destination TEXT, departure INTEGER, arrival INTEGER, available INTEGER
        )""")
        db.executemany("INSERT INTO schedules VALUES (?, ?, ?, ?, ?)", (
            (item.flight.origin, item.flight.destination,
             microseconds(item.flight.scheduled_at),
             microseconds(_utc(item.flight.scheduled_at) + timedelta(minutes=item.flight.predicted_duration)),
             microseconds(item.available_at))
            for item in schedules
        ))
        db.execute("CREATE INDEX schedules_origin_departure ON schedules(origin, departure)")
        db.execute("CREATE INDEX schedules_destination_arrival ON schedules(destination, arrival)")
        db.execute("""CREATE TABLE departures (
            identity TEXT, origin TEXT, occurred INTEGER, available INTEGER, delay REAL
        )""")
        db.executemany("INSERT INTO departures VALUES (?, ?, ?, ?, ?)", (
            (item.flight.identity, item.flight.origin, microseconds(item.departed_at),
             microseconds(item.available_at), item.departure_delay)
            for item in departures
        ))
        db.execute("CREATE INDEX departures_origin_time ON departures(origin, occurred)")
        results = []
        for target in targets:
            flight = target.flight
            cutoff = target.cutoff
            scheduled = _utc(flight.scheduled_at)
            arrival = scheduled + timedelta(minutes=flight.predicted_duration)
            counts = {}
            for airport_type, airport, center in (
                ("origin", flight.origin, scheduled), ("destination", flight.destination, arrival),
            ):
                for event_type in ("departure", "arrival"):
                    airport_column = "origin" if event_type == "departure" else "destination"
                    sql = (
                        f"SELECT COUNT(*) FROM schedules WHERE {airport_column} = ? AND {event_type} >= ? "
                        f"AND {event_type} < ? AND available < ?"
                    )
                    counts[f"{airport_type}_scheduled_{event_type}s"] = db.execute(
                        sql, (airport, microseconds(center - timedelta(hours=1)),
                              microseconds(center + timedelta(hours=1)), microseconds(cutoff)),
                    ).fetchone()[0]
            mean_delay = db.execute(
                """SELECT AVG(delay) FROM departures
                   WHERE origin = ? AND occurred >= ? AND occurred < ? AND available < ?
                   AND identity != ?""",
                (flight.origin, microseconds(cutoff - timedelta(hours=2)), microseconds(cutoff),
                 microseconds(cutoff), flight.identity),
            ).fetchone()[0]
            day = flight.scheduled_at.date()
            holidays = (
                holiday for year in (day.year - 1, day.year, day.year + 1)
                for holiday in _federal_holidays(year)
            )
            minutes = flight.scheduled_at.hour * 60 + flight.scheduled_at.minute
            results.append({
                **counts,
                "origin_departure_delay_mean_2h": mean_delay,
                "departure_minute_sin": math.sin(2 * math.pi * minutes / 1440),
                "departure_minute_cos": math.cos(2 * math.pi * minutes / 1440),
                "days_to_us_federal_holiday": min(abs((holiday - day).days) for holiday in holidays),
            })
        return results
