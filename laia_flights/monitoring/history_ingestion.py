"""Replay callback receipts into isolated history stores without cross-database assumptions."""
from datetime import date, datetime, time
import json
import logging
import re
import sqlite3

from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.features.historical_rates import (
    AmbiguousLocalDeparture,
    Flight,
    local_departure,
    resolve_ambiguous_departure,
)
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring.identity import (
    IneligibleFlight,
    extract_flight_identity,
    flight_key,
    parse_flight_label,
)
from laia_flights.monitoring.store import MonitoringStore, SchemaCompatibilityError

LOGGER = logging.getLogger(__name__)


def resolve_history_departure(identity, features, timezones):
    """Resolve the same published schedule for prediction and later ingestion."""
    zone = timezones.zones.get(identity["ORIGIN"])
    if zone is None:
        raise ValueError("Origin timezone is unavailable")
    clock = identity["CRS_DEP_TIME"]
    local = datetime.combine(date.fromisoformat(identity["FL_DATE"]), time(clock // 100, clock % 100))
    try:
        return local_departure(local, zone)
    except AmbiguousLocalDeparture:
        destination_zone = timezones.zones.get(identity["DEST"])
        if destination_zone is None or "CRS_ARR_TIME" not in features or "CRS_ELAPSED_TIME" not in features:
            raise ValueError("Ambiguous departure lacks published schedule context") from None
        return resolve_ambiguous_departure(
            local, zone, destination_zone, arrival_clock=features["CRS_ARR_TIME"],
            elapsed_minutes=features["CRS_ELAPSED_TIME"])


class HistoryIngestor:
    """Opt-in callback consumer; replay must also be invoked after interruptions."""

    def __init__(self, monitor, stores, timezones, *, history_validator=None, initialize_outbox=True):
        if not isinstance(monitor, MonitoringStore):
            raise ValueError("A monitoring store is required")
        if not isinstance(stores, dict) or set(stores) != {"live", "sandbox"}:
            raise ValueError("Separate live and sandbox history stores are required")
        if any(not isinstance(store, HistoryEventStore) or store.namespace != mode
               for mode, store in stores.items()):
            raise ValueError("History store namespaces must match their modes")
        if (not isinstance(timezones, AirportTimezones)
                or not re.fullmatch(r"[a-f0-9]{64}", timezones.sha256)):
            raise ValueError("A pinned airport timezone mapping is required")
        self.monitor = monitor
        self.stores = dict(stores)
        self.timezones = timezones
        if history_validator is not None and not callable(history_validator):
            raise ValueError("History release validator must be callable")
        self.history_validator = history_validator
        if type(initialize_outbox) is not bool:
            raise ValueError("History outbox initialization must be explicit boolean")
        if initialize_outbox:
            monitor.enable_history_outbox()
        elif not monitor.history_outbox_enabled():
            raise ValueError("History runtime requires an already initialized monitoring outbox")

    def _resolve(self, identity, features):
        return resolve_history_departure(identity, features, self.timezones)

    def replay_pending(self, *, limit=100):
        """Apply a bounded batch; permanent conflicts remain blocked for remediation."""
        return self._replay_events(self.monitor.history_outbox_events(limit=limit))

    def _replay_events(self, events):
        results = {"applied": 0, "blocked": 0, "retry": 0}
        for event in events:
            if event["flight_identity"] is None:
                if self.monitor.update_history_event(event["sequence"], state="blocked", reason="missing_identity"):
                    results["blocked"] += 1
                continue
            try:
                identity = extract_flight_identity(json.loads(event["flight_identity"]), required=True)
                features = json.loads(event["features"])
                if not isinstance(features, dict):
                    raise ValueError("Invalid prediction context")
                if any(field in features and features[field] != value for field, value in identity.items()):
                    raise ValueError("Prediction context conflicts with flight identity")
            except (ValueError, KeyError, TypeError):
                if self.monitor.update_history_event(event["sequence"], state="blocked",
                                                     reason="invalid_identity_context"):
                    results["blocked"] += 1
                continue
            try:
                outcome = json.loads(event["outcome_context"])
                if not isinstance(outcome, dict):
                    raise ValueError("Invalid outcome context")
                parse_flight_label({**outcome, **identity, "classification": event["classification"]},
                                   available_at=event["received_at"])
            except IneligibleFlight:
                if self.monitor.update_history_event(event["sequence"], state="blocked",
                                                     reason="ineligible_outcome"):
                    results["blocked"] += 1
                continue
            except (ValueError, KeyError, TypeError):
                if self.monitor.update_history_event(event["sequence"], state="blocked",
                                                     reason="invalid_or_conflicting_outcome"):
                    results["blocked"] += 1
                continue
            try:
                if event["scheduled_local"] is None:
                    scheduled = self._resolve(identity, features)
                    source = self.timezones.sha256
                    if not self.monitor.update_history_event(
                            event["sequence"], state="pending", scheduled_local=scheduled.isoformat(),
                            timezone_source=source):
                        continue
                else:
                    scheduled = datetime.fromisoformat(event["scheduled_local"])
                    source = event["timezone_source"]
                flight = Flight(
                    flight_key(identity), identity["ORIGIN"], identity["DEST"], scheduled,
                    features["CRS_ELAPSED_TIME"])
            except SchemaCompatibilityError:
                LOGGER.exception("Monitoring schema is incompatible; durable receipt remains pending")
                results["retry"] += 1
                continue
            except (ValueError, KeyError, TypeError):
                if self.monitor.update_history_event(event["sequence"], state="blocked",
                                                     reason="unresolved_schedule"):
                    results["blocked"] += 1
                continue
            def verify(db):
                try:
                    self.history_validator(event["mode"], db)
                except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as exc:
                    raise OSError("Required history release is unavailable or incompatible") from exc

            try:
                kind = "history-remediation" if event["event_id"].startswith("remediation:") else "callback"
                self.stores[event["mode"]].record(
                    identity, flight, event["classification"], event["received_at"],
                    event_id=event["event_id"], provenance=f"{kind}:airport_sha256:{source}",
                    **({"verify_snapshot": verify} if self.history_validator is not None else {}))
            except (OSError, sqlite3.Error, SchemaCompatibilityError):
                LOGGER.exception("History store write failed; receipt remains pending")
                results["retry"] += 1
                continue
            except (ValueError, KeyError, TypeError):
                if self.monitor.update_history_event(event["sequence"], state="blocked",
                                                     reason="conflicting_history_event"):
                    results["blocked"] += 1
                continue
            try:
                acknowledged = self.monitor.update_history_event(event["sequence"], state="applied")
            except (OSError, sqlite3.Error, SchemaCompatibilityError):
                LOGGER.exception("History acknowledgement failed; durable receipt remains pending")
                results["retry"] += 1
                continue
            if acknowledged:
                results["applied"] += 1
        return results
