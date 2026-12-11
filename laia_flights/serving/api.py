"""Flight inference and delayed leaderboard outcomes."""
from collections import Counter
from copy import deepcopy
from threading import Lock
from datetime import datetime, timezone
import sqlite3
from time import perf_counter
from uuid import uuid4

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from laia_flights.features import (
    InputError, fingerprint, input_fields, load_config, normalize_record, parse_value, validate_config,
)
from laia_flights.monitoring.store import (
    LEADERBOARD_MODES, SchemaCompatibilityError, encode_outcome, parse_source_request_id, utc_timestamp,
)
from laia_flights.serving.contract import MAX_BATCH_SIZE, MAX_REQUEST_BYTES, openapi_document


def create_app(predictor=None, config=None, *, monitor=None, model_version=None, clock=None,
               monitor_read_token=None, history_ingestor=None, history=None):
    """Build a flight service using the predictor's frozen feature contract."""
    config = deepcopy(config if config is not None else
                      predictor.config if predictor is not None else load_config())
    validate_config(config)
    config_hash = fingerprint(config)
    if predictor is not None and predictor.config_hash != config_hash:
        raise ValueError("Model/config mismatch: retrain rather than changing serving transforms")
    now = clock or (lambda: datetime.now(timezone.utc))
    counters = Counter()  # Process-lifetime /labels counters for the producer exporter.
    counter_lock = Lock()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    uses_history = any(name.startswith("HISTORY_") for name in input_fields(config))
    if uses_history != (history is not None):
        raise ValueError("History-aware models require an explicit historical serving context")
    if history is not None:
        from laia_flights.serving.history import HistoryServing
        if not isinstance(history, HistoryServing):
            raise ValueError("A model-bound historical serving context is required")
        history.check_ready(config, now())
    if history_ingestor is not None:
        from laia_flights.monitoring.history_ingestion import HistoryIngestor
        if not isinstance(history_ingestor, HistoryIngestor) or history_ingestor.monitor is not monitor:
            raise ValueError("History ingestion requires its matching monitoring store")
        if history is not None and (
                history.timezones != history_ingestor.timezones
                or any(history.stores[mode].path.resolve() != store.path.resolve()
                       for mode, store in history_ingestor.stores.items())):
            raise ValueError("History prediction and ingestion must use the same stores and timezone mapping")
    elif monitor is not None:
        from laia_flights.monitoring.store import MonitoringStore
        if isinstance(monitor, MonitoringStore) and monitor.history_outbox_enabled():
            app.logger.warning("History outbox is enabled but no replay consumer is configured")
    if monitor is not None:
        if not isinstance(model_version, str) or not model_version.strip():
            raise ValueError("Monitoring requires an explicit model version")
        from laia_flights.monitoring.identity import extract_flight_identity
        if monitor_read_token is not None:
            from laia_flights.monitoring.transport import validate_token
            import hmac
            from flask import Response
            monitor_read_token = validate_token(monitor_read_token)

            @app.get("/metrics")
            def monitoring_metrics():
                from laia_flights.monitoring.service import producer_metrics
                if not hmac.compare_digest(request.headers.get("Authorization", "").encode(),
                                           ("Bearer " + monitor_read_token).encode()):
                    return jsonify(error="unauthorized"), 401
                with counter_lock:
                    label_counters = dict(counters)
                body = producer_metrics(monitor, counters=label_counters)
                if history_ingestor is not None:
                    status = monitor.history_outbox_status()
                    body += ("# HELP laia_history_outbox_events History callback receipts by state.\n"
                             "# TYPE laia_history_outbox_events gauge\n")
                    body += "".join(f'laia_history_outbox_events{{state="{state}"}} {count}\n'
                                    for state, count in status.items())
                return Response(body,
                                content_type="text/plain; version=0.0.4; charset=utf-8")

        @app.before_request
        def begin_monitoring():
            # Each HTTP request is distinct; repeated flights within a batch
            # retain their positions rather than being accidentally deduplicated.
            if request.endpoint == "classify":
                g.monitor_id = uuid4().hex
                g.monitor_started = perf_counter()
                g.monitor_time = utc_timestamp(now())
                g.monitor_mode = "manual"
                g.monitor_source_id = None
                g.monitor_predictions = {}

        @app.after_request
        def persist_monitoring(response):
            if not hasattr(g, "monitor_id"):
                return response
            try:
                monitor.record_request(
                    request_id=g.monitor_id, occurred_at=g.monitor_time,
                    model_version=model_version, config_sha256=config_hash,
                    status_code=response.status_code,
                    latency_ms=(perf_counter() - g.monitor_started) * 1000,
                    mode=g.monitor_mode, source_request_id=g.monitor_source_id, validated=True,
                    **(g.monitor_predictions if response.status_code == 200 else {}),
                )
            except Exception:
                # Enabled monitoring promises durable events. Do not acknowledge
                # an unrecorded prediction or leak storage details to a client.
                app.logger.exception("Monitoring event could not be persisted")
                unavailable = jsonify(error="monitoring_unavailable")
                unavailable.status_code = 503
                return unavailable
            response.headers["X-Request-ID"] = g.monitor_id
            return response

    @app.get("/openapi.json")
    def contract():
        """Describe the actual loaded profile rather than a separate static schema."""
        return jsonify(openapi_document(config))

    @app.errorhandler(BadRequest)
    def malformed(_error):
        return jsonify(error="invalid_json", message="Expected a valid JSON request"), 400

    @app.errorhandler(UnsupportedMediaType)
    def wrong_media(_error):
        return jsonify(error="unsupported_media_type", message="Use application/json"), 415

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify(error="request_too_large"), 413

    @app.get("/health")
    def health():
        """Distinguish a running HTTP process from a model ready for prediction."""
        ready = predictor is not None
        result = dict(ready=ready, config_sha256=config_hash)
        if history is not None:
            try:
                history.check_ready(config, now())
                result["history_ready"] = True
            except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
                app.logger.exception("Required historical state is not ready")
                result["history_ready"] = False
                ready = False
            result["ready"] = ready
        if monitor is not None:
            try:
                monitor.check_writable()
                result["monitoring_ready"] = True
            except Exception:
                result["monitoring_ready"] = False
                ready = False
            result["ready"] = ready
        return jsonify(result), 200 if ready else 503

    @app.post("/classify")
    def classify():
        received_at = (g.monitor_time if monitor is not None else now()) if history is not None else None
        payload = request.get_json()
        if not isinstance(payload, dict):
            return jsonify(error="invalid_input"), 400
        if history is not None and (not isinstance(payload.get("mode"), str)
                                    or payload["mode"] not in history.stores):
            app.logger.warning("Historical prediction requires an explicit namespace")
            return jsonify(error="invalid_history_context", details=[{
                "row": None, "field": "mode", "message": "history requires live or sandbox mode"}]), 400
        if monitor is not None:
            # Correlation metadata must never cost a classification: unusable values are recorded as absent.
            mode, source_id = payload.get("mode", "manual"), payload.get("request_id")
            if mode not in LEADERBOARD_MODES and mode != "manual":
                app.logger.warning("Recording an unusable classify mode as manual")
                mode = "manual"
            if source_id is not None:
                try:
                    source_id = parse_source_request_id(source_id)
                except ValueError:
                    app.logger.warning("Ignoring an unusable classify request_id")
                    source_id = None
            g.monitor_mode, g.monitor_source_id = mode, source_id
        instances = payload.get("instances")
        if not isinstance(instances, list) or len(instances) > MAX_BATCH_SIZE:
            return jsonify(error="invalid_input", details=[{
                "row": None, "field": "instances", "message": f"expected an array of up to {MAX_BATCH_SIZE} rows"}]), 400

        rows, fallback, valid_indices, identities = [], [], [], []
        prediction_rows = instances
        if history is not None:
            try:
                rows, identities = history.enrich(instances, payload.get("mode"), config, received_at)
            except InputError as exc:
                app.logger.warning("Historical prediction context rejected")
                return jsonify(error="invalid_history_context", details=exc.errors), 400
            except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
                app.logger.exception("Required historical lookup failed")
                return jsonify(error="history_unavailable"), 503
            prediction_rows = rows
            fallback = [False] * len(rows)
            valid_indices = list(range(len(rows)))
        for i, original in enumerate(instances if history is None else []):
            try:
                normalized = normalize_record(original, config, i)
            except InputError:
                normalized = {}
                if isinstance(original, dict):
                    for field in ("OP_UNIQUE_CARRIER", "ORIGIN"):
                        spec = config["fields"][field]
                        present = [name for name in (field, *spec.get("aliases", ())) if name in original]
                        if len(present) != 1:
                            continue
                        try:
                            normalized[field] = parse_value(original[present[0]], spec)
                        except ValueError:
                            pass
                fallback.append(True)
            else:
                valid_indices.append(i)
                fallback.append(False)
            rows.append(normalized)
            if monitor is not None:
                try:
                    identity = extract_flight_identity(original)
                except ValueError:
                    identity = None
                if identity is not None and any(
                        field in normalized and normalized[field] != value
                        for field, value in identity.items()):
                    identity = None
                identities.append(identity)

        classifications = ["on_time"] * len(rows)
        if valid_indices:
            if predictor is None:
                return jsonify(error="model_unavailable", message="No trained flight model configured"), 503
            size = config["max_batch_size"]
            try:
                for start in range(0, len(valid_indices), size):
                    indices = valid_indices[start:start + size]
                    predicted = predictor.predict([prediction_rows[i] for i in indices])
                    for i, label in zip(indices, predicted, strict=True):
                        # The ledger trusts these classes; one unknown label would block central delivery.
                        if label not in config["classes"]:
                            raise ValueError("Predictor returned an unknown class")
                        classifications[i] = label
            except Exception:
                app.logger.exception("Flight prediction failed")
                return jsonify(error="prediction_failed"), 500
        if monitor is not None:
            g.monitor_predictions = dict(records=rows, classifications=classifications,
                                         flight_identities=identities, fallback=fallback)
        return jsonify(classifications=classifications)

    def receive_labels(payload, mode, received_at):
        if mode == "unknown":
            return dict(error="invalid_labels"), 400
        classes, outcomes = payload.get("labels"), payload.get("outcomes")
        if not isinstance(classes, list) or not isinstance(outcomes, list) or len(classes) > MAX_BATCH_SIZE:
            return dict(error="invalid_labels"), 400
        try:
            source_id = parse_source_request_id(payload.get("request_id"))
        except ValueError:
            return dict(error="invalid_labels"), 400
        # The evaluator does not resend a delivered callback, so one malformed
        # position must not discard the others. None marks a skipped position.
        valid, encoded = [], []
        for i, label in enumerate(classes):
            try:
                if label not in config["classes"] or not isinstance(outcomes[i], dict):
                    raise ValueError
                encoded.append(encode_outcome(outcomes[i]))
                valid.append(label)
            except (IndexError, ValueError, RecursionError):
                valid.append(None)
                encoded.append(None)
        invalid = valid.count(None)
        if monitor is None:
            return dict(status="received", matched=0, inserted=0, duplicates=0, conflicts=0,
                        unmatched=len(valid) - invalid, invalid=invalid), 200
        try:
            counts = monitor.record_outcomes(mode, source_id, received_at, valid, encoded)
        except Exception:
            app.logger.exception("Monitoring labels could not be persisted")
            return dict(error="monitoring_unavailable"), 503
        if history_ingestor is not None:
            try:
                replay = history_ingestor.replay_pending(limit=100)
                status = monitor.history_outbox_status()
                if status["pending"] or status["blocked"] or replay["retry"]:
                    app.logger.warning("History outbox: pending=%s blocked=%s replay_retry=%s",
                                       status["pending"], status["blocked"], replay["retry"])
            except (OSError, sqlite3.Error, SchemaCompatibilityError):
                app.logger.exception("History label replay failed; durable receipts remain pending")
        return dict(status="received", invalid=invalid, **counts), 200

    @app.post("/labels")
    def labels():
        received_at = utc_timestamp(now())
        payload = request.get_json(silent=True)
        mode = payload.get("mode") if isinstance(payload, dict) else None
        mode = mode if mode in LEADERBOARD_MODES else "unknown"
        result, status = receive_labels(payload, mode, received_at)
        with counter_lock:
            counters["laia_monitor_label_deliveries_total", (("mode", mode), ("status", str(status)))] += 1
            for name in ("inserted", "duplicates", "conflicts", "unmatched", "invalid") if status == 200 else ():
                counters["laia_monitor_label_rows_total", (("mode", mode), ("result", name))] += result[name]
        if status == 400 or result.get("invalid") or result.get("conflicts"):
            app.logger.warning("Leaderboard labels not fully applied: status=%s mode=%s invalid=%s conflicts=%s",
                               status, mode, result.get("invalid"), result.get("conflicts"))
        return jsonify(result), status

    return app
