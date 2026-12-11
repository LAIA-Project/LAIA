"""Conservative availability rules for delayed evaluator outcomes."""
from dataclasses import dataclass
from datetime import date, datetime


_MODES = frozenset({"live", "sandbox"})


def _aware(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A timezone-aware timestamp is required")


@dataclass(frozen=True)
class PredictionContext:
    mode: str
    identity: str
    flight_date: date
    received_at: datetime
    scheduled_departure: datetime | None

    def __post_init__(self):
        if (not isinstance(self.mode, str) or self.mode not in _MODES
                or not isinstance(self.identity, str) or not self.identity):
            raise ValueError("A valid mode and flight identity are required")
        if type(self.flight_date) is not date:
            raise ValueError("A flight date is required")
        _aware(self.received_at)
        if self.scheduled_departure is not None:
            _aware(self.scheduled_departure)


@dataclass(frozen=True)
class ReceivedOutcome:
    mode: str
    identity: str
    flight_date: date
    received_at: datetime
    arrived_at: datetime | None

    def __post_init__(self):
        if (not isinstance(self.mode, str) or self.mode not in _MODES
                or not isinstance(self.identity, str) or not self.identity):
            raise ValueError("A valid mode and flight identity are required")
        if type(self.flight_date) is not date:
            raise ValueError("A flight date is required")
        _aware(self.received_at)
        if self.arrived_at is not None:
            _aware(self.arrived_at)


def outcome_exclusion(context: PredictionContext, outcome: ReceivedOutcome) -> str | None:
    """Return an explicit exclusion reason, or None when history may be used.

    Receipt times use the server clock. Flight event times use the evaluator's
    historical timeline; the two clocks are deliberately never compared.
    """
    if outcome.mode != context.mode:
        return "different_mode"
    if outcome.identity == context.identity:
        return "target_flight"
    if outcome.received_at >= context.received_at:
        return "not_yet_received"
    if outcome.flight_date >= context.flight_date:
        return "same_or_future_flight_date"
    if context.scheduled_departure is None or outcome.arrived_at is None:
        return "unverifiable_event_time"
    if outcome.arrived_at >= context.scheduled_departure:
        return "arrival_not_before_departure"
    return None
