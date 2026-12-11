"""Authenticated central ingestion and cached monitoring reports."""
from datetime import datetime, timedelta, timezone
import hmac
import json
import logging
import math
import sqlite3
from threading import Event, Thread

from flask import Flask, Response, jsonify, request

from laia_flights.monitoring.report import build_report, flight_date_report, percentile
from laia_flights.monitoring.store import LIVE_RETENTION_SECONDS, MODES, SANDBOX_RETENTION_SECONDS
from laia_flights.monitoring.store import retention_cutoffs, utc_timestamp
from laia_flights.monitoring.transport import MAX_LABEL_EVENTS, MAX_REQUEST_BYTES, validate_token


MODEL_WINDOW_SECONDS = 3 * 86400
SANDBOX_WINDOW_SECONDS = 3600
SERVICE_WINDOW_SECONDS = 21600
REPORT_INTERVAL_SECONDS = 60


def report_for(store, *, start=None, end=None, as_of=None, baseline_start=None,
               baseline_end=None, baseline_previous_window=False, model_version=None,
               thresholds=None, service_window_seconds=SERVICE_WINDOW_SECONDS, mode="live",
               model_window_seconds=MODEL_WINDOW_SECONDS, sandbox_window_seconds=SANDBOX_WINDOW_SECONDS):
    """Report a single mode over half-open observation windows."""
    cutoff = utc_timestamp(as_of if as_of is not None else datetime.now(timezone.utc))
    end = utc_timestamp(end if end is not None else cutoff)
    window_seconds = sandbox_window_seconds if mode == "sandbox" else model_window_seconds
    if mode == "sandbox":
        service_window_seconds = sandbox_window_seconds
    for window in (window_seconds, service_window_seconds):
        if not math.isfinite(window) or window <= 0:
            raise ValueError("Report windows must be finite and positive")
    window_end = datetime.fromisoformat(end.replace("Z", "+00:00"))
    service_start = utc_timestamp(start if start is not None else window_end - timedelta(seconds=service_window_seconds))
    start = utc_timestamp(start if start is not None else window_end - timedelta(seconds=window_seconds))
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
                                  as_of=cutoff, model_version=model_version, mode=mode, details=False)
    snapshot = store.snapshot(start=min(start, service_start), end=end, as_of=cutoff,
                              model_version=model_version, mode=mode, details=False)
    last_event_at = snapshot["requests"][-1]["occurred_at"] if snapshot["requests"] else None
    if start > service_start:
        snapshot["predictions"] = [row for row in snapshot["predictions"] if row["occurred_at"] >= start]
    snapshot["requests"] = [row for row in snapshot["requests"] if row["occurred_at"] >= service_start]
    report = build_report(snapshot, baseline=baseline, as_of=cutoff, validated=True, **(thresholds or {}))
    delays = sorted(store.label_delays(received_since=start, observed_before=end, as_of=cutoff,
                                       mode=mode, model_version=model_version))
    report["label_delay_seconds"] = {"p50": percentile(delays, .5), "p95": percentile(delays, .95)}
    report["window"] = dict(start=start, end=end, as_of=cutoff,
                            baseline_start=baseline_start, baseline_end=baseline_end,
                            service_start=service_start, service_end=end)
    report["generated_at"] = cutoff
    report["mode"] = mode
    report["last_event_at"] = last_event_at
    # Per flight date covers all retained data, not the sliding window, so a date never shows a partial count.
    try:
        counts = store.flight_date_counts(mode=mode, as_of=cutoff, model_version=model_version)
    except sqlite3.Error:
        # Display-only view: its failure must not stop the main report from refreshing.
        logging.getLogger(__name__).exception("Flight date report failed")
        report["flight_dates"] = None
    else:
        report["flight_dates"] = flight_date_report(counts, minimum_support=report["thresholds"]["minimum_support"])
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


