"""Approved reduced-input feature block for simulated research."""
from laia_flights.features.hierarchical_context import ScheduleObservation, schedule_context_features
from laia_flights.features.hierarchical_priors import ArrivalObservation, rolling_prior_features


def build_research_features(targets, schedules, departures, arrivals, *, schedule_source):
    """Build the 16 approved additional values in target order.

    The simulated schedule source is not evidence that the final BTS schedule
    was known at prediction time. Aircraft, forecast weather and live queue
    inputs are deliberately absent.
    """
    targets, schedules, arrivals = list(targets), list(schedules), list(arrivals)
    if any(not isinstance(item, ScheduleObservation) for item in schedules):
        raise ValueError("Expected scheduled observations")
    if any(not isinstance(item, ArrivalObservation) for item in arrivals):
        raise ValueError("Expected arrival observations")
    schedule_by_id = {item.flight.identity: item.flight for item in schedules}
    for observation in arrivals:
        scheduled = schedule_by_id.get(observation.flight.identity)
        if (scheduled is None or scheduled != observation.flight
                or scheduled.scheduled_at.isoformat() != observation.flight.scheduled_at.isoformat()):
            raise ValueError("Arrival observation conflicts with the scheduled flight")
    priors = rolling_prior_features(targets, arrivals)
    context = schedule_context_features(targets, schedules, departures, source=schedule_source)
    return [{**prior, **current} for prior, current in zip(priors, context, strict=True)]
