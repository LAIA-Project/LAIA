"""Regression gates for PR isolation, production admission and candidate provenance."""
import copy
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import uuid

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def workflow(name):
    return yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)


def test_pr_checks_use_the_ci_runner_and_cannot_publish():
    ci = workflow("1_ci.yml")
    assert "pull_request_target" in ci["on"]
    assert ci["permissions"] == {"contents": "read"}
    gate = ci["jobs"]["authorize"]
    assert gate["runs-on"] == "ubuntu-latest"
    assert all("uses" in step and "checkout" not in step["uses"] for step in gate["steps"])
    for name in ("test", "finalist-contract"):
        job = ci["jobs"][name]
        assert job["runs-on"] == ["self-hosted", "flight-training"]
        assert job["needs"] == "authorize"
        assert "needs.authorize.outputs.allowed == 'true'" in job["if"]
        checkout = next(step for step in job["steps"]
                        if step.get("uses", "").startswith("actions/checkout"))
        assert checkout["with"]["ref"] == "${{ github.event.pull_request.head.sha || github.sha }}"
        assert checkout["with"]["persist-credentials"] == "false"
    text = (ROOT / ".github/workflows/1_ci.yml").read_text()
    for forbidden in ("docker push", "docker/login-action", "packages: write"):
        assert forbidden not in text


