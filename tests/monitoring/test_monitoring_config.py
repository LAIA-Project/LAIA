"""Offline deployment-contract checks; no daemon, real secrets or network needed."""
import inspect
import json
from pathlib import Path
import re

import pytest
import yaml

from laia_flights.monitoring.report import build_report


ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "deploy" / "monitoring"


def load_yaml(relative):
    return yaml.safe_load((CONFIG / relative).read_text(encoding="utf-8"))


def test_all_configuration_files_parse_and_discovery_targets_are_valid():
    for path in CONFIG.rglob("*.yml"):
        assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict)
    for path in CONFIG.rglob("*.yaml"):
        assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict)
    for path in (CONFIG / "targets").glob("*.json"):
        groups = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(groups, list)
        for group in groups:
            assert isinstance(group["targets"], list) and group["targets"]
            assert all(isinstance(target, str) and target for target in group["targets"])


@pytest.mark.parametrize("filename", ["compose.yaml", "compose.local.yaml", "compose.shipper.yaml", "compose.node.yaml", "compose.producer-node.yaml"])
def test_containers_drop_privilege_and_do_not_publish_public_ports_by_default(filename):
    for name, service in load_yaml(filename)["services"].items():
        # Overrides may add only configuration mounts to an existing service.
        if "image" not in service:
            continue
        assert service["user"].split(":")[0] not in {"0", "root"}, name
        assert service["read_only"] is True, name
        assert "ALL" in service["cap_drop"], name
        assert "no-new-privileges:true" in service["security_opt"], name
        assert not service.get("privileged", False), name
        assert service.get("network_mode") != "host", name
        assert service["cpus"] > 0 and service["mem_limit"], name
        assert not any("docker.sock" in mount for mount in service.get("volumes", [])), name
        for binding in service.get("ports", []):
            assert binding.startswith("127.0.0.1:") or ":-127.0.0.1}" in binding, binding


def test_no_service_uses_floating_latest_images_or_embedded_credentials():
    for filename in ("compose.yaml", "compose.local.yaml", "compose.shipper.yaml", "compose.node.yaml", "compose.producer-node.yaml"):
        for service in load_yaml(filename)["services"].values():
            image = service.get("image", "")
            assert not image.endswith(":latest")
            env = service.get("environment", {})
            for key in env:
                if "PASSWORD" in key or "TOKEN" in key:
                    assert key.endswith("__FILE")
    receivers = load_yaml("alertmanager/alertmanager.yml")["receivers"]
    assert len(receivers) == 1
    webhook = receivers[0]["webhook_configs"][0]
    assert webhook["url"] == "http://notification-sink:8003/alerts"
    assert webhook["send_resolved"] is True
    assert webhook["http_config"]["authorization"]["credentials_file"] == "/run/secrets/read_token"


def test_grafana_health_probe_uses_the_verified_binary_path_in_the_pinned_image():
    grafana = load_yaml("compose.yaml")["services"]["grafana"]
    # Verified by command -v inside grafana/grafana:12.2.0. /bin/wget is absent.
    assert grafana["image"] == "grafana/grafana:12.2.0"
    assert grafana["healthcheck"]["test"][:2] == ["CMD", "/usr/bin/wget"]


@pytest.mark.parametrize("filename", ["compose.yaml", "compose.local.yaml", "compose.shipper.yaml", "compose.node.yaml", "compose.producer-node.yaml"])
def test_every_container_has_bounded_rotating_runtime_logs(filename):
    for name, service in load_yaml(filename)["services"].items():
        if "image" not in service:
            continue
        assert service["logging"] == {
            "driver": "json-file", "options": {"max-size": "10m", "max-file": "3"}}, name


def test_one_service_builds_each_shared_image_tag():
    filename = "compose.yaml"
    builders = {}
    for name, service in load_yaml(filename)["services"].items():
        if "build" in service:
            image = service["image"]
            assert image not in builders, f"{name} and {builders.get(image)} both build {image}"
            builders[image] = name
    assert builders["laia-monitoring:local"] in {"monitoring", "spool-init"}


