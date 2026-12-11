"""Production forwarding is admitted before rollout and never owns its API/spool."""
import copy
import json
from pathlib import Path
import sqlite3
import subprocess

import pytest
import yaml

from laia_flights.monitoring.store import MonitoringStore
from scripts.deployment import producer_runtime


ROOT = Path(__file__).resolve().parents[2]
IMAGE = "sha256:" + "a" * 64


def configuration():
    mounts = [{"type": "volume", "source": "producer-spool", "target": "/spool"},
              {"type": "bind", "source": producer_runtime.CA_FILE,
               "target": "/run/certs/monitor-ca.crt", "read_only": True}]
    return {"services": {
        "spool-init": {"image": IMAGE, "volumes": copy.deepcopy(mounts)},
        "shipper": {"image": IMAGE, "volumes": mounts,
                    "command": ["python", "-m", "scripts.monitoring.monitoring", "ship", "--target",
                                "https://10.17.0.166", "--ca-file", "/run/certs/monitor-ca.crt"]}},
        "volumes": {"producer-spool": {"name": producer_runtime.VOLUME, "external": True}},
        "secrets": {"read_token": {"file": producer_runtime.READ_TOKEN},
                    "ingest_token": {"file": producer_runtime.INGEST_TOKEN}}}


def runtime_files(tmp_path):
    environment = tmp_path / "producer.env"
    environment.write_text("MONITOR_URL=https://10.17.0.166\n")
    environment.chmod(0o600)
    compose = tmp_path / "compose.yaml"
    compose.write_text("name: laia-producer\n")
    return environment, compose


@pytest.mark.parametrize("mutation", [
    lambda value: value["services"].update({"flight-api": {}}),
    lambda value: value["volumes"]["producer-spool"].update(external=False),
    lambda value: value["volumes"]["producer-spool"].update(name="other-spool"),
    lambda value: value["services"]["shipper"].update(image="laia-monitoring:latest"),
    lambda value: value["services"]["spool-init"].update(image="sha256:" + "b" * 64),
    lambda value: value["secrets"]["read_token"].update(file="/tmp/unreviewed-token"),
    lambda value: value["services"]["shipper"]["volumes"][0].update(read_only=True),
    lambda value: value["services"]["shipper"]["volumes"][1].update(read_only=False),
    lambda value: value["services"]["shipper"]["volumes"][1].update(source="/tmp/unreviewed-ca"),
    lambda value: value["services"]["shipper"]["command"].extend(["--allow-http"]),
    lambda value: value["services"]["shipper"].update(command=None),
    lambda value: value["services"]["shipper"]["command"].pop(),
])
def test_unreviewed_runtime_changes_are_rejected_before_any_container_mutation(tmp_path, monkeypatch, mutation):
    value = configuration()
    mutation(value)
    calls = []

    def call(self, *arguments, **_kwargs):
        calls.append(arguments)
        return json.dumps(value)

    monkeypatch.setattr(producer_runtime.ProducerRuntime, "call", call)
    runtime = producer_runtime.ProducerRuntime(*runtime_files(tmp_path))
    with pytest.raises(ValueError):
        runtime.prepare()
    assert calls == [("config", "--format", "json")]


@pytest.mark.parametrize("target", ["http://10.17.0.166", "https://user:do-not-print@example.com",
                                   "https://example.com?token=do-not-print", "https://example.com/#token",
                                   "https://example.com/\n", "https://example.com:99999", ""])
def test_https_route_rejections_do_not_include_supplied_credentials(target):
    value = configuration()
    value["services"]["shipper"]["command"][5] = target
    with pytest.raises(ValueError) as error:
        producer_runtime.validate_configuration(value)
    assert "do-not-print" not in str(error.value)


