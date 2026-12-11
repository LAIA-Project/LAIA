"""Reconstruct callback event times from stored request and outcome fields."""
from collections import Counter
from datetime import date, datetime, timedelta
import math

from laia_flights.data.historical_rates import _scheduled_flight
from laia_flights.features.hierarchical_context import DepartureObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation, _utc
from laia_flights.features.historical_rates import UnverifiableArrivalTime, observed_arrival_label
from laia_flights.monitoring.store import LEADERBOARD_MODES
from laia_operational.availability import ReceivedOutcome
from laia_operational.context import OperationalDeparture
from laia_operational.priors import OperationalArrival


def received_events(rows, mode, config, timezones):
    """Return verified arrivals/departures and explicit exclusion counts."""
    if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
        raise ValueError("Expected live or sandbox mode")
    arrivals, departures, counts, seen = [], [], Counter(), {}
    for row in rows:
        instance, outcome = row["instance"], row["outcome"]
        required = ("DEP_DELAY", "ACTUAL_ELAPSED_TIME", "ARR_TIME", "ARR_DELAY")
        if any(outcome.get(name) is None for name in required):
            counts["missing_outcome_fields"] += 1
            continue
        try:
            finite = all(type(outcome[name]) in (int, float) and math.isfinite(outcome[name]) for name in required)
        except OverflowError:
            finite = False
        if not finite:
            counts["invalid_outcome_fields"] += 1
            continue
        if int(outcome["ARR_TIME"]) != outcome["ARR_TIME"]:
            counts["invalid_outcome_fields"] += 1
            continue
        origin, destination = instance.get("ORIGIN"), instance.get("DEST")
        if origin not in timezones.zones or destination not in timezones.zones:
            counts["unknown_timezone"] += 1
            continue
        try:
            day = date.fromisoformat(instance["FL_DATE"])
            flight = _scheduled_flight(instance, day, timezones.zones, config)
            observed = observed_arrival_label(
                flight, row["label"], departure_delay_minutes=outcome["DEP_DELAY"],
                actual_elapsed_minutes=outcome["ACTUAL_ELAPSED_TIME"],
                actual_arrival_clock=int(outcome["ARR_TIME"]), destination_timezone=timezones.zones[destination],
            )
        except (KeyError, TypeError, UnverifiableArrivalTime, ValueError):
            counts["unverifiable_timing_or_identity"] += 1
            continue
        arrival = ArrivalObservation(flight, instance["OP_UNIQUE_CARRIER"], observed.outcome_at,
                                     observed.outcome_at, outcome["ARR_DELAY"])
        if arrival.label != row["label"]:
            raise ValueError("Stored label conflicts with arrival delay")
        departed = _utc(flight.scheduled_at) + timedelta(minutes=outcome["DEP_DELAY"])
        departure = DepartureObservation(flight, departed, departed, outcome["DEP_DELAY"])
        previous = seen.get(flight.identity)
        if previous is not None:
            if previous != (arrival, departure):
                raise ValueError("Conflicting outcomes for the same flight identity")
            counts["duplicate_flight"] += 1
            continue
        seen[flight.identity] = (arrival, departure)
        receipt = datetime.fromisoformat(row["received_at"].replace("Z", "+00:00"))
        received = ReceivedOutcome(mode, flight.identity, flight.day, receipt, arrival.arrived_at)
        arrivals.append(OperationalArrival(received, arrival))
        departures.append(OperationalDeparture(received, departure))
        counts["usable"] += 1
    return arrivals, departures, dict(counts)