@pytest.mark.parametrize("filename", ["compose.yaml", "compose.shipper.yaml"])
def test_compose_dependency_graph_has_no_cycles(filename):
    services = load_yaml(filename)["services"]
    visited, active = set(), set()

    def visit(name):
        assert name not in active, f"Cyclic dependency involving {name}"
        if name in visited:
            return
        assert name in services
        active.add(name)
        for dependency in services[name].get("depends_on", {}):
            visit(dependency)
        active.remove(name)
        visited.add(name)

    for name in services:
        visit(name)


def test_authenticated_scrapes_and_default_probes_do_not_require_a_phantom_producer():
    jobs = {job["job_name"]: job for job in load_yaml("prometheus/prometheus.yml")["scrape_configs"]}
    for name in ("monitoring", "flight-producer"):
        assert jobs[name]["authorization"] == {
            "type": "Bearer", "credentials_file": "/run/secrets/read_token"}
    assert json.loads((CONFIG / "targets/producers.json").read_text()) == []
    assert json.loads((CONFIG / "targets/nodes.json").read_text()) == []
    probes = json.loads((CONFIG / "targets/probes.json").read_text())
    assert probes[0]["targets"] == ["http://monitoring:8002/healthz"]
    # Both the scrape and the HTTP probe are activated by the local override.
    mounts = load_yaml("compose.local.yaml")["services"]["prometheus"]["volumes"]
    assert any("local-producers.json:/etc/prometheus/targets/producers.json:ro" in item for item in mounts)
    assert any("local-probes.json:/etc/prometheus/targets/probes.json:ro" in item for item in mounts)


def test_dashboard_preserves_windowed_gauges_and_missing_data():
    dashboard = json.loads((CONFIG / "grafana/dashboards/flight-monitoring.json").read_text(encoding="utf-8"))
    # Section rows group the panels; a collapsed row carries its panels inside it.
    rows = [panel for panel in dashboard["panels"] if panel["type"] == "row"]
    panels = [panel for panel in dashboard["panels"] if panel["type"] != "row"]
    panels += [child for row in rows for child in row.get("panels", [])]
    assert len(rows) >= 6 and dashboard["panels"][0]["type"] == "row"
    assert all(panel.get("description") for panel in panels)
    expressions = [target["expr"] for panel in panels for target in panel["targets"]]
    assert all("rate(laia_monitor_" not in expr for expr in expressions)
    assert all("or vector(0)" not in expr and "or on() vector(0)" not in expr for expr in expressions)
    assert any("laia_monitor_pending_events" in expr for expr in expressions)
    assert any("laia_monitor_macro_f1" in expr for expr in expressions)
    assert any("laia_monitor_severe_recall" in expr for expr in expressions)
    assert any("laia_monitor_label_coverage" in expr for expr in expressions)
    assert any('laia_monitor_fallback_ratio{mode="$mode",' in expr for expr in expressions)
    for source in ("predicted", "actual"):
        assert any("laia_monitor_class_share" in expr and f'source="{source}"' in expr for expr in expressions)
    # The per-date table merges queries into one row per date, so every query must keep the same labels.
    table = next(panel for panel in panels if panel["title"] == "Performance by flight date")
    assert all(target["format"] == "table" and target["instant"] for target in table["targets"])
    assert all("laia_monitor_flight_date_" in target["expr"] for target in table["targets"])
    assert all("without (class, source)" in target["expr"]
               for target in table["targets"] if "class_share" in target["expr"])
    # Scraped series also carry instance and job; only the date may remain as a label column.
    hidden = next(step for step in table["transformations"] if step["id"] == "organize")["options"]["excludeByName"]
    assert {"instance", "job", "mode", "model_version", "config_sha256", "Time"} <= {k for k, v in hidden.items() if v}
    # Inserting a section must not leave panels on top of each other.
    boxes = [panel["gridPos"] for panel in dashboard["panels"]]
    assert not any(a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and
                   a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]
                   for i, a in enumerate(boxes) for b in boxes[i + 1:])
    assert len({panel["id"] for panel in panels + rows}) == len(panels + rows)
    # A high fallback ratio means most rows bypassed the model, so colours must worsen upwards.
    fallback = next(panel for panel in panels if "laia_monitor_fallback_ratio" in panel["targets"][0]["expr"])
    steps = fallback["fieldConfig"]["defaults"]["thresholds"]["steps"]
    assert [step["color"] for step in steps] == ["green", "orange", "red"]
    mode = dashboard["templating"]["list"][0]
    assert mode["name"] == "mode" and mode["current"]["value"] == "live"
    assert all(panel["datasource"]["uid"] == "laia-prometheus" for panel in panels)
    assert all(panel["fieldConfig"]["defaults"]["custom"]["spanNulls"] is False
               for panel in panels if panel["type"] == "timeseries")
    # Missing data is labelled instead of being drawn as a misleading zero.
    assert all(panel["fieldConfig"]["defaults"].get("noValue")
               for panel in panels if panel["type"] in {"stat", "bargauge", "table"})


