"""Authenticated central ingestion, windowed reports and Prometheus exposition.

This service is separate from public flight inference. Label imports are an
operator CLI action; no public endpoint can alter ground truth.
"""
from datetime import datetime, timedelta, timezone
import hmac
import json
import math

from flask import Flask, Response, jsonify, request

from laia_flights.monitoring.report import build_report
from laia_flights.monitoring.store import utc_timestamp


def report_for(store, *, start=None, end=None, as_of=None, baseline_start=None,
               baseline_end=None, baseline_previous_window=False, model_version=None,
               thresholds=None, service_window_seconds=300):
    """Use explicit, half-open observation windows and label-availability cutoff."""
    cutoff = utc_timestamp(as_of if as_of is not None else datetime.now(timezone.utc))
    end = utc_timestamp(end if end is not None else cutoff)
    explicit_start = start is not None
    label_delay = (thresholds or {}).get("expected_label_delay_seconds", 172800)
    if type(label_delay) not in {int, float} or not math.isfinite(label_delay) or label_delay < 0:
        raise ValueError("Expected a finite nonnegative label delay")
    if (type(service_window_seconds) not in {int, float}
            or not math.isfinite(service_window_seconds) or service_window_seconds <= 0):
        raise ValueError("Expected a finite positive service window")
    # A 24h prediction window with a 48h label SLA would expire every prediction
    # before its label is due. Keep a longer model cohort and a short independent
    # service window, so late model outcomes and current failures both remain visible.
    start = utc_timestamp(start if start is not None else (
        datetime.fromisoformat(end.replace("Z", "+00:00"))
        - timedelta(seconds=max(7 * 86400, label_delay + 86400))))
    if not start < end <= cutoff:
        raise ValueError("Require start < end <= as_of")
    if baseline_previous_window:
        if baseline_start or baseline_end:
            raise ValueError("Choose explicit baseline or previous-window baseline")
        duration = (datetime.fromisoformat(end.replace("Z", "+00:00"))
                    - datetime.fromisoformat(start.replace("Z", "+00:00")))
        baseline_end = start
        baseline_start = utc_timestamp(
            datetime.fromisoformat(start.replace("Z", "+00:00")) - duration)
    if (baseline_start is None) != (baseline_end is None):
        raise ValueError("Both baseline boundaries are required")
    baseline = None
    if baseline_start is not None and baseline_end is not None:
        baseline_start, baseline_end = map(utc_timestamp, (baseline_start, baseline_end))
        if not baseline_start < baseline_end <= start:
            raise ValueError("Baseline must be earlier and disjoint from current window")
        baseline = store.snapshot(start=baseline_start, end=baseline_end,
                                  as_of=cutoff, model_version=model_version)
    snapshot = store.snapshot(start=start, end=end, as_of=cutoff, model_version=model_version)
    report = build_report(snapshot, baseline=baseline, as_of=cutoff, **(thresholds or {}))
    service_start = start if explicit_start else utc_timestamp(
        datetime.fromisoformat(end.replace("Z", "+00:00")) - timedelta(seconds=service_window_seconds))
    if service_start != start:
        service_requests = [row for row in snapshot["requests"] if row["occurred_at"] >= service_start]
        service_report = build_report({"requests": service_requests, "predictions": []},
                                      as_of=cutoff, **(thresholds or {}))
        report["service"] = service_report["service"]
        report["alerts"] = [a for a in report["alerts"] if a["scope"] != "service"] + service_report["alerts"]
    report["window"] = dict(start=start, end=end, as_of=cutoff,
                            baseline_start=baseline_start, baseline_end=baseline_end,
                            service_start=service_start, service_end=end)
    report["generated_at"] = cutoff
    report["last_event_at"] = max((r["occurred_at"] for r in snapshot["requests"]), default=None)
    return report


def _sample(name, value, labels=None):
    if value is None:
        return ""
    suffix = ""
    if labels:
        # JSON quoting gives the required escaping for newlines, slashes and quotes.
        suffix = "{" + ",".join(f"{k}={json.dumps(str(v), ensure_ascii=False)}"
                                for k, v in sorted(labels.items())) + "}"
    return f"{name}{suffix} {float(value):.12g}\n"


