"""Day-ordered callback simulation for local cascade development."""
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone

from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget, _utc
from laia_flights.features.historical_rates import Flight
from laia_flights.training.hierarchical_research import ResearchExample
from laia_operational.availability import PredictionContext, ReceivedOutcome
from laia_operational.context import OperationalDeparture
from laia_operational.features import combine_batch_features
from laia_operational.priors import OperationalArrival, OperationalTarget, arrival_prior_features


@dataclass(frozen=True)
class ReplayFlight:
    target: PriorTarget
    base_features: dict | None
    arrival: ArrivalObservation
    departure: DepartureObservation | None

    def __post_init__(self):
        if not isinstance(self.target, PriorTarget) or not isinstance(self.arrival, ArrivalObservation):
            raise ValueError("A replay flight needs a target and an eligible arrival")
        if self.base_features is not None and (not isinstance(self.base_features, dict) or not self.base_features):
            raise ValueError("Replay base features must be a nonempty mapping or None")
        flight = self.target.flight
        if (self.arrival.flight != flight or self.arrival.carrier != self.target.carrier
                or self.arrival.flight.scheduled_at.isoformat() != flight.scheduled_at.isoformat()):
            raise ValueError("Arrival conflicts with the replay target")
        if self.departure is not None and (
            not isinstance(self.departure, DepartureObservation)
            or self.departure.flight != flight
            or self.departure.flight.scheduled_at.isoformat() != flight.scheduled_at.isoformat()
        ):
            raise ValueError("Departure conflicts with the replay target")
        if _utc(self.arrival.available_at) != _utc(self.arrival.arrived_at):
            raise ValueError("Replay arrivals must use event time, not an observed callback")
        if self.departure is not None and _utc(self.departure.available_at) != _utc(self.departure.departed_at):
            raise ValueError("Replay departures must use event time, not an observed callback")


def _callback_time(record):
    flight = record.target.flight
    day_end = datetime.combine(flight.day + timedelta(days=1), time.min, timezone.utc) + timedelta(hours=12)
    arrival = _utc(record.arrival.arrived_at)
    if arrival < day_end:
        return day_end
    return arrival + timedelta(microseconds=1)


def replay_day(records, history, *, day_schedules, batch_size=1000):
    """Replay one local flight date, given earlier complete source records.

    All schedulable request flights must be supplied, including flights with
    no eligible outcome; selecting schedules by outcome would leak labels.
    A simulated callback is after the flight date ends globally and after
    actual arrival. At the UTC day-start replay snapshot, this can delay
    prior-day callbacks by an extra day. It is not an observed receipt or
    known prediction lead time.
    """
    records, history, day_schedules = list(records), list(history), list(day_schedules)
    if not records or any(not isinstance(item, ReplayFlight) for item in records + history):
        raise ValueError("Replay requires target records and valid history")
    if type(batch_size) is not int or not 1 <= batch_size <= 2000:
        raise ValueError("Replay batch size must be between 1 and 2000")
    day = records[0].target.flight.day
    if any(item.target.flight.day != day for item in records):
        raise ValueError("A replay batch must contain one flight date")
    if any(item.base_features is None for item in records):
        raise ValueError("Replay targets require base features")
    if any(not isinstance(item, Flight) or item.day != day for item in day_schedules):
        raise ValueError("Request schedules must contain only the replay flight date")
    if any(item.target.flight.day >= day for item in history):
        raise ValueError("Replay history must precede the target flight date")
    identities = [item.target.flight.identity for item in records + history]
    if len(identities) != len(set(identities)):
        raise ValueError("Replay source contains duplicate flight identities")
    schedules_by_id = {item.identity: item for item in day_schedules}
    if len(schedules_by_id) != len(day_schedules):
        raise ValueError("Request schedules contain duplicate flight identities")
    for record in records:
        flight = record.target.flight
        scheduled = schedules_by_id.get(flight.identity)
        if (scheduled is None or scheduled != flight
                or scheduled.scheduled_at.isoformat() != flight.scheduled_at.isoformat()):
            raise ValueError("Replay target conflicts with the request schedule")
    receipt = datetime.combine(day, time.min, timezone.utc) + timedelta(microseconds=1)
    first_departure = min(_utc(item.target.flight.scheduled_at) for item in records)
    last_departure = max(_utc(item.target.flight.scheduled_at) for item in records)
    observed_arrivals, observed_departures = [], []
    for item in history:
        callback = _callback_time(item)
        if callback >= receipt:
            continue
        flight = item.target.flight
        outcome = ReceivedOutcome("live", flight.identity, flight.day, callback, item.arrival.arrived_at)
        observed_arrivals.append(OperationalArrival(outcome, item.arrival))
        if (item.departure is not None
                and first_departure - timedelta(hours=2) <= _utc(item.departure.departed_at) < last_departure):
            observed_departures.append(OperationalDeparture(outcome, item.departure))
    examples = []
    records_by_id = {item.target.flight.identity: item for item in records}
    ordered = sorted(day_schedules, key=lambda item: (_utc(item.scheduled_at), item.identity))
    all_targets = [
        OperationalTarget(
            PredictionContext("live", item.target.flight.identity, day, receipt,
                              item.target.flight.scheduled_at),
            item.target,
        )
        for item in records
    ]
    priors_by_id = {
        item.target.flight.identity: prior
        for item, prior in zip(records, arrival_prior_features(all_targets, observed_arrivals), strict=True)
    }
    for start in range(0, len(ordered), batch_size):
        schedules = ordered[start:start + batch_size]
        batch = [records_by_id[item.identity] for item in schedules if item.identity in records_by_id]
        if not batch:
            continue
        targets = [
            OperationalTarget(
                PredictionContext("live", item.target.flight.identity, day, receipt,
                                  item.target.flight.scheduled_at),
                item.target,
            )
            for item in batch
        ]
        features = combine_batch_features(
            targets, [item.base_features for item in batch], schedules,
            observed_arrivals, observed_departures,
            priors=[priors_by_id[item.target.flight.identity] for item in batch],
        )
        for item, feature_row in zip(batch, features, strict=True):
            examples.append(ResearchExample(
                item.target.flight.identity, _utc(item.target.flight.scheduled_at), _callback_time(item),
                item.arrival.label, feature_row,
            ))
    return examples