def test_threshold_file_is_accepted_by_the_actual_report_calculator():
    thresholds = json.loads((CONFIG / "thresholds.json").read_text())
    assert set(thresholds) <= set(inspect.signature(build_report).parameters)
    report = build_report({"requests": [], "predictions": []}, **thresholds)
    assert report["alerts"] == []
    assert report["service"]["p95_latency_ms"] is None


def test_compose_monitoring_commands_follow_the_actual_cli_contract():
    from scripts.monitoring.monitoring import _parser
    parser = _parser()
    for filename in ("compose.yaml", "compose.local.yaml", "compose.shipper.yaml"):
        for service in load_yaml(filename)["services"].values():
            command = service.get("command", [])
            if command[:3] == ["python", "-m", "scripts.monitoring.monitoring"]:
                parser.parse_args([re.sub(r"\$\{\w+:-(.+)\}", r"\1", arg) for arg in command[3:]])
    local = load_yaml("compose.local.yaml")["services"]["shipper"]
    remote = load_yaml("compose.shipper.yaml")["services"]["shipper"]
    assert "--allow-http" in local["command"]
    assert "--allow-http" not in remote["command"]


def test_model_alert_rules_keep_report_identity_and_have_resolution_tests():
    rules = [rule for group in load_yaml("prometheus/alerts.yml")["groups"] for rule in group["rules"]]
    names = {rule["alert"] for rule in rules}
    assert len(names) == len(rules)
    report_rule = next(rule for rule in rules if rule["alert"] == "LAIAMonitorReportAlert")
    assert report_rule["expr"] == 'laia_monitor_alert_active{mode="live"} > 0'
    assert report_rule["for"] == "1m"
    # Aggregating away identity here would merge models and hide subgroup alerts.
    assert "sum" not in report_rule["expr"]
    cases = load_yaml("prometheus/rules.test.yml")["tests"]
    assert any(case["name"].endswith("resolve when omitted") for case in cases)
    assert {"LAIAEndpointUnavailable", "LAIAMonitorExporterDown", "LAIAProducerShippingDelayed"} <= names


def test_monitoring_image_has_a_dedicated_runtime_only_context_policy():
    dockerfile = (CONFIG / "Dockerfile.monitoring").read_text()
    assert not re.search(r"^COPY\s+\.\s", dockerfile, re.MULTILINE)
    assert "USER 10001:10001" in dockerfile
    assert "requirements-monitoring.txt" in dockerfile
    policy = (CONFIG / "Dockerfile.monitoring.dockerignore").read_text().splitlines()
    rules = [line for line in policy if line and not line.startswith("#")]
    assert rules[0] == "**"
    assert "!scripts/monitoring/monitoring.py" in rules
    assert not any(line.startswith(("!docs/", "!artifacts/", "!data/", "!model_data/")) for line in rules)


