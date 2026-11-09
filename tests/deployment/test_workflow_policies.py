"""Regression gates for PR isolation, production admission and candidate provenance."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def workflow(name):
    return yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)


def test_pr_checks_are_hosted_and_cannot_publish():
    ci = workflow("1_ci.yml")
    assert "pull_request" in ci["on"]
    assert ci["permissions"] == {"contents": "read"}
    assert all(job["runs-on"] == "ubuntu-latest" for job in ci["jobs"].values())
    text = (ROOT / ".github/workflows/1_ci.yml").read_text()
    for forbidden in ("docker push", "docker/login-action", "packages: write", "pull_request_target"):
        assert forbidden not in text


def test_production_deploys_on_push_to_main_only():
    deploy = workflow("4_deployment.yml")
    assert set(deploy["on"]) == {"push"}
    assert deploy["on"]["push"]["branches"] == ["main"]
    gate = deploy["jobs"]["deploy"]["if"]
    assert "event_name == 'push'" in gate and "refs/heads/main" in gate


def test_delivery_requires_tested_same_repository_push():
    delivery = workflow("2_delivery.yml")["jobs"]["deliver"]
    for required in ("conclusion == 'success'", "event == 'push'", "head_branch == 'develop'",
                     "head_repository.full_name == github.repository"):
        assert required in delivery["if"]
    checkout = next(step for step in delivery["steps"] if step.get("uses", "").startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ github.event.workflow_run.head_sha }}"
    build = next(step for step in delivery["steps"] if step.get("id") == "build")
    assert build["with"]["context"] == "${{ env.BUILD_CONTEXT }}"


def test_delivery_uses_explicit_configurable_engine_and_exact_selected_artifacts():
    delivery = workflow("2_delivery.yml")["jobs"]["deliver"]
    assert delivery["env"]["LAIA_TRAINING_CONFIG"] == "${{ vars.LAIA_TRAINING_CONFIG }}"
    assert delivery["env"]["LAIA_FEATURE_SELECTION_POLICY"] == (
        "${{ vars.LAIA_FEATURE_SELECTION_POLICY }}")
    text = (ROOT / ".github/workflows/2_delivery.yml").read_text()
    assert "scripts.training.delivery --training-config" in text
    assert '--feature-selection-policy "$LAIA_FEATURE_SELECTION_POLICY"' in text
    assert 'git ls-files --error-unmatch "$POLICY_PATH"' in text
    assert 'cp "$POLICY_PATH" "$TRAIN_DIR/$POLICY_PATH"' in text
    assert "configs/feature_selection_artifact.schema.json" in text
    assert "--dry-run" in text
    assert "train_candidates" not in text and "categorical_robust" not in text
    assert "configs/training/schema.json" in text
    assert "requirements-experiments.txt" in text
    assert "feature_config_sha256" in text
    assert 'docker image rm "$TRAIN_IMAGE"' in text
    assert text.index("--dry-run") < text.index("Fetch BTS development archives")
    assert 'MONTHS+=("${year}-${month}")' in text
    assert 'TEST_START=$(jq' not in text
    assert '.q4_selection_evaluated == true' in text
    staging = (ROOT / ".github/workflows/3_staging.yml").read_text()
    assert 'test "$ACTUAL_CONFIG" = "$FEATURE_CONFIG_SHA256"' in staging


def test_ci_all_model_inference_and_notebook_dependencies_are_required():
    ci = (ROOT / ".github/workflows/1_ci.yml").read_text()
    assert "-r requirements-flight-dev.txt" in ci
    assert "LAIA_MODEL_RUNTIME_IMAGE" in ci and "tests/deployment/test_model_runtime.py" in ci
    assert "libgomp1" in (ROOT / "Dockerfile").read_text()


BASE_CANDIDATE = {
    "phase": "candidate", "release_id": "r123-1",
    "source": {"repository": "LAIA-Project/LAIA", "branch": "develop",
               "sha": "a" * 40, "tree": "b" * 40, "ci_run_id": "122"},
    "training": {"delivery_run_id": "123", "attempt": "1", "model_sha256": "c" * 64},
    "serving": {"image": "ghcr.io/laia-project/laia/ml-flask-app@sha256:" + "d" * 64},
}


@pytest.mark.parametrize("field,value,passes", [
    (None, None, True),
    ("phase", "staging", False),
    ("release_id", "../../outside", False),
    ("source.repository", "other/repo", False),
    ("source.branch", "main", False),
    ("source.sha", "bad\nvalue", False),
    ("training.delivery_run_id", "999", False),
    ("training.model_sha256", "short", False),
    ("serving.image", "ghcr.io/other/image@sha256:" + "d" * 64, False),
    ("serving.image", "ghcr.io/laia-project/laia/ml-flask-app:latest", False),
])
def test_actual_staging_admission_rejects_invalid_candidates(tmp_path, field, value, passes):
    candidate = copy.deepcopy(BASE_CANDIDATE)
    if field:
        parts = field.split(".")
        target = candidate
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = value
    (tmp_path / "candidate.json").write_text(json.dumps(candidate))
    output = tmp_path / "environment"
    result = subprocess.run([sys.executable, str(ROOT / "scripts/deployment/release.py"), "candidate",
                             "--repository", "LAIA-Project/LAIA", "--candidate", str(tmp_path / "candidate.json"),
                             "--delivery-run", "123", "--attempt", "1", "--github-env", str(output)],
                            capture_output=True, text=True, env=os.environ.copy())
    assert (result.returncode == 0) is passes, result.stderr
    assert output.exists() is passes


def test_staging_cannot_publish_before_record_and_cleanup_succeed():
    steps = workflow("3_staging.yml")["jobs"]["stage"]["steps"]
    upload = next(step for step in steps if step["name"] == "Upload validated release")
    for name in ("checks", "cleanup", "record"):
        assert f"steps.{name}.outcome == 'success'" in upload["if"]
    admission = next(step["run"] for step in steps if step["name"] == "Admit candidate")
    assert "--check-provenance" in admission and "--attempt" in admission


def test_persistent_staging_service_is_gated_loopback_only_and_required_for_publication():
    steps = workflow("3_staging.yml")["jobs"]["stage"]["steps"]
    deploy = next(step for step in steps if step.get("id") == "deploy")
    # Only a fully validated image may replace the running service.
    for name in ("checks", "cleanup"):
        assert f"steps.{name}.outcome == 'success'" in deploy["if"]
    # Reachable only through the host proxy, never published on all interfaces.
    assert '-p "127.0.0.1:${SERVICE_PORT}:8000"' in deploy["run"]
    assert "0.0.0.0" not in deploy["run"]
    # Never replace or delete a container this workflow did not create.
    assert "staging-service" in deploy["run"] and "refusing to replace" in deploy["run"]
    upload = next(step for step in steps if step["name"] == "Upload validated release")
    assert "steps.deploy.outcome == 'success'" in upload["if"]
    record = next(step for step in steps if step.get("id") == "record")
    assert "steps.deploy.outcome == 'success'" in record["env"]["RESULT"]


def test_all_internal_jobs_use_marked_workspace_cleanup():
    for filename in ("2_delivery.yml", "3_staging.yml", "4_deployment.yml"):
        jobs = workflow(filename)["jobs"]
        steps = next(iter(jobs.values()))["steps"]
        cleanup = next(step for step in steps if "scripts.deployment.runtime_workspace cleanup --root" in step.get("run", ""))
        assert "always()" in cleanup["if"]