def _class_shares(metrics, labels, name="laia_monitor_class_share"):
    """Predicted and actual class shares over the same labelled rows, so the two compare directly."""
    matrix = metrics["confusion_matrix"]  # rows are actual classes, columns are predicted classes
    total = sum(map(sum, matrix))
    return [_sample(name, count / total, dict(labels, source=source, **{"class": label}))
            for source, counts in (("predicted", [sum(column) for column in zip(*matrix)]),
                                   ("actual", [sum(row) for row in matrix]))
            for label, count in zip(metrics["class_order"], counts)]


def prometheus_metrics(report):
    """Windowed quantities are gauges. Undefined model metrics are omitted."""
    lines = ["# Windowed monitoring gauges; absent metrics mean not evaluable.\n"]
    service = report["service"]
    mode = {"mode": report["mode"]}
    for outcome, key in (("success", "success_count"), ("client_error", "client_error_count"),
                         ("server_error", "server_error_count")):
        lines.append(_sample("laia_monitor_requests", service[key], dict(mode, outcome=outcome)))
    latency = service["p95_latency_ms"]
    lines.append(_sample("laia_monitor_request_p95_seconds", None if latency is None else latency / 1000, mode))
    lines.append(_sample("laia_monitor_report_generated_timestamp_seconds",
                         datetime.fromisoformat(report["generated_at"].replace("Z", "+00:00")).timestamp(), mode))
    if report.get("last_event_at"):
        lines.append(_sample("laia_monitor_last_event_timestamp_seconds",
                             datetime.fromisoformat(report["last_event_at"].replace("Z", "+00:00")).timestamp(), mode))
    for quantile, value in report["label_delay_seconds"].items():
        lines.append(_sample("laia_monitor_label_delay_seconds", value, dict(mode, percentile=quantile)))
    for model in report["models"]:
        identity = dict(mode, model_version=model["model_version"], config_sha256=model["config_sha256"])
        groups = [("overall", "all", model["overall"])]
        for scope, values in model["subgroups"].items():
            groups.extend((scope, name, group) for name, group in values.items())
        for scope, name, group in groups:
            labels = dict(identity, scope=scope, group=name)
            lines.append(_sample("laia_monitor_predictions", group["n"] + group["pending_count"], labels))
            lines.append(_sample("laia_monitor_labeled_predictions", group["n"], labels))
            lines.append(_sample("laia_monitor_label_coverage", group["label_coverage"], labels))
            lines.append(_sample("laia_monitor_mature_label_coverage", group["mature_label_coverage"], labels))
            lines.append(_sample("laia_monitor_fallback_ratio", group["fallback_ratio"], labels))
            if group.get("metrics"):
                for field in ("macro_f1", "severe_recall"):
                    lines.append(_sample("laia_monitor_" + field, group["metrics"][field], labels))
                lines.extend(_class_shares(group["metrics"], labels))
        for field, drift in model["drift"].get("fields", {}).items():
            lines.append(_sample("laia_monitor_drift_score", drift.get("value"), dict(identity, field=field)))
    for model in report.get("flight_dates") or []:
        identity = dict(mode, model_version=model["model_version"], config_sha256=model["config_sha256"])
        for flight_date, group in model["dates"].items():
            labels = dict(identity, flight_date=flight_date)
            lines.append(_sample("laia_monitor_flight_date_predictions", group["prediction_count"], labels))
            lines.append(_sample("laia_monitor_flight_date_labeled_predictions", group["n"], labels))
            lines.append(_sample("laia_monitor_flight_date_label_coverage", group["label_coverage"], labels))
            if group["metrics"]:
                for field in ("accuracy", "macro_f1", "severe_recall"):
                    lines.append(_sample("laia_monitor_flight_date_" + field, group["metrics"][field], labels))
                lines.extend(_class_shares(group["metrics"], labels, "laia_monitor_flight_date_class_share"))
    for alert in report["alerts"]:
        labels = {k: alert.get(k) or "" for k in
                  ("kind", "scope", "group", "model_version", "config_sha256", "metric")}
        lines.append(_sample("laia_monitor_alert_active", 1, dict(mode, **labels)))
    return "".join(lines)