def _ci_workflow():
    # BaseLoader preserves the YAML `on` key rather than treating it as a boolean.
    return yaml.load((ROOT / ".github/workflows/1_ci.yml").read_text(), Loader=yaml.BaseLoader)


def test_monitoring_ci_runs_on_the_ci_runner_read_only_with_a_unique_compose_project():
    workflow = _ci_workflow()
    assert workflow["name"] == "CI"
    assert workflow["on"] == {
        "pull_request_target": {"branches": ["develop"]},
        "push": {"branches": ["develop"]}, "workflow_dispatch": ""}
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["test"]
    assert job["runs-on"] == ["self-hosted", "flight-training"]
    assert job["env"]["COMPOSE_PROJECT_NAME"] == "monitoring-ci-${{ github.run_id }}-${{ github.run_attempt }}"
    text = (ROOT / ".github/workflows/1_ci.yml").read_text()
    assert all(forbidden not in text for forbidden in (
        "docker push", "docker/login-action", "packages: write", "docker system prune"))


def test_monitoring_ci_uses_the_fresh_fixture_and_validates_the_actual_stack():
    steps = {step["name"]: step for step in _ci_workflow()["jobs"]["test"]["steps"]}
    initialize = steps["Initialize isolated monitoring CI runtime"]["run"]
    assert 'scripts.monitoring.monitoring init --output "$RUNNER_TEMP/monitoring-runtime" --with-fixture' in initialize
    assert "--entrypoint /bin/chgrp" in initialize and "10001 ingest_token read_token grafana_password" in initialize
    assert "chmod 0640" in initialize
    start = steps["Build and start isolated monitoring stack"]["run"]
    assert start.count('--env-file "$RUNNER_TEMP/monitoring-runtime/.env"') == 2
    assert start.count("-f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.local.yaml") == 2
    assert "up -d --wait --wait-timeout 120" in start
    validate = steps["Validate complete monitoring loop"]["run"]
    assert "python -m scripts.monitoring.validate_monitoring_stack" in validate
    assert '--runtime-dir "$RUNNER_TEMP/monitoring-runtime"' in validate
    assert '--output "$RUNNER_TEMP/monitoring-runtime/stack-validation.json" --timeout 180' in validate


def test_monitoring_ci_cleanup_is_unconditional_project_scoped_and_report_only():
    steps = _ci_workflow()["jobs"]["test"]["steps"]
    cleanup = next(step for step in steps if step.get("id") == "monitoring_cleanup")
    assert cleanup["if"] == "always()"
    assert 'if [ -f "$RUNNER_TEMP/monitoring-runtime/.env" ]' in cleanup["run"]
    assert '--env-file "$RUNNER_TEMP/monitoring-runtime/.env"' in cleanup["run"]
    assert "-f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.local.yaml" in cleanup["run"]
    assert "down --volumes --timeout 10" in cleanup["run"]
    upload = next(step for step in steps if step.get("uses") == "actions/upload-artifact@v4")
    assert upload["if"] == "always() && steps.monitoring_cleanup.outputs.report_exists == 'true'"
    assert upload["with"]["path"] == "${{ runner.temp }}/monitoring-runtime/stack-validation.json"
    assert upload["with"]["retention-days"] == "7"
    assert upload["with"]["if-no-files-found"] == "ignore"


def test_monitoring_ci_rule_tests_are_isolated_and_read_only():
    step = next(step for step in _ci_workflow()["jobs"]["test"]["steps"]
                if step["name"] == "Validate monitoring alert rules")
    command = step["run"]
    for required in ("--read-only", "--network none", "--tmpfs /tmp:",
                     "prometheus:/etc/prometheus:ro", "prom/prometheus:v3.5.0",
                     "promtool check rules alerts.yml", "promtool test rules rules.test.yml"):
        assert required in command
