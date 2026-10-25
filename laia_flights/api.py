"""Flight API factory: strict validation from the model's frozen configuration."""
from copy import deepcopy

from flask import Flask, jsonify, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from .features import InputError, fingerprint, load_config, validate_batch, validate_config
from .contract import openapi_document


def create_app(predictor=None, config=None):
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
        return jsonify(ready=predictor is not None, config_sha256=fingerprint(config)), (
            200 if predictor is not None else 503)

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
        return jsonify(classifications=classifications)

    return app
