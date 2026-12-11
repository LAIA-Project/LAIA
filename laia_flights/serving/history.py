"""Opt-in model-bound historical lookup; no deployment or model loading."""
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
import math
import re
import sqlite3
from types import MappingProxyType

from laia_flights.checkpoint import digest
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.features import InputError, input_fields, normalize_record
from laia_flights.features.historical_rates import Flight
from laia_flights.features.history_events import HistoryEventStore, check_history_schema, read_seed_metadata
from laia_flights.monitoring.history_ingestion import resolve_history_departure
from laia_flights.monitoring.identity import ALIASES, IDENTITY_FIELDS, extract_flight_identity, flight_key
from laia_flights.monitoring.store import utc_timestamp
from laia_flights.training.history_store import _timezone_hashes


class HistoryServing:
    """Use a verified complete release binding; the caller verifies loaded model bytes."""

    def __init__(self, stores, timezones, *, model_binding, seed_sha256):
        if (not isinstance(stores, dict) or set(stores) != {"live", "sandbox"}
                or any(not isinstance(store, HistoryEventStore) or store.namespace != mode
                       for mode, store in stores.items())):
            raise ValueError("Separate live and sandbox history stores are required")
        if (not isinstance(timezones, AirportTimezones) or not isinstance(seed_sha256, dict)
                or set(seed_sha256) != set(stores) or not isinstance(model_binding, dict)
                or not {"model_sha256", "model_configuration_sha256", "history_identity",
                        "natural_history_features"} <= model_binding.keys()):
            raise ValueError("Complete model binding, pinned timezones and per-namespace seed hashes are required")
        options = model_binding["natural_history_features"]
        if (not isinstance(options, dict)
                or set(options) != {"sigma_time", "sigma_duration", "m"}
                or any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0
                       for value in options.values())):
            raise ValueError("Model binding requires positive finite kernel-history settings")
        if any(not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None
               for value in (model_binding["model_sha256"], model_binding["model_configuration_sha256"],
                             timezones.sha256, *seed_sha256.values())):
            raise ValueError("Explicit SHA-256 release identities are required")
        self.stores = dict(stores)
        if self.stores["live"].path.resolve() == self.stores["sandbox"].path.resolve():
            raise ValueError("Live and sandbox history paths must differ")
        self.timezones = AirportTimezones(timezones.sha256, MappingProxyType(dict(timezones.zones)))
        self.model_binding = deepcopy(model_binding)
        self.seed_sha256 = dict(seed_sha256)
        self.timezone_data_sha256 = digest(_timezone_hashes(self.timezones))

    def _verify(self, db, mode, config, at):
        check_history_schema(db, mode)
        metadata = read_seed_metadata(db)
        binding = metadata["model"]
        identity = binding["history_identity"]
        if (metadata.get("kind") != "activated_seed" or metadata.get("namespace") != mode
                or metadata.get("availability_policy") != "seed_activation"
                or metadata.get("seed_sha256") != self.seed_sha256[mode]
                or binding != self.model_binding
                or binding["model_configuration_sha256"] != digest(config)
                or identity != metadata["source"]["identity"]
                or identity["airport_source_sha256"] != self.timezones.sha256
                or identity["airport_mapping_sha256"] != digest(dict(self.timezones.zones))
                or identity["timezone_data_sha256"] != self.timezone_data_sha256
                or utc_timestamp(metadata["activated_at"]) > utc_timestamp(at)):
            raise ValueError("History release, configuration, namespace or activation is incompatible")
        db.execute(
            "SELECT identity, available_us, origin, destination, time_bucket, label, "
            "departure_minutes, predicted_duration FROM history LIMIT 0")
        db.execute("SELECT identity, flight_identity, scheduled_local, sequence FROM receipts LIMIT 0")
        return binding["natural_history_features"]

    def check_ready(self, config, at):
        for mode, store in self.stores.items():
            if store.path.is_symlink() or not store.path.is_file():
                raise ValueError("Required history store is unavailable")
            with closing(sqlite3.connect(store.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                db.execute("BEGIN")
                self._verify(db, mode, config, at)

    def enrich(self, instances, mode, config, at):
        if not isinstance(mode, str) or mode not in self.stores:
            raise InputError([dict(row=None, field="mode", message="history requires live or sandbox mode")])
        cutoff = datetime.fromisoformat(utc_timestamp(at).replace("Z", "+00:00"))
        base = deepcopy(config)
        profile = base["profiles"][base["active_profile"]]
        base["profiles"][base["active_profile"]] = [
            feature for feature in profile if not feature["source"].startswith("HISTORY_")]
        required = set(input_fields(base))
        context_only = {alias for field in IDENTITY_FIELDS if field not in required
                        for alias in (field, *ALIASES[field])}
        internal = {alias for name, spec in config["fields"].items() if name.startswith("HISTORY_")
                    for alias in (name, *spec.get("aliases", ()))}
        records, identities, requests, errors = [], [], [], []
        for index, original in enumerate(instances):
            try:
                identity = extract_flight_identity(original, required=True)
                if any(name in internal or name.startswith("HISTORY_") for name in original):
                    raise ValueError("Historical inputs are generated internally, not accepted from clients")
                record = normalize_record({key: value for key, value in original.items()
                                           if key not in context_only}, base, index)
                if any(field in record and record[field] != value for field, value in identity.items()):
                    raise ValueError("Flight identity conflicts with prediction context")
                scheduled = resolve_history_departure(identity, record, self.timezones)
                if cutoff >= scheduled.astimezone(timezone.utc):
                    raise ValueError("Prediction must precede scheduled departure")
                flight = Flight(
                    flight_key(identity), identity["ORIGIN"], identity["DEST"], scheduled,
                    record["CRS_ELAPSED_TIME"])
            except InputError as exc:
                errors.extend(exc.errors)
            except ValueError as exc:
                errors.append(dict(row=index, field=None, message=str(exc)))
            else:
                records.append(record)
                identities.append(identity)
                requests.append((flight, cutoff))
        if errors:
            raise InputError(errors)
        store = self.stores[mode]
        if store.path.is_symlink() or not store.path.is_file():
            raise ValueError("Required history store is unavailable")
        # Binding and features must be read from the same SQLite snapshot.
        with closing(sqlite3.connect(store.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            options = self._verify(db, mode, config, cutoff)

        def verify(db):
            if self._verify(db, mode, config, cutoff) != options:
                raise ValueError("Historical feature options changed during lookup")

        values = store.batch_model_features(
            requests, sigma_time=options["sigma_time"],
            sigma_duration=options["sigma_duration"], m=options["m"],
            verify_snapshot=verify)
        return [dict(record, **value) for record, value in zip(records, values, strict=True)], identities
