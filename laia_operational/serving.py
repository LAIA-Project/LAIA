"""Build operational model features from request data and received callbacks."""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date, timedelta

from laia_flights.data.historical_rates import _scheduled_flight
from laia_flights.features import extract_rows
from laia_flights.features.hierarchical_priors import PriorTarget, _utc
from laia_flights.monitoring.store import LEADERBOARD_MODES
from laia_operational.availability import PredictionContext
from laia_operational.context import CONTEXT_FEATURES
from laia_operational.features import combine_batch_features
from laia_operational.ingestion import received_events
from laia_operational.priors import PRIOR_FEATURES, OperationalTarget


def _base_rows(instances, config):
    profile = config["profiles"][config["active_profile"]]
    groups = defaultdict(list)
    for index, row in enumerate(instances):
        if not isinstance(row, dict):
            raise ValueError(f"Flight at position {index} must be an object")
        missing = []
        for source in {item["source"] for item in profile}:
            names = (source, *config["fields"][source].get("aliases", ()))
            present = [name for name in names if name in row]
            if len(present) > 1:
                raise ValueError(f"Multiple aliases for {source} at position {index}")
            if not present or row[present[0]] is None:
                missing.append(source)
        groups[tuple(sorted(missing))].append(index)

    results = [None] * len(instances)
    for missing, indices in groups.items():
        partial = deepcopy(config)
        partial["extra_fields"] = "ignore"
        partial["profiles"][partial["active_profile"]] = [
            item for item in profile if item["source"] not in missing
        ]
        values = extract_rows([instances[index] for index in indices], partial)
        for index, row in zip(indices, values, strict=True):
            for item in profile:
                if item["source"] not in missing:
                    continue
                if item["encoding"] == "cyclic":
                    row[item["name"] + "_sin"] = None
                    row[item["name"] + "_cos"] = None
                else:
                    row[item["name"]] = "__MISSING__" if item["encoding"] == "categorical" else None
            results[index] = row
    return results


def build_request_features(instances, mode, received_at, config, timezones, ledger, *, max_history_rows):
    """Return ordered feature rows and exclusion counts without using outcomes as inputs.

    Schedules that cannot be resolved contribute no timed context; their
    model features remain missing rather than assuming an airport timezone.
    """
    if not isinstance(instances, list) or not 1 <= len(instances) <= config["max_batch_size"]:
        raise ValueError("Request must contain a supported nonempty batch")
    if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
        raise ValueError("Expected live or sandbox mode")
    if type(max_history_rows) is not int or max_history_rows < 1:
        raise ValueError("A positive history-row limit is required")
    receipt = _utc(received_at)
    base = _base_rows(instances, config)
    targets, positions, schedules, counts = [], [], {}, Counter()
    required = ("FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM", "ORIGIN",
                "DEST", "CRS_DEP_TIME", "CRS_ELAPSED_TIME")
    for index, row in enumerate(instances):
        if any(row.get(name) is None for name in required):
            counts["missing_schedule_fields"] += 1
            continue
        if row["ORIGIN"] not in timezones.zones:
            counts["unknown_origin_timezone"] += 1
            continue
        try:
            day = date.fromisoformat(row["FL_DATE"])
            flight = _scheduled_flight(row, day, timezones.zones, config)
            target = OperationalTarget(
                PredictionContext(mode, flight.identity, flight.day, receipt, flight.scheduled_at),
                PriorTarget(flight, row["OP_UNIQUE_CARRIER"]),
            )
        except (KeyError, TypeError, ValueError):
            counts["unverifiable_schedule"] += 1
            continue
        previous = schedules.get(flight.identity)
        if previous is not None and (
            previous != flight or previous.scheduled_at.isoformat() != flight.scheduled_at.isoformat()
        ):
            raise ValueError("Conflicting schedules for the same flight identity")
        schedules[flight.identity] = flight
        targets.append(target)
        positions.append(index)

    if any(set(row) & (set(PRIOR_FEATURES) | set(CONTEXT_FEATURES)) for row in base):
        raise ValueError("Operational feature names collide")
    results = [
        {**row, **dict.fromkeys((*PRIOR_FEATURES, *CONTEXT_FEATURES))}
        for row in base
    ]
    if targets:
        departures = [_utc(item.target.flight.scheduled_at) for item in targets]
        rows = ledger.received_history(
            mode, max(item.context.flight_date for item in targets), receipt, max_rows=max_history_rows,
            earliest_event_at=min(departures) - timedelta(days=30), latest_event_at=max(departures),
        )
        arrivals, departures, history_counts = received_events(rows, mode, config, timezones)
        features = combine_batch_features(
            targets, [base[index] for index in positions], schedules.values(), arrivals, departures,
        )
        for index, row in zip(positions, features, strict=True):
            results[index] = row
        counts.update({f"history_{name}": count for name, count in history_counts.items()})
    counts["resolved_schedules"] = len(targets)
    return results, dict(counts)
