"""Arrival-derived features with separate receipt and flight-event clocks."""
from collections import defaultdict
from dataclasses import dataclass

from laia_flights.features.hierarchical_priors import (
    ArrivalObservation, PriorTarget, _PRIOR_NAMES, _utc, rolling_prior_features,
)
from laia_operational.availability import PredictionContext, ReceivedOutcome

PRIOR_FEATURES = tuple(
    f"prior_{name}_{label}"
    for name in _PRIOR_NAMES for label in ("moderate_delay", "severe_delay")
) + ("origin_hour_severe_rate_30d", "origin_arrival_delay_volatility_14d")


@dataclass(frozen=True)
class OperationalTarget:
    context: PredictionContext
    target: PriorTarget

    def __post_init__(self):
        if not isinstance(self.context, PredictionContext) or not isinstance(self.target, PriorTarget):
            raise ValueError("An operational context and prior target are required")
        flight = self.target.flight
        if (self.context.identity != flight.identity or self.context.flight_date != flight.day
                or self.context.scheduled_departure is None
                or _utc(self.context.scheduled_departure) != _utc(flight.scheduled_at)):
            raise ValueError("Prediction context conflicts with its scheduled flight")


@dataclass(frozen=True)
class OperationalArrival:
    outcome: ReceivedOutcome
    arrival: ArrivalObservation

    def __post_init__(self):
        if not isinstance(self.outcome, ReceivedOutcome) or not isinstance(self.arrival, ArrivalObservation):
            raise ValueError("A received outcome and arrival observation are required")
        flight = self.arrival.flight
        if (self.outcome.identity != flight.identity or self.outcome.flight_date != flight.day
                or self.outcome.arrived_at is None
                or _utc(self.outcome.arrived_at) != _utc(self.arrival.arrived_at)):
            raise ValueError("Received outcome conflicts with its arrival observation")
        if _utc(self.arrival.available_at) != _utc(self.arrival.arrived_at):
            raise ValueError("Arrival observation must use event time; receipt uses the separate server clock")


class _DepartureTarget(PriorTarget):
    @property
    def cutoff(self):
        return _utc(self.flight.scheduled_at)


def arrival_prior_features(targets, arrivals):
    """Compute prior-day arrival features without comparing the two clocks.

    Outcomes must have been received strictly before the request, in the same
    mode, on an earlier flight date. The flight-event cutoff is the scheduled
    departure, not proof of the evaluator's unknown logical request time.
    """
    targets, arrivals = list(targets), list(arrivals)
    if any(not isinstance(item, OperationalTarget) for item in targets):
        raise ValueError("Expected operational targets")
    if any(not isinstance(item, OperationalArrival) for item in arrivals):
        raise ValueError("Expected operational arrivals")
    groups = defaultdict(list)
    for index, item in enumerate(targets):
        context = item.context
        groups[(context.mode, context.flight_date, _utc(context.received_at))].append((index, item))

    results = [None] * len(targets)
    for (mode, flight_date, received_at), group in groups.items():
        eligible = []
        for item in arrivals:
            outcome, arrival = item.outcome, item.arrival
            if (outcome.mode == mode and outcome.flight_date < flight_date
                    and _utc(outcome.received_at) < received_at):
                eligible.append(ArrivalObservation(
                    arrival.flight, arrival.carrier, arrival.arrived_at,
                    arrival.arrived_at, arrival.arrival_delay,
                ))
        batch = [_DepartureTarget(item.target.flight, item.target.carrier) for _, item in group]
        for (index, _), features in zip(group, rolling_prior_features(batch, eligible), strict=True):
            results[index] = features
    return results