def prometheus_metrics(report):
    """Windowed quantities are gauges. Undefined model metrics are omitted."""
    lines = ["# Windowed monitoring gauges; absent metrics mean not evaluable.\n"]
    service = report["service"]
    for outcome, key in (("success", "success_count"), ("client_error", "client_error_count"),
                         ("server_error", "server_error_count")):
        lines.append(_sample("laia_monitor_requests", service[key], {"outcome": outcome}))
    latency = service["p95_latency_ms"]
    lines.append(_sample("laia_monitor_request_p95_seconds", None if latency is None else latency / 1000))
    lines.append(_sample("laia_monitor_report_generated_timestamp_seconds",
                         datetime.fromisoformat(report["generated_at"].replace("Z", "+00:00")).timestamp()))
    if report.get("last_event_at"):
        lines.append(_sample("laia_monitor_last_event_timestamp_seconds",
                             datetime.fromisoformat(report["last_event_at"].replace("Z", "+00:00")).timestamp()))
    for model in report["models"]:
        identity = {k: model[k] for k in ("model_version", "config_sha256")}
        groups = [("overall", "all", model["overall"])]
        for scope, values in model["subgroups"].items():
            groups.extend((scope, name, group) for name, group in values.items())
        for scope, name, group in groups:
            labels = dict(identity, scope=scope, group=name)
            lines.append(_sample("laia_monitor_predictions", group["n"] + group["pending_count"], labels))
            lines.append(_sample("laia_monitor_labeled_predictions", group["n"], labels))
            lines.append(_sample("laia_monitor_label_coverage", group["label_coverage"], labels))
            lines.append(_sample("laia_monitor_mature_label_coverage", group["mature_label_coverage"], labels))
            if group.get("metrics"):
                for field in ("macro_f1", "severe_recall"):
                    lines.append(_sample("laia_monitor_" + field, group["metrics"][field], labels))
        for field, drift in model["drift"].get("fields", {}).items():
            lines.append(_sample("laia_monitor_drift_score", drift.get("value"), dict(identity, field=field)))
    for alert in report["alerts"]:
        labels = {k: alert.get(k) or "" for k in
                  ("kind", "scope", "group", "model_version", "config_sha256", "metric")}
        lines.append(_sample("laia_monitor_alert_active", 1, labels))
    return "".join(lines)


def producer_metrics(store, checkpoint="central"):
    """Expose durable queue pressure separately from central model reports."""
    queue = store.queue_status(checkpoint)
    text = _sample("laia_monitor_pending_events", queue["pending_count"])
    text += _sample("laia_monitor_spool_last_sequence", queue["last_sequence"])
    if queue["oldest_pending_at"]:
        text += _sample("laia_monitor_oldest_pending_timestamp_seconds",
                        datetime.fromisoformat(queue["oldest_pending_at"].replace("Z", "+00:00")).timestamp())
    return text


def create_monitoring_app(store, *, ingest_token, read_token, report_options=None):
    """Keep write and read credentials distinct; health exposes no event data."""
    from laia_flights.monitoring.transport import validate_token
    ingest_token, read_token = map(validate_token, (ingest_token, read_token))
    if hmac.compare_digest(ingest_token, read_token):
        raise ValueError("Use distinct read and ingestion tokens")
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

    @app.before_request
    def authenticate():
        if request.path == "/healthz":
            return None
        expected = ingest_token if request.path == "/ingest" else read_token
        supplied = request.headers.get("Authorization", "")
        bearer = supplied[7:] if supplied.startswith("Bearer ") else ""
        basic = request.authorization
        basic_valid = (request.method == "GET" and basic is not None and basic.type == "basic"
                       and basic.username == "monitor" and hmac.compare_digest(
                           (basic.password or "").encode(), expected.encode()))
        if not basic_valid and not hmac.compare_digest(bearer.encode(), expected.encode()):
            return Response("Authentication required", 401,
                            {"WWW-Authenticate": 'Basic realm="Flight monitoring"'})
        return None

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/healthz")
    def health():
        try:
            store.check_writable()
        except Exception:
            return jsonify(ready=False), 503
        return jsonify(ready=True)

    @app.post("/ingest")
    def ingest():
        payload = request.get_json(silent=True)
        if (not isinstance(payload, dict) or set(payload) != {"events"}
                or not isinstance(payload["events"], list) or not 1 <= len(payload["events"]) <= 100):
            return jsonify(error="expected_1_to_100_events"), 400
        try:
            result = store.import_requests(payload["events"])
        except (ValueError, TypeError, KeyError):
            return jsonify(error="invalid_or_conflicting_events"), 400
        return jsonify(result)

    @app.get("/report")
    def report():
        return jsonify(report_for(store, **(report_options or {})))

    @app.get("/metrics")
    def metrics():
        return Response(prometheus_metrics(report_for(store, **(report_options or {}))),
                        content_type="text/plain; version=0.0.4; charset=utf-8")

    return app
