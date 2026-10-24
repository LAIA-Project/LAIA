"""Regression gates for PR isolation, production admission and candidate provenance."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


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


def test_production_requires_manual_main_dispatch():
    deploy = workflow("4_deployment.yml")
    assert set(deploy["on"]) == {"workflow_dispatch"}
    gate = deploy["jobs"]["deploy"]["if"]
    assert "workflow_dispatch" in gate and "refs/heads/main" in gate


def test_delivery_requires_tested_same_repository_push():
    delivery = workflow("2_delivery.yml")["jobs"]["deliver"]
    for required in ("conclusion == 'success'", "event == 'push'", "head_branch == 'develop'",
                     "head_repository.full_name == github.repository"):
        assert required in delivery["if"]
    checkout = next(step for step in delivery["steps"] if step.get("uses", "").startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ github.event.workflow_run.head_sha }}"
    build = next(step for step in delivery["steps"] if step.get("id") == "build")
    assert build["with"]["context"] == "${{ env.BUILD_CONTEXT }}"


BASE_CANDIDATE = {
    "phase": "candidate", "release_id": "r123-1",
    "source": {"repository": "LAIA-Project/LAIA", "branch": "develop",
               "sha": "a" * 40, "tree": "b" * 40, "ci_run_id": "122"},
    "training": {"delivery_run_id": "123", "attempt": "1", "model_sha256": "c" * 64},
    "serving": {"image": "ghcr.io/laia-project/laia/ml-flask-app@sha256:" + "d" * 64},
}


@pytest.mark.skipif(sys.platform != "linux" or not shutil.which("jq"), reason="Linux Bash/jq check")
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
    steps = workflow("3_staging.yml")["jobs"]["stage"]["steps"]
    admission = next(step["run"] for step in steps if step["name"] == "Admit candidate")
    local_gate = admission.split("SOURCE_SHA=$(", 1)[0]
    env = dict(os.environ, RELEASE_DIR=str(tmp_path), GITHUB_REPOSITORY="LAIA-Project/LAIA",
               DELIVERY_RUN_ID="123")
    result = subprocess.run(["bash", "-c", local_gate], env=env, capture_output=True, text=True)
    assert (result.returncode == 0) is passes, result.stderr