def producer_metrics(store, checkpoint="central", counters=None):
    """Expose durable queue pressure and the API's /labels counters, keyed by (name, label pairs)."""
    queue = store.queue_status(checkpoint)
    text = "".join(_sample(name, value, dict(labels))
                   for (name, labels), value in sorted((counters or {}).items()))
    text += _sample("laia_monitor_pending_events", queue["pending_count"])
    text += _sample("laia_monitor_spool_last_sequence", queue["last_sequence"])
    if queue["oldest_pending_at"]:
        text += _sample("laia_monitor_oldest_pending_timestamp_seconds",
                        datetime.fromisoformat(queue["oldest_pending_at"].replace("Z", "+00:00")).timestamp())
    return text


def create_monitoring_app(store, *, ingest_token, read_token, report_options=None,
                          report_interval_seconds=REPORT_INTERVAL_SECONDS, live_retention_seconds=LIVE_RETENTION_SECONDS,
                          sandbox_retention_seconds=SANDBOX_RETENTION_SECONDS, clock=None):
    """Serve continuously refreshed snapshots and accept durable producer events."""
    ingest_token, read_token = map(validate_token, (ingest_token, read_token))
    if hmac.compare_digest(ingest_token, read_token):
        raise ValueError("Use distinct read and ingestion tokens")
    if not math.isfinite(report_interval_seconds) or report_interval_seconds <= 0:
        raise ValueError("Report refresh interval must be finite and positive")
    now = clock or (lambda: datetime.now(timezone.utc))
    options = dict(report_options or {})
    as_of = options.pop("as_of", None)
    # A fixed as_of or window end replays historical evidence; wall-clock retention would erase it.
    replay = as_of is not None or options.get("end") is not None
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES

    def calculate():
        cutoff = as_of if as_of is not None else now()
        reports = {mode: report_for(store, mode=mode, as_of=cutoff, **options) for mode in MODES}
        return reports, "".join(prometheus_metrics(report) for report in reports.values())

    def cutoffs():
        return retention_cutoffs(now(), live_retention_seconds, sandbox_retention_seconds)

    cached = calculate()
    stopped = Event()

    def refresh():
        nonlocal cached
        while not stopped.wait(report_interval_seconds):
            if not replay:
                try:
                    store.prune(cutoffs())
                except Exception:
                    app.logger.exception("Monitoring retention cleanup failed")
            try:
                cached = calculate()
            except Exception:
                app.logger.exception("Monitoring report refresh failed")

    app.extensions["stop_monitoring_worker"] = stopped.set
    Thread(target=refresh, name="monitoring-reports", daemon=True).start()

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
        if not isinstance(payload, dict) or "events" not in payload or payload.keys() - {"events", "labels"}:
            return jsonify(error="expected_1_to_100_events"), 400
        events, labels = payload["events"], payload.get("labels", [])
        if (not isinstance(events, list) or len(events) > 100 or not isinstance(labels, list)
                or len(labels) > MAX_LABEL_EVENTS or not (events or labels)):
            return jsonify(error="invalid_event_batch"), 400
        try:
            # Replay ledgers are never pruned, so a missing prediction there is an error, not expiry.
            result = store.import_requests(events, labels=payload.get("labels"),
                                           expired_before=None if replay else cutoffs())
        except (ValueError, TypeError, KeyError, RecursionError):
            return jsonify(error="invalid_or_conflicting_events"), 400
        if labels and result["labels"]["conflicts"]:
            app.logger.warning("Monitoring label delivery had %d conflicts", result["labels"]["conflicts"])
        return jsonify(result)

    @app.get("/report")
    def report():
        mode = request.args.get("mode", "live")
        if mode not in MODES:
            return jsonify(error="invalid_mode"), 400
        return jsonify(cached[0][mode])

    @app.get("/metrics")
    def metrics():
        return Response(cached[1], content_type="text/plain; version=0.0.4; charset=utf-8")

    return app
