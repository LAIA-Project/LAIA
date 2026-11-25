"""Private test notification receiver; never sends mail or external messages."""
from datetime import datetime, timezone
import hmac
import json
import os
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request


def create_sink_app(output, token):
    from laia_flights.monitoring.transport import validate_token
    token = validate_token(token)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    lock = Lock()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

    @app.get("/healthz")
    def health():
        return jsonify(ready=True)

    @app.post("/alerts")
    def receive():
        expected = "Bearer " + token
        if not hmac.compare_digest(request.headers.get("Authorization", "").encode(), expected.encode()):
            return jsonify(error="unauthorized"), 401
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("alerts"), list):
            return jsonify(error="invalid_alerts"), 400
        allowed = {"alertname", "kind", "scope", "group", "model_version", "config_sha256", "severity", "instance", "job",
                   "mode"}
        alerts = []
        for alert in body["alerts"]:
            if not isinstance(alert, dict) or not isinstance(alert.get("labels"), dict):
                return jsonify(error="invalid_alerts"), 400
            alerts.append({"status": str(alert.get("status", ""))[:64],
                           "labels": {k: str(v)[:256] for k, v in alert["labels"].items() if k in allowed}})
        event = {"received_at": datetime.now(timezone.utc).isoformat(), "alerts": alerts}
        with lock, output.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return jsonify(received=len(alerts))

    return app
