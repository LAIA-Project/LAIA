"""Adapt development BTS rows to the operational replay contracts."""
from dataclasses import dataclass
from datetime import timedelta

from laia_flights.data import canonical_row, csv_record, severity
from laia_flights.data.historical_rates import (
    UnverifiableHistorySchedule, _one_value, prepare_history_row, prepare_scheduled_history_flight,
)
from laia_flights.features import InputError, extract_rows
from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget, _utc
from laia_flights.features.historical_rates import Flight, UnverifiableArrivalTime
from laia_flights.monitoring.identity import IneligibleFlight
from laia_operational.replay import ReplayFlight


@dataclass(frozen=True)
class PreparedBTSRow:
    schedule: Flight | None
    history: ReplayFlight | None
    exclusion: str | None


def prepare_bts_row(row, config, timezones, *, history_start, history_end, include_base=True):
    """Keep schedule eligibility independent of eventual outcome eligibility."""
    if type(include_base) is not bool:
        raise ValueError("include_base must be a boolean")
    options = dict(config=config, origin_timezones=timezones.zones,
                   history_start=history_start, history_end=history_end)
    try:
        flight = prepare_scheduled_history_flight(row, **options)
    except UnverifiableHistorySchedule:
        return PreparedBTSRow(None, None, "invalid_schedule")
    canonical = canonical_row(row, config)
    label, reason = severity(canonical)
    if reason is not None:
        return PreparedBTSRow(flight, None, "outcome_" + reason)
    try:
        observed = prepare_history_row(row, **options)
    except IneligibleFlight:
        return PreparedBTSRow(flight, None, "ineligible")
    except UnverifiableArrivalTime:
        return PreparedBTSRow(flight, None, "unverifiable_arrival")
    carrier = canonical["OP_UNIQUE_CARRIER"]
    arrival = ArrivalObservation(flight, carrier, observed.outcome_at, observed.outcome_at,
                                 float(canonical["ARR_DELAY"]))
    if arrival.label != label:
        raise ValueError("Prepared arrival conflicts with the BTS label")
    departure_delay = float(_one_value(row, ("DEP_DELAY", "DepDelay")))
    departed = _utc(flight.scheduled_at) + timedelta(minutes=departure_delay)
    departure = DepartureObservation(flight, departed, departed, departure_delay)
    base = None
    exclusion = None
    if include_base:
        try:
            base = extract_rows([csv_record(row, config)], config)[0]
        except InputError:
            exclusion = "invalid_predictors"
    return PreparedBTSRow(flight, ReplayFlight(PriorTarget(flight, carrier), base, arrival, departure),
                          exclusion)
