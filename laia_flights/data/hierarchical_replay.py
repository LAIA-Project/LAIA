"""Bounded BTS replay preparation for the reduced-input research pipeline."""
from collections import Counter
from datetime import date, timedelta
import hashlib
import json
import math

from laia_flights.data import canonical_row, csv_record, severity
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.data.historical_rates import (
    UnverifiableHistorySchedule,
    _one_value,
    prepare_history_row,
    prepare_scheduled_history_flight,
)
from laia_flights.features import InputError, extract_rows, fingerprint
from laia_flights.features.hierarchical_context import DepartureObservation, ScheduleObservation
from laia_flights.features.hierarchical_priors import ArrivalObservation, PriorTarget, _utc
from laia_flights.features.hierarchical_research import build_research_features
from laia_flights.features.historical_rates import UnverifiableArrivalTime
from laia_flights.monitoring.identity import IneligibleFlight
from laia_flights.training.hierarchical_research import ResearchExample


def prepare_bts_replay(rows, feature_config, timezones, *,
                       history_start, history_end, schedule_publication_at,
                       max_source_rows, target_identities=None):
    """Prepare a bounded, explicitly optimistic simulation from BTS rows.

    Every final BTS schedule is assumed available at `schedule_publication_at`;
    event receipt is simulated at event time. The caller must provide all rows
    in the selected history interval, not a sampled context population.
    """
    if not isinstance(timezones, AirportTimezones):
        raise ValueError("A verified airport timezone mapping is required")
    if type(history_start) is not date or type(history_end) is not date or history_start >= history_end:
        raise ValueError("A valid development interval is required")
    _utc(schedule_publication_at)
    if type(max_source_rows) is not int or max_source_rows < 1:
        raise ValueError("An explicit positive source-row budget is required")
    if target_identities is not None:
        target_identities = set(target_identities)
        if not target_identities or any(not isinstance(value, str) or not value for value in target_identities):
            raise ValueError("Target identities must be nonempty strings")

    schedules, departures, arrivals, candidates, base_rows = [], [], [], [], []
    counts = Counter()
    seen_targets = set()
    source_digest = hashlib.sha256()
    for raw in rows:
        counts["source_rows"] += 1
        if counts["source_rows"] > max_source_rows:
            raise ValueError("BTS replay exceeded its source-row budget")
        encoded = json.dumps(raw, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        source_digest.update(len(encoded).to_bytes(8, "big"))
        source_digest.update(encoded)
        try:
            flight = prepare_scheduled_history_flight(
                raw, config=feature_config, origin_timezones=timezones.zones,
                history_start=history_start, history_end=history_end,
            )
        except UnverifiableHistorySchedule:
            counts["invalid_schedule"] += 1
            continue
        schedules.append(ScheduleObservation(flight, schedule_publication_at))
        canonical = canonical_row(raw, feature_config)
        delay_value = _one_value(raw, ("DEP_DELAY", "DepDelay"))
        try:
            departure_delay = float(delay_value)
        except (TypeError, ValueError):
            departure_delay = float("nan")
        if math.isfinite(departure_delay):
            departed = _utc(flight.scheduled_at) + timedelta(minutes=departure_delay)
            departures.append(DepartureObservation(flight, departed, departed, departure_delay))
        else:
            counts["invalid_departure_delay"] += 1

        label, reason = severity(canonical)
        if reason is not None:
            counts[f"outcome_{reason}"] += 1
            continue
        try:
            observed = prepare_history_row(
                raw, config=feature_config, origin_timezones=timezones.zones,
                history_start=history_start, history_end=history_end,
            )
        except IneligibleFlight:
            counts["ineligible"] += 1
            continue
        except UnverifiableArrivalTime:
            counts["unverifiable_arrival"] += 1
            continue
        carrier = canonical["OP_UNIQUE_CARRIER"]
        arrivals.append(ArrivalObservation(
            flight, carrier, observed.outcome_at, observed.available_at, float(canonical["ARR_DELAY"]),
        ))
        if target_identities is not None and flight.identity not in target_identities:
            continue
        try:
            base = csv_record(raw, feature_config)
        except InputError:
            counts["invalid_predictors"] += 1
            continue
        candidates.append((PriorTarget(flight, carrier), observed.available_at, label))
        base_rows.append(base)
        seen_targets.add(flight.identity)
    if target_identities is not None and seen_targets != target_identities:
        raise ValueError("Some requested targets were not found or were ineligible")
    if not candidates:
        raise ValueError("BTS replay requires at least one eligible target")
    targets = [item[0] for item in candidates]
    additional = build_research_features(
        targets, schedules, departures, arrivals, schedule_source="simulated_bts_final_schedule",
    )
    base_features = extract_rows(base_rows, feature_config)
    if any(set(base) & set(extra) for base, extra in zip(base_features, additional, strict=True)):
        raise ValueError("Base and historical research feature names collide")
    examples = [
        ResearchExample(
            target.flight.identity, target.cutoff, available_at, label, {**base, **extra},
        )
        for (target, available_at, label), base, extra in zip(candidates, base_features, additional, strict=True)
    ]
    return examples, {
        "schedule_source": "simulated_bts_final_schedule",
        "schedule_publication_at": schedule_publication_at.isoformat(),
        "event_availability": "simulated_at_event",
        "aircraft_weather_queue": "unavailable",
        "airport_timezone_sha256": timezones.sha256,
        "timezone_rules_identity": "unverified_system_zoneinfo",
        "feature_config_sha256": fingerprint(feature_config),
        "source_rows_sha256": source_digest.hexdigest(),
        "source_hash_kind": "ordered_canonical_rows_v1",
        "counts": dict(counts),
    }
