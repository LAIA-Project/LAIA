"""Accept the running, local Compose monitoring stack using actual HTTP traffic.

Run with ``python -m scripts.monitoring.validate_monitoring_stack --timeout 180`` after
starting the documented local Compose profile. Synthetic outcomes exercise the
monitoring plumbing; they never establish real flight-model quality. This
command neither starts/stops services nor sends notifications outside the
verified local Alertmanager receiver.
"""
import argparse
import base64
import csv
from datetime import datetime, timedelta, timezone
import ipaddress
import io
import json
import math
from pathlib import Path
import re
import secrets
import string
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from laia_flights.monitoring.transport import read_secret
from laia_flights.monitoring.identity import extract_flight_identity
from scripts.deployment.smoke_api import CLASSES, SAMPLES


ROOT = Path(__file__).resolve().parents[2]


class ValidationError(RuntimeError):
    """A fixed, non-secret validation diagnostic."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _local_url(value):
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        loopback = hostname is not None and hostname.lower() == "localhost"
        if hostname and not loopback:
            loopback = ipaddress.ip_address(hostname).is_loopback
        if (parsed.scheme not in {"http", "https"} or not loopback
                or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment or any(c.isspace() for c in value)
                or "\\" in value or parsed.port == 0):
            raise ValueError
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError("Only absolute loopback HTTP(S) base URLs are accepted") from None
    return value.rstrip("/")


class Acceptance:
    def __init__(self, args):
        self.args = args
        self.deadline = time.monotonic() + args.timeout
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.runtime = (args.runtime_dir or args.base_dir / "artifacts/monitoring").resolve()
        self.read_token = read_secret(self.runtime / "secrets/read_token")
        self.grafana_password = read_secret(self.runtime / "secrets/grafana_password")
        self.opener = build_opener(NoRedirect())
        self.results = {"schema_version": 1, "synthetic": True,
                        "started_at": self.started_at, "checks": [], "passed": False}
        self.step = "initialization"
        self.compose = ["docker", "compose", "--env-file", str(self.runtime / ".env"),
                        "-f", str(args.base_dir / "deploy/monitoring/compose.yaml"),
                        "-f", str(args.base_dir / "deploy/monitoring/compose.local.yaml")]

    def remaining(self, maximum=5):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ValidationError("Local stack acceptance timed out")
        return min(maximum, remaining)

    def http(self, base, path, *, payload=None, token=None, basic=None, expected=200):
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if basic:
            headers["Authorization"] = "Basic " + base64.b64encode(basic.encode()).decode()
        body = None
        if payload is not None:
            body = json.dumps(payload, allow_nan=False).encode()
            headers["Content-Type"] = "application/json"
        request = Request(base + path, data=body, headers=headers,
                          method="POST" if payload is not None else "GET")
        try:
            with self.opener.open(request, timeout=self.remaining()) as response:
                status, content, response_headers = response.status, response.read(8 * 1024 * 1024), response.headers
        except HTTPError as error:
            status, content, response_headers = error.code, error.read(65536), error.headers
        accepted = expected if isinstance(expected, (tuple, list)) else (expected,)
        if status not in accepted:
            raise ValidationError("An HTTP acceptance check returned an unexpected status")
        try:
            return json.loads(content), response_headers
        except (ValueError, UnicodeError):
            raise ValidationError("An HTTP acceptance check returned invalid JSON") from None

    def compose_exec_raw(self, service, command, *, input_text=None):
        result = subprocess.run([*self.compose, "exec", "-T", service, *command], input=input_text,
                                capture_output=True, text=True, encoding="utf-8",
                                timeout=self.remaining(20), cwd=self.args.base_dir)
        if result.returncode:
            raise ValidationError("A local Compose acceptance operation failed")
        return result.stdout

    def compose_exec(self, service, command, *, input_text=None):
        try:
            return json.loads(self.compose_exec_raw(service, command, input_text=input_text))
        except ValueError:
            raise ValidationError("A local Compose acceptance operation returned invalid JSON") from None

    def checked(self, name, **evidence):
        self.results["checks"].append(dict(name=name, passed=True, **evidence))
        print("PASS " + name, flush=True)

    def wait(self, name, operation, predicate, *, interval=1):
        self.step = name
        last_progress = time.monotonic()
        while True:
            self.remaining()
            value = operation()
            if predicate(value):
                return value
            if time.monotonic() - last_progress >= 15:
                print("WAIT " + name, flush=True)
                last_progress = time.monotonic()
            time.sleep(min(interval, self.remaining()))

    def report(self, mode="live"):
        return self.http(self.args.monitor, f"/report?mode={mode}", token=self.read_token)[0]

    def run(self):
        self.step = "local_alert_receiver_configuration"
        status, _headers = self.http(self.args.alertmanager, "/api/v2/status")
        runtime_config = status.get("config", {}).get("original", "")
        # Alertmanager deliberately replaces webhook URLs with <secret> in its
        # status API. Read only the actual mounted configuration inside that
        # running container; never print or persist its contents. The configured
        # bearer credential is a file reference, not a secret value here.
        mounted_config = self.compose_exec_raw(
            "alertmanager", ["/bin/cat", "/etc/alertmanager/alertmanager.yml"])
        urls = re.findall(r"(?m)^\s*(?:-\s*)?url:\s*['\"]?([^\s'\"]+)", mounted_config)
        integrations = re.findall(r"(?m)^\s*([a-z_]+_configs):", mounted_config)
        runtime_integrations = re.findall(r"(?m)^\s*([a-z_]+_configs):", runtime_config)
        receiver_pattern = r"(?m)^\s*-\s*name:\s*['\"]?([^\s'\"]+)"
        receiver_names = re.findall(receiver_pattern, mounted_config)
        runtime_names = re.findall(receiver_pattern, runtime_config)
        if (urls != ["http://notification-sink:8003/alerts"]
                or integrations != ["webhook_configs"] or runtime_integrations != ["webhook_configs"]
                or receiver_names != ["local-evidence"] or runtime_names != receiver_names):
            raise ValidationError("Alertmanager is not restricted to the documented local receiver")
        self.checked(self.step)

        self.step = "authenticated_report_and_prediction_api"
        initial = self.report()
        self.http(self.args.api, "/health")
        before_predictions = initial["prediction_count"]
        before_client_errors = initial["service"]["client_error_count"]
        before_pending = sum(model["overall"]["pending_count"] for model in initial["models"])
        labels, request_ids = [], []
        arrival_delays = {"on_time": -5, "moderate_delay": 30, "severe_delay": 75}
        # A fresh synthetic subgroup creates a distinct real Alertmanager alert
        # on repeated runs, without resetting its notification repeat interval.
        synthetic_origin = "".join(secrets.choice(string.ascii_uppercase) for _ in range(3))
        second_origin = chr((ord(synthetic_origin[0]) - ord("A") + 1) % 26 + ord("A")) + synthetic_origin[1:]
        for sample in SAMPLES[:2]:
            batch = [dict(sample) for _ in range(60)]
            for index, row in enumerate(batch):
                row["OP_CARRIER_FL_NUM"] = (1000 if sample["OP_UNIQUE_CARRIER"] == "AA" else 2000) + index
                row["ORIGIN"] = synthetic_origin if sample["OP_UNIQUE_CARRIER"] == "AA" else second_origin
            response, headers = self.http(self.args.api, "/classify", payload={"instances": batch, "mode": "live"})
            predictions = response.get("classifications")
            identity = headers.get("X-Request-ID")
            if (not identity or not isinstance(predictions, list) or len(predictions) != len(batch)
                    or any(predicted not in CLASSES for predicted in predictions)):
                raise ValidationError("The monitored API did not retain ordered prediction identity")
            request_ids.append(identity)
            for index, predicted in enumerate(predictions):
                truth = ("severe_delay" if predicted != "severe_delay" else "on_time") if (
                    sample["OP_UNIQUE_CARRIER"] == "AA") else predicted
                flight = extract_flight_identity(batch[index], required=True)
                labels.append({"FlightDate": flight["FL_DATE"],
                               "Reporting_Airline": flight["OP_UNIQUE_CARRIER"],
                               "Flight_Number_Reporting_Airline": flight["OP_CARRIER_FL_NUM"],
                               "Origin": flight["ORIGIN"], "Dest": flight["DEST"],
                               "CRSDepTime": flight["CRS_DEP_TIME"],
                               "ArrDelay": arrival_delays[truth],
                               "Cancelled": 0, "Diverted": 0})
        for _index in range(40):
            self.http(self.args.api, "/classify", payload={"instances": {}, "mode": "live"}, expected=400)
        pending = self.wait("durable_shipping_and_pending_labels", self.report, lambda report: (
            report["prediction_count"] >= before_predictions + 120
            and report["service"]["client_error_count"] >= before_client_errors + 40
            and sum(model["overall"]["pending_count"] for model in report["models"]) >= before_pending + 120))
        self.checked("durable_shipping_and_pending_labels", submitted_predictions=120,
                     submitted_client_errors=40, request_ids=request_ids,
                     synthetic_degraded_origin=synthetic_origin,
                     observed_prediction_count=pending["prediction_count"])

        self.step = "delayed_label_import"
        available = (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat()
        csv_stream = io.StringIO(newline="")
        writer = csv.DictWriter(csv_stream, fieldnames=list(labels[0]))
        writer.writeheader()
        writer.writerows(labels)
        save_csv = ("import json,sys; from pathlib import Path; "
                    "Path('/tmp/flight-label-validation.csv').write_text(sys.stdin.read(),encoding='utf-8'); "
                    "print(json.dumps({'saved':True}))")
        self.compose_exec("monitoring", ["python", "-c", save_csv], input_text=csv_stream.getvalue())
        outcome = self.compose_exec("monitoring", ["python", "-m", "scripts.monitoring.monitoring", "labels",
                                    "--db", "/state/events.sqlite3", "--input", "/tmp/flight-label-validation.csv",
                                    "--match-flight", "--available-at", available])
        if outcome != {"matched_flights": 120, "unmatched_flights": 0, "matched_predictions": 120,
                       "inserted": 120, "duplicates": 0, "ineligible_rows": 0}:
            raise ValidationError("Flight-identity import did not match all new synthetic labels")
        retry = self.compose_exec("monitoring", ["python", "-m", "scripts.monitoring.monitoring", "labels",
                                  "--db", "/state/events.sqlite3", "--input", "/tmp/flight-label-validation.csv",
                                  "--match-flight", "--available-at", available])
        if retry != {"matched_flights": 120, "unmatched_flights": 0, "matched_predictions": 120,
                     "inserted": 0, "duplicates": 120, "ineligible_rows": 0}:
            raise ValidationError("Repeated flight-label import must be idempotent")
        self.checked("flight_identity_csv_matching_without_prediction_ids", **outcome)
        evaluated = self.wait("airline_performance_alert", self.report, lambda report: (
            any(alert["scope"] == "airline" and alert["group"] == "AA"
                and alert["kind"] in {"low_macro_f1", "low_severe_recall", "performance_drop"}
                for alert in report["alerts"])
            and sum(model["overall"]["n"] for model in report["models"]) >=
            sum(model["overall"]["n"] for model in pending["models"]) + 120))
        self.checked("delayed_labels_and_airline_performance_alert", imported_labels=120,
                     model_versions=sorted({model["model_version"] for model in evaluated["models"]}),
                     active_alert_kinds=sorted({alert["kind"] for alert in evaluated["alerts"]}))

        self.step = "sandbox_leaderboard_labels"
        before_sandbox = sum(model["overall"]["n"] for model in self.report("sandbox")["models"])
        correlation = {"mode": "sandbox", "request_id": secrets.token_hex(16)}
        prediction, _headers = self.http(self.args.api, "/classify", payload={**correlation, "instances": SAMPLES})
        truth = prediction["classifications"]
        callback, _headers = self.http(self.args.api, "/labels", payload={
            **correlation, "labels": truth, "outcomes": [{"ARR_DELAY": arrival_delays[label]} for label in truth]})
        if callback.get("inserted") != len(SAMPLES):
            raise ValidationError("The API did not accept all sandbox labels")
        self.wait(self.step, lambda: self.report("sandbox"), lambda report: (
            sum(model["overall"]["n"] for model in report["models"]) >= before_sandbox + len(SAMPLES)))
        self.checked(self.step, forwarded_labels=len(SAMPLES))

        targets = self.wait("prometheus_scrape_targets", lambda: self.http(
            self.args.prometheus, "/api/v1/targets")[0], lambda data: (
                data.get("status") == "success" and data["data"]["activeTargets"]
                and all(target.get("health") == "up" for target in data["data"]["activeTargets"])
                and {"monitoring", "flight-producer", "blackbox", "blackbox-exporter"} <= {
                    target.get("labels", {}).get("job") for target in data["data"]["activeTargets"]}))
        self.checked("prometheus_scrape_targets", active_count=len(targets["data"]["activeTargets"]))
        self.step = "prometheus_rules_and_availability_probes"
        rules, _headers = self.http(self.args.prometheus, "/api/v1/rules")
        groups = rules.get("data", {}).get("groups", [])
        all_rules = [rule for group in groups for rule in group.get("rules", [])]
        if (rules.get("status") != "success" or not all_rules
                or any(rule.get("health") != "ok" for rule in all_rules)
                or "LAIAMonitorReportAlert" not in {rule.get("name") for rule in all_rules}):
            raise ValidationError("Prometheus monitoring rules are absent or unhealthy")
        probes = self.wait("availability_probe_results", lambda: self.http(
            self.args.prometheus, "/api/v1/query?" + urlencode({"query": "probe_success"}))[0],
            lambda data: data.get("status") == "success" and len(data["data"]["result"]) >= 2
            and all(float(row["value"][1]) == 1 for row in data["data"]["result"]))
        self.checked("prometheus_rules_and_availability_probes", rule_count=len(all_rules),
                     successful_probes=len(probes["data"]["result"]))

        self.step = "grafana_health_and_provisioned_dashboard"
        health, _headers = self.http(self.args.grafana, "/api/health")
        if health.get("database") != "ok":
            raise ValidationError("Grafana database is not ready")
        dashboard = self.wait(self.step, lambda: self.http(
            self.args.grafana, "/api/dashboards/uid/laia-flight-monitoring",
            basic="monitor:" + self.grafana_password, expected=(200, 404))[0], lambda data: (
                data.get("dashboard", {}).get("uid") == "laia-flight-monitoring"
                and len(data["dashboard"].get("panels", [])) >= 17))
        self.checked(self.step, dashboard_uid=dashboard["dashboard"]["uid"],
                     panel_count=len(dashboard["dashboard"]["panels"]))

        notification_query = (
            "import json,sys; from pathlib import Path; from datetime import datetime; "
            "cutoff=datetime.fromisoformat(json.load(sys.stdin)['since']); "
            "p=Path('/state/notifications.jsonl'); "
            "events=[json.loads(line) for line in p.read_text().splitlines() if line.strip()] if p.exists() else []; "
            "alerts=[{'alertname':a.get('labels',{}).get('alertname'),'kind':a.get('labels',{}).get('kind'),"
            "'scope':a.get('labels',{}).get('scope'),'group':a.get('labels',{}).get('group'),"
            "'status':a.get('status')} "
            "for e in events if datetime.fromisoformat(e['received_at'])>=cutoff for a in e['alerts']]; "
            "print(json.dumps(alerts))")
        notifications = self.wait("actual_alertmanager_notification_delivery", lambda: self.compose_exec(
            "notification-sink", ["python", "-c", notification_query],
            input_text=json.dumps({"since": self.started_at})), lambda alerts: any(
                alert.get("alertname") == "LAIAMonitorReportAlert" and alert.get("status") == "firing"
                and alert.get("kind") in {"low_macro_f1", "low_severe_recall"}
                and alert.get("scope") == "origin" and alert.get("group") == synthetic_origin
                for alert in alerts), interval=3)
        self.checked("actual_alertmanager_notification_delivery", firing_alert_names=sorted({
            alert["alertname"] for alert in notifications if alert["status"] == "firing"}))
        self.results["passed"] = True
        return self.results


def _write_result(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, default=ROOT)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=180)
    for name, port in (("api", 8000), ("monitor", 8002), ("prometheus", 9090),
                       ("grafana", 3000), ("alertmanager", 9093)):
        parser.add_argument("--" + name, type=_local_url, default=f"http://127.0.0.1:{port}")
    args = parser.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a finite positive number")
    args.base_dir = args.base_dir.resolve()
    destination = args.output or (args.runtime_dir or args.base_dir / "artifacts/monitoring") / "stack-validation.json"
    acceptance = None
    try:
        acceptance = Acceptance(args)
        result = acceptance.run()
    except Exception as error:
        result = acceptance.results if acceptance else {
            "schema_version": 1, "synthetic": True, "checks": [], "passed": False}
        step = acceptance.step if acceptance else "initialization"
        result["checks"].append({"name": step, "passed": False, "error_type": type(error).__name__})
        if isinstance(error, ValidationError):
            # ValidationError messages are fixed diagnostics, never HTTP bodies,
            # credentials, URLs or arbitrary subprocess output.
            result["checks"][-1]["reason"] = str(error)
        print("FAIL " + step + " (" + type(error).__name__ + ")", flush=True)
        if isinstance(error, ValidationError):
            print(str(error), flush=True)
    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    _write_result(destination, result)
    print("Local stack acceptance " + ("passed" if result["passed"] else "failed"), flush=True)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
