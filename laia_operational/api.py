"""Inference-only HTTP API for a separately verified operational cascade."""
from datetime import datetime, timezone
import math
import sqlite3
from time import perf_counter

from flask import Flask, jsonify, request

from laia_flights.features import InputError, fingerprint, validate_config
from laia_flights.monitoring.store import CLASSES, LEADERBOARD_MODES, encode_outcome, parse_source_request_id
from laia_flights.serving.contract import MAX_REQUEST_BYTES
from laia_operational.monitoring import OperationalMonitoringStore
from laia_operational.serving import build_request_features


def create_app(predictor, config, timezones, store, *, model_version, expected_features,
               max_history_rows, clock=None):
    """Create an API only after the caller has verified the frozen model."""
    validate_config(config)
    if predictor is None or not callable(getattr(predictor, "predict", None)):
        raise ValueError("A verified cascade predictor is required")
    if not isinstance(store, OperationalMonitoringStore):
        raise ValueError("An operational monitoring store is required")
    if fingerprint(config) != fingerprint(store.config) or timezones.sha256 != store.timezones.sha256:
        raise ValueError("Operational feature store configuration differs")
    if not isinstance(model_version, str) or not model_version.strip():
        raise ValueError("A model version is required")
    if (not isinstance(expected_features, (list, tuple)) or not expected_features
            or any(not isinstance(item, str) or not item for item in expected_features)
            or len(set(expected_features)) != len(expected_features)):
        raise ValueError("A unique frozen feature contract is required")
    if type(max_history_rows) is not int or max_history_rows < 1:
        raise ValueError("A positive history-row limit is required")
    now = clock or (lambda: datetime.now(timezone.utc))
    expected, config_sha = set(expected_features), fingerprint(config)
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES

    @app.get("/health")
    def health():
        try:
            store.monitor.check_writable()
        except (OSError, sqlite3.Error, ValueError):
            app.logger.exception("Operational monitoring database is unavailable")
            return jsonify(ready=False), 503
        return jsonify(ready=True, config_sha256=config_sha), 200

    @app.post("/classify")
    def classify():
        started = perf_counter()
        payload = request.get_json()
        if not isinstance(payload, dict):
            return jsonify(error="invalid_input"), 400
        mode, source_id, instances = payload.get("mode"), payload.get("request_id"), payload.get("instances")
        try:
            if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
                raise ValueError("Expected live or sandbox mode")
            source_id = parse_source_request_id(source_id)
            if not isinstance(instances, list) or not 1 <= len(instances) <= config["max_batch_size"]:
                raise ValueError("Invalid batch size")
            saved = store.existing(mode, source_id, instances)
        except ValueError:
            app.logger.warning("Invalid or conflicting operational request")
            return jsonify(error="invalid_input"), 400
        except (OSError, sqlite3.Error):
            app.logger.exception("Operational request lookup failed")
            return jsonify(error="monitoring_unavailable"), 503
        if saved is not None:
            return jsonify(classifications=saved)
        received_at = now()
        try:
            rows, counts = build_request_features(
                instances, mode, received_at, config, timezones, store, max_history_rows=max_history_rows,
            )
        except InputError as exc:
            return jsonify(error="invalid_input", details=exc.errors), 400
        except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
            app.logger.exception("Operational feature calculation failed")
            return jsonify(error="feature_store_unavailable"), 503
        if any(set(row) != expected for row in rows):
            app.logger.error("Operational features differ from the frozen model contract")
            return jsonify(error="feature_contract_mismatch"), 503
        if any(value for name, value in counts.items() if name not in ("resolved_schedules", "history_usable")):
            app.logger.warning("Operational feature exclusions: %s", counts)
        try:
            classifications = list(predictor.predict(rows))
            if len(classifications) != len(rows) or any(label not in CLASSES for label in classifications):
                raise ValueError("Predictor returned invalid classifications")
        except Exception:
            app.logger.exception("Operational cascade prediction failed")
            return jsonify(error="prediction_failed"), 500
        try:
            saved = store.record_request(
                mode, source_id, instances, classifications, received_at,
                model_version=model_version, config_sha256=config_sha,
                latency_ms=(perf_counter() - started) * 1000,
                fallback=[row["origin_scheduled_departures"] is None for row in rows],
            )
        except ValueError:
            app.logger.warning("Operational request conflicts with a prior request")
            return jsonify(error="invalid_input"), 400
        except (OSError, sqlite3.Error):
            app.logger.exception("Operational prediction could not be recorded")
            return jsonify(error="monitoring_unavailable"), 503
        return jsonify(classifications=saved["classifications"])

    @app.post("/labels")
    def labels():
        payload = request.get_json()
        if not isinstance(payload, dict):
            return jsonify(error="invalid_labels"), 400
        mode, classes, outcomes = payload.get("mode"), payload.get("labels"), payload.get("outcomes")
        try:
            source_id = parse_source_request_id(payload.get("request_id"))
            if (not isinstance(mode, str) or mode not in LEADERBOARD_MODES
                    or not isinstance(classes, list) or not isinstance(outcomes, list)
                    or len(classes) > config["max_batch_size"]):
                raise ValueError("Invalid callback envelope")
        except ValueError:
            return jsonify(error="invalid_labels"), 400
        valid, encoded = [], []
        for index, label in enumerate(classes):
            try:
                if not isinstance(label, str) or label not in CLASSES or not isinstance(outcomes[index], dict):
                    raise ValueError("Invalid callback position")
                outcome = outcomes[index]
                delay = outcome.get("ARR_DELAY")
                if delay is not None:
                    if type(delay) not in (int, float) or not math.isfinite(delay):
                        raise ValueError("Invalid arrival delay")
                    derived = "on_time" if delay < 15 else "moderate_delay" if delay < 60 else "severe_delay"
                    if label != derived:
                        raise ValueError("Label conflicts with arrival delay")
                encoded.append(encode_outcome(outcome))
                valid.append(label)
            except (IndexError, ValueError, TypeError, OverflowError, RecursionError):
                valid.append(None)
                encoded.append(None)
        try:
            counts = store.record_outcomes(mode, source_id, now(), valid, encoded)
        except (OSError, sqlite3.Error, ValueError):
            app.logger.exception("Operational callback could not be recorded")
            return jsonify(error="monitoring_unavailable"), 503
        invalid = valid.count(None)
        if invalid or counts["conflicts"] or counts["unmatched"] or counts["history_excluded"]:
            app.logger.warning("Operational callback not fully applied: invalid=%s counts=%s", invalid, counts)
        return jsonify(status="received", invalid=invalid, **counts)

    return app
