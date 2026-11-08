"""Flight API factory: strict validation from the model's frozen configuration."""
from copy import deepcopy
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from laia_flights.features import InputError, fingerprint, load_config, validate_batch, validate_config
from laia_flights.serving.contract import openapi_document


def create_app(predictor=None, config=None, *, monitor=None, model_version=None, clock=None,
               monitor_read_token=None):
    """Build an isolated flight service around an optional trusted predictor.

    Prefer the artifact's frozen schema. An explicit configuration is permitted
    only when its fingerprint matches, preventing training/serving skew.
    Without a model, input validation remains available but prediction is unready.
    """
    config = deepcopy(config if config is not None else
                      predictor.config if predictor is not None else load_config())
    validate_config(config)
    if predictor is not None and predictor.config_hash != fingerprint(config):
        raise ValueError("Model/config mismatch: retrain rather than changing serving transforms")
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = config["max_request_bytes"]
    if monitor is not None:
        if not isinstance(model_version, str) or not model_version.strip():
            raise ValueError("Monitoring requires an explicit model version")
        from laia_flights.monitoring.store import utc_timestamp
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
                return Response(producer_metrics(monitor),
                                content_type="text/plain; version=0.0.4; charset=utf-8")

        @app.before_request
        def begin_monitoring():
            # Each HTTP request is distinct; repeated flights within a batch
            # retain their positions rather than being accidentally deduplicated.
            if request.endpoint == "classify":
                g.monitor_id = uuid4().hex
                g.monitor_started = perf_counter()
                g.monitor_time = utc_timestamp(clock() if clock else datetime.now(timezone.utc))
                g.monitor_rows = None
                g.monitor_classes = None
                g.monitor_flight_identities = None

        @app.after_request
        def persist_monitoring(response):
            if not hasattr(g, "monitor_id"):
                return response
            try:
                monitor.record_request(
                    request_id=g.monitor_id, occurred_at=g.monitor_time,
                    model_version=model_version, config_sha256=fingerprint(config),
                    status_code=response.status_code,
                    latency_ms=(perf_counter() - g.monitor_started) * 1000,
                    records=g.monitor_rows if response.status_code == 200 else None,
                    classifications=g.monitor_classes if response.status_code == 200 else None,
                    flight_identities=g.monitor_flight_identities if response.status_code == 200 else None,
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
        result = dict(ready=ready, config_sha256=fingerprint(config))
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
        """Validate the entire batch before returning any ordered classifications."""
        payload = request.get_json()
        if not isinstance(payload, dict) or set(payload) != {"instances"}:
            return jsonify(error="invalid_input", details=[{
                "row": None, "field": "instances", "message": "expected only an instances array"}]), 400
        try:
            rows = validate_batch(payload["instances"], config)
        except InputError as exc:
            return jsonify(error="invalid_input", details=exc.errors), 400
        identities = None
        if monitor is not None:
            # Resolve identity from the original rows: model normalization
            # deliberately discards flight numbers and other unused metadata.
            # Identity is optional monitoring metadata. It must never change the
            # predictor's input or the classification outcome, so an invalid,
            # ambiguous or inconsistent identity is recorded as unknown (None)
            # instead of rejecting a row the model can classify. Such rows stay
            # unmatched at label import, where they are counted and reported.
            identities = []
            for original, normalized in zip(payload["instances"], rows):
                try:
                    identity = extract_flight_identity(original)
                except ValueError:
                    identity = None
                if identity is not None and any(
                        field in normalized and normalized[field] != value
                        for field, value in identity.items()):
                    identity = None
                identities.append(identity)
        if predictor is None:
            return jsonify(error="model_unavailable", message="No trained flight model configured"), 503
        try:
            classifications = list(predictor.predict(rows))
            # Treat count/class violations as internal failures, never as a
            # partially successful batch with silently missing results.
            if len(classifications) != len(rows) or any(c not in config["classes"] for c in classifications):
                raise ValueError("Invalid predictor output")
        except Exception:
            # Retain a server-side traceback while keeping implementation details
            # and potentially sensitive diagnostic data out of the public error.
            app.logger.exception("Flight prediction failed")
            return jsonify(error="prediction_failed"), 500
        if monitor is not None:
            g.monitor_rows = rows
            g.monitor_classes = classifications
            g.monitor_flight_identities = identities
        return jsonify(classifications=classifications)

    return app
