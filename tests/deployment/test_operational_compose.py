"""Static checks for the uncommissioned operational deployment template."""
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]


def test_operational_compose_uses_isolated_persistent_mounts_and_loopback():
    template = yaml.safe_load((ROOT / "deploy/operational/compose.yaml").read_text())
    assert set(template["services"]) == {"operational-api"}
    api = template["services"]["operational-api"]
    assert api["user"] == "10001:10001"
    assert api["read_only"] is True
    assert "ALL" in api["cap_drop"]
    assert "no-new-privileges:true" in api["security_opt"]
    assert api["ports"] == ["127.0.0.1:${LAIA_OPERATIONAL_PORT:?Set a loopback port}:8000"]
    mounts = {mount["target"]: mount for mount in api["volumes"]}
    assert set(mounts) == {"/candidate", "/state", "/run/secrets/operational_metrics_token"}
    assert mounts["/candidate"]["read_only"] is True
    assert mounts["/run/secrets/operational_metrics_token"]["read_only"] is True
    assert not mounts["/state"].get("read_only", False)
    assert all(mount["bind"]["create_host_path"] is False for mount in mounts.values())
    assert api["environment"]["LAIA_MONITOR_DB"] == "/state/operational.sqlite"
    assert api["environment"]["LAIA_MONITOR_READ_TOKEN_FILE"] == "/run/secrets/operational_metrics_token"


def test_operational_compose_requires_explicit_runtime_and_resource_values():
    text = (ROOT / "deploy/operational/compose.yaml").read_text()
    for name in (
        "LAIA_OPERATIONAL_IMAGE", "LAIA_OPERATIONAL_CPUS", "LAIA_OPERATIONAL_MEMORY",
        "LAIA_OPERATIONAL_TMP_SIZE", "LAIA_OPERATIONAL_PORT", "LAIA_TRUSTED_REPORT_SHA256",
        "LAIA_MAX_HISTORY_ROWS", "LAIA_OPERATIONAL_CANDIDATE_DIR", "LAIA_OPERATIONAL_STATE_DIR",
        "LAIA_OPERATIONAL_METRICS_TOKEN_FILE",
    ):
        assert "${" + name + ":?" in text
    assert "docker.sock" not in text


def test_optional_shipper_requires_operational_mode_and_uses_same_state():
    template = yaml.safe_load((ROOT / "deploy/operational/compose.shipper.yaml").read_text())
    shipper = template["services"]["operational-shipper"]
    assert shipper["user"] == "10001:10001"
    assert shipper["read_only"] is True
    assert "ALL" in shipper["cap_drop"]
    assert "no-new-privileges:true" in shipper["security_opt"]
    assert "--operational-store" in shipper["command"]
    assert "--allow-http" not in shipper["command"]
    assert "/state/operational.sqlite" in shipper["command"]
    assert shipper["depends_on"]["operational-api"]["condition"] == "service_healthy"
    mounts = {mount["target"]: mount for mount in shipper["volumes"]}
    assert mounts["/state"]["source"].startswith("${LAIA_OPERATIONAL_STATE_DIR:?")
    assert mounts["/run/secrets/operational_ingest_token"]["read_only"] is True
    assert mounts["/run/certs/monitor-ca.crt"]["read_only"] is True
    assert all(mount["bind"]["create_host_path"] is False for mount in mounts.values())


def test_optional_history_seed_is_read_only_and_requires_checksum():
    template = yaml.safe_load((ROOT / "deploy/operational/compose.seed.yaml").read_text())
    api = template["services"]["operational-api"]
    assert api["environment"]["LAIA_HISTORY_SEED"] == "/history/seed.sqlite"
    assert api["environment"]["LAIA_HISTORY_SEED_SHA256"].startswith("${LAIA_HISTORY_SEED_SHA256:?")
    mount = api["volumes"][0]
    assert mount["target"] == "/history/seed.sqlite"
    assert mount["read_only"] is True
    assert mount["bind"]["create_host_path"] is False