@pytest.mark.parametrize("filename,job_name", [
    ("1_ci.yml", "authorize"), ("close_external_prs.yml", "close-pr"),
])
@pytest.mark.parametrize("status", [204, 404, 403, 500])
def test_collaborator_policy_executes_and_surfaces_api_failures(filename, job_name, status):
    job = workflow(filename)["jobs"][job_name]
    script = job["steps"][0]["with"]["script"]
    harness = """
const assert = require('node:assert/strict');
const [script, statusText, job] = process.argv.slice(1);
const status = Number(statusText);
const outputs = {};
const updates = [];
const context = {
  eventName: 'pull_request_target', repo: {owner: 'team', repo: 'project'},
  issue: {number: 12}, payload: {pull_request: {user: {login: 'author'}}}
};
const github = {rest: {
  repos: {checkCollaborator: async args => {
    assert.deepEqual(args, {owner: 'team', repo: 'project', username: 'author'});
    if (status !== 204) throw Object.assign(new Error('API failure'), {status});
    return {status};
  }},
  pulls: {update: async args => updates.push(args)}
}};
const core = {info() {}, warning() {}, setOutput: (key, value) => outputs[key] = value};
const execute = new (Object.getPrototypeOf(async () => {}).constructor)(
  'github', 'context', 'core', script);
(async () => {
  if (status === 403 || status === 500) {
    await assert.rejects(execute(github, context, core), error => error.status === status);
    assert.deepEqual(outputs, {});
    assert.deepEqual(updates, []);
    return;
  }
  await execute(github, context, core);
  if (job === 'authorize') {
    assert.equal(outputs.allowed, status === 204 ? 'true' : 'false');
    assert.deepEqual(updates, []);
    context.eventName = 'push';
    github.rest.repos.checkCollaborator = () => { throw new Error('Unexpected API call'); };
    await execute(github, context, core);
    assert.equal(outputs.allowed, 'true');
  } else {
    assert.deepEqual(updates, status === 404
      ? [{owner: 'team', repo: 'project', pull_number: 12, state: 'closed'}] : []);
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    subprocess.run(["node", "-e", harness, script, str(status), job_name],
                   check=True, capture_output=True, text=True, timeout=10)


def test_external_pr_closure_never_executes_pr_code():
    policy = workflow("close_external_prs.yml")
    assert policy["on"] == {"pull_request_target": {"types": ["opened", "reopened"]}}
    assert policy["permissions"] == {"pull-requests": "write"}
    job = policy["jobs"]["close-pr"]
    assert job["runs-on"] == "ubuntu-latest"
    assert len(job["steps"]) == 1
    assert job["steps"][0]["uses"] == "actions/github-script@v7"


def test_ci_does_not_require_sudo_on_the_self_hosted_runner():
    """The flight-training runner has no passwordless sudo (PR 47 failed on it)."""
    for name in ("1_ci.yml", "2_delivery.yml"):
        assert "sudo " not in (ROOT / ".github/workflows" / name).read_text(), name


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


def test_delivery_uses_frozen_finalists_and_only_q4():
    text = (ROOT / ".github/workflows/2_delivery.yml").read_text()
    assert 'MONTHS=(2023-10 2023-11 2023-12)' in text
    assert 'scripts.training.frozen_delivery --manifest' in text
    assert 'scripts.training.delivery --training-config' not in text
    assert '$FINALIST_BUNDLE:/frozen:ro' in text
    staging = (ROOT / ".github/workflows/3_staging.yml").read_text()
    assert 'test "$ACTUAL_CONFIG" = "$FEATURE_CONFIG_SHA256"' in staging


def test_delivery_pulls_versioned_q4_through_dvc_and_fails_closed():
    text = (ROOT / ".github/workflows/2_delivery.yml").read_text()
    assert 'dvc pull data/raw/bts_q4.dvc' in text
    assert 'test "$(dvc --version)" = "3.67.1"' in text
    assert 'LAIA_DATA_VERSION' in text and '-e LAIA_DATA_VERSION' in text
    # No silent fallback: a missing DVC store must stop the release rather than use unversioned data.
    assert 'download_bts' not in text
    assert (ROOT / "data/raw/bts_q4.dvc").is_file() and (ROOT / ".dvc/config").is_file()


def test_pr_checks_configuration_without_q4_or_deserialization():
    ci = workflow('1_ci.yml')['jobs']['finalist-contract']
    commands = ' '.join(step.get('run', '') for step in ci['steps'])
    assert 'scripts.training.prepare_frozen_bundle' in commands and '--check' in commands
    assert 'download_bts' not in commands and 'frozen_delivery' not in commands
    assert ci['runs-on'] == ['self-hosted', 'flight-training']


def test_delivery_and_ci_use_the_same_reviewed_bundle_and_verified_experiment():
    delivery = workflow('2_delivery.yml')['jobs']['deliver']
    ci = workflow('1_ci.yml')['jobs']['finalist-contract']
    assert delivery['env']['FINALIST_MANIFEST'] == ci['env']['FINALIST_MANIFEST']
    steps = delivery['steps']
    prepare = next(step for step in steps if step['name'] == 'Verify and stage reviewed frozen candidates')
    assert '--network none' in prepare['run'] and '/checkout:ro' in prepare['run']
    assert 'scripts.training.prepare_frozen_bundle' in prepare['run']
    test = next(step for step in steps if step['name'] == 'Test frozen finalists in container')
    assert '--experiment /frozen/experiment.json' in test['run']
    assert '--manifest /frozen/manifest.json' in test['run'] and '--blobs /frozen/blobs' in test['run']
    assert steps.index(prepare) < next(i for i, step in enumerate(steps)
                                     if step['name'] == 'Fetch versioned Q4 test archives')


@pytest.fixture
def delivery_workspace(tmp_path):
    steps = workflow('2_delivery.yml')['jobs']['deliver']['steps']
    setup = next(step['run'] for step in steps
                 if step['name'] == 'Check release storage and create isolated training directory')
    for line in setup.splitlines():
        line = line.strip()
        if line.startswith(('install -d ', 'cp ')):
            args = [arg.replace('$TRAIN_DIR', str(tmp_path)) for arg in shlex.split(line)]
            subprocess.run(args, cwd=ROOT, check=True)
    return tmp_path


def test_delivery_workspace_prepares_the_reviewed_frozen_bundle(delivery_workspace):
    env = os.environ.copy()
    env['PYTHONPATH'] = str(delivery_workspace)
    result = subprocess.run(
        [sys.executable, '-m', 'scripts.training.prepare_frozen_bundle',
         '--repository', str(ROOT), '--manifest', 'configs/finalists/manifest.json',
         '--output', str(delivery_workspace / 'configs/finalists')],
        cwd=delivery_workspace, env=env, capture_output=True, text=True, check=True, timeout=120)
    manifest = json.loads((ROOT / 'configs/finalists/manifest.json').read_text())
    assert json.loads(result.stdout)['models'] == [entry['model'] for entry in manifest['finalists']]


@pytest.mark.skipif(os.environ.get('LAIA_BUILD_MODEL_RUNTIME') != '1',
                    reason='Opt-in owned local Delivery image build')
def test_delivery_image_prepares_the_reviewed_frozen_bundle(delivery_workspace):
    image = 'laia-delivery-bundle:' + uuid.uuid4().hex
    try:
        subprocess.run(
            ['docker', 'build', '--file', str(ROOT / 'deploy/training/Dockerfile'),
             '--tag', image, str(delivery_workspace)],
            cwd=ROOT, check=True, timeout=600)
        result = subprocess.run(
            ['docker', 'run', '--rm', '--network', 'none', '--cpus', '4', '--memory', '4g',
             '--pids-limit', '256', '--user', f'{os.getuid()}:{os.getgid()}',
             '-e', 'HOME=/tmp', '-e', 'OPENBLAS_NUM_THREADS=1', '-e', 'PYTHONPATH=/work',
             '-v', f'{delivery_workspace}:/work', '-v', f'{ROOT}:/checkout:ro', '-w', '/work',
             image, 'python', '-m', 'scripts.training.prepare_frozen_bundle',
             '--repository', '/checkout', '--manifest', 'configs/finalists/manifest.json',
             '--output', '/work/configs/finalists'],
            cwd=ROOT, capture_output=True, text=True, check=True, timeout=120)
        manifest = json.loads((ROOT / 'configs/finalists/manifest.json').read_text())
        assert json.loads(result.stdout)['models'] == [entry['model'] for entry in manifest['finalists']]
    finally:
        result = subprocess.run(['docker', 'image', 'inspect', image], capture_output=True)
        if result.returncode == 0:
            subprocess.run(['docker', 'image', 'rm', image], check=True, timeout=60)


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