def test_prepare_reuses_an_existing_spool_and_runs_only_its_own_shipper(tmp_path, monkeypatch):
    calls = []

    def call(self, *arguments, **_kwargs):
        calls.append(arguments)
        if arguments[0] == "config":
            return json.dumps(configuration())
        if arguments[0] == "exec":
            return json.dumps({"checkpoint": 1, "last_sequence": 4, "pending_count": 3})
        return ""

    monkeypatch.setattr(producer_runtime.ProducerRuntime, "call", call)
    admitted, status = producer_runtime.ProducerRuntime(*runtime_files(tmp_path)).prepare()
    assert admitted == {"image": IMAGE, "volume": producer_runtime.VOLUME,
                        "read_token_file": producer_runtime.READ_TOKEN,
                        "target": "https://10.17.0.166"}
    # An offline central receiver may leave a backlog without blocking local inference.
    assert status == {"checkpoint": 1, "last_sequence": 4, "pending_count": 3}
    assert calls[1] == ("run", "--rm", "--no-deps", "-T", "spool-init")
    assert calls[2] == ("up", "-d", "--no-deps", "--no-build", "--wait", "--wait-timeout", "45", "shipper")
    assert all("down" not in args and "flight-api" not in args and "volume" not in args for args in calls)


def test_docker_errors_cannot_leak_resolved_configuration_or_credentials(tmp_path, monkeypatch, capsys):
    environment, compose = runtime_files(tmp_path)

    def failure(args, **kwargs):
        assert kwargs["capture_output"] is True
        return subprocess.CompletedProcess(args, 1, "sensitive-demo-value", "sensitive-demo-value")

    monkeypatch.setattr(producer_runtime.subprocess, "run", failure)
    assert producer_runtime.main(["prepare", "--env-file", str(environment),
                                  "--compose-file", str(compose)]) == 1
    assert "sensitive-demo-value" not in capsys.readouterr().out


def initializer_for(path):
    config = yaml.safe_load((ROOT / "deploy/monitoring/compose.shipper.yaml").read_text())
    script = config["services"]["spool-init"]["command"][2]
    return script.replace("'/spool/events.sqlite3'", repr(str(path)))


def test_initializer_rejects_old_schema_without_modifying_its_evidence(tmp_path):
    path = tmp_path / "old.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE evidence (value TEXT)")
        connection.execute("INSERT INTO evidence VALUES ('retain me')")
        connection.execute("PRAGMA user_version=3")
    before = path.read_bytes()
    with pytest.raises(ValueError, match="requires reinitialization"):
        exec(initializer_for(path), {})
    assert path.read_bytes() == before


def test_initializer_rejects_an_orphan_checkpoint_without_silently_rewinding_it(tmp_path):
    path = tmp_path / "events.sqlite3"
    MonitoringStore(path)
    with sqlite3.connect(path) as connection:
        connection.execute("INSERT INTO checkpoints VALUES ('central', 12)")
    with pytest.raises(SystemExit, match="operator reconciliation"):
        exec(initializer_for(path), {})
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT sequence FROM checkpoints").fetchone()[0] == 12


def test_production_workflow_keeps_release_admission_before_monitoring_and_rollout():
    workflow = yaml.load((ROOT / ".github/workflows/4_deployment.yml").read_text(), Loader=yaml.BaseLoader)
    steps = workflow["jobs"]["deploy"]["steps"]
    names = [step["name"] for step in steps]
    assert names.index("Verify release chain") < names.index("Prepare persistent production monitoring")
    assert names.index("Prepare persistent production monitoring") < names.index("Roll out exact image digest")
    rollout = next(step for step in steps if step.get("id") == "rollout")
    assert '--monitor-volume "$PRODUCER_MONITOR_VOLUME"' in rollout["run"]
    assert '--monitor-read-token-file "$PRODUCER_MONITOR_READ_TOKEN_FILE"' in rollout["run"]
    verify = next(step for step in steps if step.get("id") == "monitoring_verify")
    assert verify["if"] == "steps.rollout.outcome == 'success'"
    failure = next(step for step in steps if step["name"] == "Fail if deployment or monitoring failed")
    assert "steps.monitoring_prepare.outcome != 'success'" in failure["if"]
    assert "steps.monitoring_verify.outcome != 'success'" in failure["if"]


def test_external_spool_is_not_owned_by_compose_and_no_api_is_managed():
    shipper = yaml.safe_load((ROOT / "deploy/monitoring/compose.shipper.yaml").read_text())
    assert shipper["volumes"]["producer-spool"] == {"name": producer_runtime.VOLUME, "external": True}
    assert set(shipper["services"]) == {"spool-init", "shipper"}
