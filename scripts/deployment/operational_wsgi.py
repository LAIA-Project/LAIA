"""Gunicorn application factory for the verified operational candidate."""
from collections import Counter
import hmac
import os
from pathlib import Path
import sqlite3
from threading import Lock
from time import perf_counter
from uuid import uuid4

from flask import Response, g, jsonify, request
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.monitoring.service import producer_metrics
from laia_flights.monitoring.store import MonitoringStore
from laia_flights.monitoring.transport import read_secret, validate_token
from laia_operational.api import create_app
from laia_operational.candidate import load_candidate
from laia_operational.monitoring import OperationalMonitoringStore
from scripts.deployment.operational_seed import SeededOperationalStore, install_seed_cutoff_guard, require_unseeded_store


def install_metrics(app, monitor, read_token):
    """Expose bounded process-local HTTP counters and the durable shipping queue."""
    read_token = validate_token(read_token)
    counters, durations, totals = Counter(), Counter(), Counter()
    lock = Lock()
    buckets = (0.25, 1, 5, 10, 20, 30, 60, 120)

    @app.before_request
    def start_metrics():
        if request.method == "POST" and request.path in ("/classify", "/labels"):
            g.operational_metrics_started = perf_counter()

    @app.after_request
    def finish_metrics(response):
        started = getattr(g, "operational_metrics_started", None)
        if started is not None:
            endpoint = request.path[1:]
            elapsed = perf_counter() - started
            with lock:
                counters[endpoint, response.status_code] += 1
                totals[endpoint] += elapsed
                for boundary in buckets:
                    if elapsed <= boundary:
                        durations[endpoint, boundary] += 1
        return response

    @app.get("/metrics")
    def metrics():
        supplied = request.headers.get("Authorization", "")
        if not hmac.compare_digest(supplied.encode(), ("Bearer " + read_token).encode()):
            return jsonify(error="unauthorized"), 401
        with lock:
            current, times, sums = dict(counters), dict(durations), dict(totals)
        lines = [
            "# HELP laia_operational_http_requests_total Operational HTTP responses by endpoint and status.",
            "# TYPE laia_operational_http_requests_total counter",
        ]
        for (endpoint, status), count in sorted(current.items()):
            lines.append(f'laia_operational_http_requests_total{{endpoint="{endpoint}",status="{status}"}} {count}')
        lines.extend((
            "# HELP laia_operational_http_server_errors_total Operational HTTP server errors.",
            "# TYPE laia_operational_http_server_errors_total counter",
        ))
        for endpoint in ("classify", "labels"):
            errors = sum(value for (name, status), value in current.items()
                         if name == endpoint and status >= 500)
            lines.append(f'laia_operational_http_server_errors_total{{endpoint="{endpoint}"}} {errors}')
        lines.extend((
            "# HELP laia_operational_http_request_duration_seconds Operational HTTP response duration.",
            "# TYPE laia_operational_http_request_duration_seconds histogram",
        ))
        for endpoint in ("classify", "labels"):
            count = sum(value for (name, _), value in current.items() if name == endpoint)
            for boundary in buckets:
                lines.append(
                    f'laia_operational_http_request_duration_seconds_bucket{{endpoint="{endpoint}",'
                    f'le="{boundary}"}} {times.get((endpoint, boundary), 0)}'
                )
            lines.append(f'laia_operational_http_request_duration_seconds_bucket{{endpoint="{endpoint}",'
                         f'le="+Inf"}} {count}')
            lines.append(f'laia_operational_http_request_duration_seconds_count{{endpoint="{endpoint}"}} {count}')
            lines.append(
                f'laia_operational_http_request_duration_seconds_sum{{endpoint="{endpoint}"}} {sums.get(endpoint, 0)}'
            )
        lines.extend((
            "# HELP laia_monitor_pending_events Unacknowledged producer events.",
            "# TYPE laia_monitor_pending_events gauge",
            "# HELP laia_monitor_spool_last_sequence Latest durable producer request sequence.",
            "# TYPE laia_monitor_spool_last_sequence gauge",
            "# HELP laia_monitor_oldest_pending_timestamp_seconds Oldest unacknowledged event timestamp.",
            "# TYPE laia_monitor_oldest_pending_timestamp_seconds gauge",
            "# HELP laia_operational_queue_available Whether producer queue metrics are available.",
            "# TYPE laia_operational_queue_available gauge",
        ))
        try:
            queue = producer_metrics(monitor)
        except (OSError, sqlite3.Error, ValueError):
            app.logger.exception("Operational monitoring queue metrics are unavailable")
            queue = "laia_operational_queue_available 0\n"
        else:
            queue += "laia_operational_queue_available 1\n"
        return Response("\n".join(lines) + "\n" + queue,
                        content_type="text/plain; version=0.0.4; charset=utf-8",
                        headers={"Cache-Control": "no-store"})


def install_request_defaults(app):
    """Accept assignment batches without changing the frozen operational API."""
    @app.before_request
    def default_classification_metadata():
        if request.method != "POST" or request.path != "/classify":
            return
        payload = request.get_json(silent=True)
        if isinstance(payload, dict):
            payload.setdefault("mode", "live")
            if "request_id" not in payload:
                payload["request_id"] = uuid4().hex


def create_application():
    candidate = Path(os.environ["LAIA_CANDIDATE_DIR"])
    report_sha = os.environ["LAIA_TRUSTED_REPORT_SHA256"]
    timezone_path = Path(os.environ["LAIA_AIRPORT_TIMEZONES"])
    database = Path(os.environ["LAIA_MONITOR_DB"])
    max_history_rows = int(os.environ["LAIA_MAX_HISTORY_ROWS"])
    predictor, config, report = load_candidate(candidate, trusted_report_sha256=report_sha)
    zones = load_airport_timezones(timezone_path, expected_sha256=report["airport_timezone_sha256"])
    seed_path = os.environ.get("LAIA_HISTORY_SEED")
    seed_sha = os.environ.get("LAIA_HISTORY_SEED_SHA256")
    if (seed_path is None) != (seed_sha is None):
        raise ValueError("Both history seed path and checksum are required")
    monitor = MonitoringStore(database)
    if seed_path is None:
        require_unseeded_store(monitor)
        store = OperationalMonitoringStore(monitor, config=config, timezones=zones)
    else:
        store = SeededOperationalStore(
            monitor, config=config, timezones=zones, seed=seed_path,
            expected_sha256=seed_sha, trusted_report_sha256=report_sha,
        )
    app = create_app(predictor, config, zones, store, model_version=report["model_sha256"],
                     expected_features=report["logical_features"], max_history_rows=max_history_rows)
    install_request_defaults(app)
    if isinstance(store, SeededOperationalStore):
        install_seed_cutoff_guard(app, store.seed_cutoff, config)
    token_file = os.environ.get("LAIA_MONITOR_READ_TOKEN_FILE")
    if token_file is not None:
        install_metrics(app, store.monitor, read_secret(token_file))
    return app
