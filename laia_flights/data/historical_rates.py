"""Prepare BTS rows for actual-arrival point-in-time historical features."""
from collections.abc import Mapping
from datetime import date, datetime, time

from laia_flights.data import canonical_row, severity
from laia_flights.features import parse_value
from laia_flights.features.historical_rates import (
    AmbiguousLocalDeparture,
    Flight,
    LabeledFlight,
    UnverifiableArrivalTime,
    local_departure,
    observed_arrival_label,
    resolve_ambiguous_departure,
)
from laia_flights.monitoring.identity import IneligibleFlight, extract_flight_identity, flight_key


class UnverifiableHistorySchedule(ValueError):
    """Scheduled context required by historical probabilities is invalid."""


def _one_value(row: dict[str, str], names: tuple[str, ...]) -> str:
    present = [name for name in names if name in row]
    if len(present) != 1:
        raise ValueError(f"Expected exactly one of {', '.join(names)}")
    return row[present[0]]


def _development_day(
    row: dict[str, str],
    *,
    config: dict,
    history_start: date,
    history_end: date,
) -> date:
    if (type(history_start) is not date or type(history_end) is not date
            or history_start >= history_end):
        raise ValueError("A valid history date interval is required")
    allowed_start = date.fromisoformat(config["splits"]["train"]["start"])
    protected_start = date.fromisoformat(config["splits"]["test"]["start"])
    if history_start < allowed_start or history_end > protected_start:
        raise ValueError("History interval must remain within development dates")
    raw_day = _one_value(row, ("FL_DATE", "FlightDate"))
    try:
        day = date.fromisoformat(raw_day)
    except ValueError as exc:
        raise ValueError("Invalid flight date") from exc
    if day.isoformat() != raw_day:
        raise ValueError("Expected flight date in YYYY-MM-DD format")
    if not history_start <= day < history_end:
        raise ValueError("Flight date is outside the permitted history interval")
    return day


def _scheduled_flight(
    row: dict[str, str], day: date, origin_timezones: Mapping[str, str], config: dict,
) -> Flight:
    identity = extract_flight_identity(row, required=True, csv=True)
    origin = identity["ORIGIN"]
    if origin not in origin_timezones:
        raise ValueError(f"Missing timezone for origin {origin}")
    clock = identity["CRS_DEP_TIME"]
    scheduled_local = datetime.combine(day, time(clock // 100, clock % 100))
    scheduled_duration = _one_value(row, ("CRS_ELAPSED_TIME", "CRSElapsedTime"))
    try:
        duration = parse_value(float(scheduled_duration), config["fields"]["CRS_ELAPSED_TIME"])
    except (TypeError, ValueError) as exc:
        raise UnverifiableHistorySchedule("Invalid scheduled flight duration") from exc
    try:
        scheduled = local_departure(scheduled_local, origin_timezones[origin])
    except AmbiguousLocalDeparture as exc:
        if identity["DEST"] not in origin_timezones:
            raise ValueError("Ambiguous departure requires destination timezone") from exc
        try:
            arrival = parse_value(float(_one_value(row, ("CRS_ARR_TIME", "CRSArrTime"))),
                                  config["fields"]["CRS_ARR_TIME"])
        except (TypeError, ValueError) as input_error:
            raise ValueError("Ambiguous departure requires valid scheduled arrival and duration") from input_error
        scheduled = resolve_ambiguous_departure(
            scheduled_local, origin_timezones[origin], origin_timezones[identity["DEST"]],
            arrival_clock=arrival, elapsed_minutes=duration,
        )
    return Flight(flight_key(identity), origin, identity["DEST"], scheduled, duration)


def prepare_scheduled_history_flight(
    row: dict[str, str],
    *,
    config: dict,
    origin_timezones: Mapping[str, str],
    history_start: date,
    history_end: date,
) -> Flight:
    """Resolve a development schedule without inspecting outcome fields."""
    day = _development_day(row, config=config, history_start=history_start, history_end=history_end)
    return _scheduled_flight(row, day, origin_timezones, config)


def prepare_history_row(
    row: dict[str, str],
    *,
    config: dict,
    origin_timezones: Mapping[str, str],
    history_start: date,
    history_end: date,
) -> LabeledFlight:
    """Convert one eligible development CSV row using its ground-truth arrival.

    The exclusive date boundary is checked before any outcome is read. Callers
    own and record the provenance of the supplied airport-to-IANA-zone mapping.
    """
    day = _development_day(row, config=config, history_start=history_start, history_end=history_end)

    canonical = canonical_row(row, config)
    label, reason = severity(canonical)
    if reason in {"cancelled", "diverted"}:
        raise IneligibleFlight(f"Flight is not eligible: {reason}")
    if reason is not None or label is None:
        raise ValueError(f"Invalid historical outcome: {reason}")
    flight = _scheduled_flight(row, day, origin_timezones, config)
    departure_delay = _one_value(row, ("DEP_DELAY", "DepDelay"))
    actual_elapsed = _one_value(row, ("ACTUAL_ELAPSED_TIME", "ActualElapsedTime"))
    actual_arrival = _one_value(row, ("ARR_TIME", "ArrTime"))
    try:
        delay = float(departure_delay)
        elapsed = float(actual_elapsed)
        raw_arrival = float(actual_arrival)
        if not raw_arrival.is_integer():
            raise ValueError("Actual arrival clock must be an integer")
        arrival_clock = int(raw_arrival)
    except (TypeError, ValueError) as exc:
        raise UnverifiableArrivalTime("Invalid actual flight timing") from exc
    destination = flight.destination
    if destination not in origin_timezones:
        raise ValueError(f"Missing timezone for destination {destination}")
    return observed_arrival_label(
        flight, label, departure_delay_minutes=delay, actual_elapsed_minutes=elapsed,
        actual_arrival_clock=arrival_clock, destination_timezone=origin_timezones[destination],
    )
