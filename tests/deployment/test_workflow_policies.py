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
    assert "pull_request" in ci["on"]
    assert ci["permissions"] == {"contents": "read"}
    assert all(job["runs-on"] == ["self-hosted", "flight-training"] for job in ci["jobs"].values())
    text = (ROOT / ".github/workflows/1_ci.yml").read_text()
    for forbidden in ("docker push", "docker/login-action", "packages: write", "pull_request_target"):
        assert forbidden not in text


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


def test_operational_delivery_can_read_q4_artifact_without_triggering_on_ci():
    delivery = workflow("2_delivery.yml")
    assert delivery["permissions"]["actions"] == "read"
    assert delivery["on"]["workflow_run"]["workflows"] == ["Operational cascade Q4 evaluation"]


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


def test_hierarchical_ci_is_research_only_and_requires_trusted_manual_dispatch():
    ci = workflow('1_ci.yml')
    metadata = ci['jobs']['finalist-contract']
    commands = ' '.join(step.get('run', '') for step in metadata['steps'])
    assert 'scripts.training.hierarchical_frozen_contract' in commands
    assert '--smoke' not in commands and 'dvc pull' not in commands
    job = ci['jobs']['hierarchical-research']
    for requirement in ("workflow_dispatch", "refs/heads/develop", "inputs.verify_hierarchical == true"):
        assert requirement in job['if']
    commands = ' '.join(step.get('run', '') for step in job['steps'])
    assert 'dvc pull models/hierarchical-research.dvc' in commands
    assert '--artifacts models/hierarchical-research --smoke' in commands
    assert 'frozen_delivery' not in commands and 'dvc push' not in commands


def test_operational_q4_requires_manual_develop_dispatch_and_never_fits_or_publishes():
    config = workflow("5_operational_q4.yml")
    assert set(config["on"]) == {"workflow_dispatch"}
    assert config["permissions"] == {"contents": "read"}
    job = config["jobs"]["evaluate"]
    assert job["runs-on"] == ["self-hosted", "flight-training"]
    assert job["if"] == "github.ref == 'refs/heads/develop'"
    commands = " ".join(step.get("run", "") for step in job["steps"])
    assert "scripts.training.operational_q4" in commands
    assert "TRUSTED_REPORT_SHA256" in commands
    assert "LAIA_Q4_RESULTS_DIR" in commands
    assert "dvc pull models/operational-cascade.dvc data/raw/bts_q4.dvc" in commands
    for forbidden in ("dvc push", "docker push", "mlflow", "train_operational_cascade"):
        assert forbidden not in commands
    assert "--history-seed-sha256" in commands
    assert "scripts.training.q4_history_seed" in commands
    assert '--q4-database "$Q4_OUTPUT/monitor.sqlite"' in commands
    assert 'chmod g+r "$Q4_OUTPUT/january-seed.sqlite"' in commands
    assert "january_seed_sha256" in commands
    upload = next(step for step in job["steps"] if step["name"] == "Upload Q4 release evidence")
    assert "report.json" in upload["with"]["path"] and "release-evidence.json" in upload["with"]["path"]
    assert upload["with"]["if-no-files-found"] == "error"


def test_direct_operational_q4_requires_trusted_seed_and_data_without_publication():
    config = workflow("6_operational_direct_q4.yml")
    assert set(config["on"]) == {"workflow_dispatch"}
    assert config["permissions"] == {"contents": "read"}
    job = config["jobs"]["evaluate"]
    assert job["runs-on"] == ["self-hosted", "flight-training"]
    assert job["if"] == "github.ref == 'refs/heads/develop'"
    commands = " ".join(step.get("run", "") for step in job["steps"])
    for required in ("models/operational-release", "--trusted-data-manifest-sha256",
                     "--history-seed-sha256", "2023-10 2023-11 2023-12"):
        assert required in commands
    for forbidden in ("dvc ", "docker push", "mlflow", "train_operational_cascade"):
        assert forbidden not in commands


def test_direct_operational_q4_uploads_evidence_only_after_full_evaluation():
    job = workflow("6_operational_direct_q4.yml")["jobs"]["evaluate"]
    steps = job["steps"]
    evaluation = next(step for step in steps if step.get("id") == "evaluate")
    evidence = next(step for step in steps if step["name"] == "Bind evaluation evidence to the reviewed source")
    upload = next(step for step in steps if step["name"] == "Upload Q4 release evidence")
    assert steps.index(evaluation) < steps.index(evidence) < steps.index(upload)
    assert "--allow-partial" not in evaluation["run"]
    for field in ("source_sha", "source_tree", "q4_run_id", "q4_attempt", "report_sha256",
                  "candidate_report_sha256", "data_manifest_sha256", "seed_sha256"):
        assert field in evidence["run"]
    assert upload["with"]["if-no-files-found"] == "error"
    assert "report.json" in upload["with"]["path"] and "release-evidence.json" in upload["with"]["path"]


def test_ci_builds_operational_image_without_a_candidate_or_publication():
    ci = workflow("1_ci.yml")["jobs"]["test"]
    step = next(step for step in ci["steps"] if step["name"].startswith("Build operational image"))
    assert "scripts.deployment.prepare_operational_context" in step["run"]
    assert "--network none" in step["run"]
    assert "LAIA_CANDIDATE_DIR" in step["run"]
    assert "docker push" not in step["run"]
    smoke = next(step for step in ci["steps"] if step["name"].startswith("Smoke test operational image"))
    assert "validation_operational_fixture.py" in smoke["run"]
    assert "--network none" in smoke["run"]
    assert "docker push" not in smoke["run"]


def test_ci_verifies_dvc_candidate_only_on_trusted_develop_push():
    ci = workflow("1_ci.yml")["jobs"]["test"]
    step = next(step for step in ci["steps"] if step["name"] == "Verify reviewed operational candidate from DVC")
    command = step["run"]
    assert step["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/develop'"
    assert "dvc pull models/operational-cascade.dvc" in command
    assert 'test "$(dvc --version)" = "3.67.1"' in command
    assert "87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0" in command
    assert "--network none" in command and "create_application" in command
    assert "dvc push" not in command and "docker push" not in command


def test_operational_delivery_requires_q4_and_matching_ci_before_publication():
    delivery = workflow("2_delivery.yml")["jobs"]["operational"]
    for requirement in ("conclusion == 'success'", "workflow_dispatch", "5_operational_q4.yml",
                        "head_branch == 'develop'", "head_repository.full_name == github.repository"):
        assert requirement in delivery["if"]
    steps = delivery["steps"]
    admit = next(step for step in steps if step["name"] == "Admit Q4 and matching CI")
    pull = next(step for step in steps if step["name"] == "Verify source and pull DVC candidate")
    register = next(step for step in steps if step["name"] == "Register the exact evaluated cascade")
    build = next(step for step in steps if step["name"] == "Build and publish evaluated cascade image")
    assert "--check-provenance" in admit["run"] and "january_seed_sha256" in admit["run"]
    assert "dvc pull models/operational-cascade.dvc" in pull["run"]
    assert "register-operational" in register["run"]
    assert steps.index(admit) < steps.index(pull) < steps.index(register) < steps.index(build)


def test_operational_staging_admits_candidate_and_seed_before_rollout():
    staging = workflow("3_staging.yml")
    assert staging["jobs"]["stage"]["if"].lstrip().startswith("false &&")
    steps = staging["jobs"]["operational"]["steps"]
    admit = next(step for step in steps if step["name"] == "Admit cascade release chain")
    seed = next(step for step in steps if step["name"] == "Verify source and staging seed")
    rollout = next(step for step in steps if step.get("id") == "rollout")
    upload = next(step for step in steps if step["name"] == "Upload validated cascade release")
    assert "--check-provenance" in admit["run"]
    assert "JANUARY_SEED_SHA256" in seed["run"]
    assert "scripts.deployment.operational_rollout" in rollout["run"]
    assert "--no-shipper" in rollout["run"] and "--state-volume" in rollout["run"]
    assert steps.index(admit) < steps.index(seed) < steps.index(rollout) < steps.index(upload)
    assert all(f"steps.{name}.outcome == 'success'" in upload["if"] for name in ("rollout", "record", "registry"))


def test_operational_deployment_requires_matching_staging_and_seed():
    deployment = workflow("4_deployment.yml")
    assert deployment["jobs"]["deploy"]["if"].lstrip().startswith("false &&")
    job = deployment["jobs"]["operational"]
    assert "refs/heads/main" in job["if"]
    steps = job["steps"]
    verify = next(step for step in steps if step["name"] == "Verify cascade release chain")
    download = next(step for step in steps if step["name"] == "Download exact January seed")
    seed = next(step for step in steps if step["name"] == "Verify production seed")
    rollout = next(step for step in steps if step.get("id") == "rollout")
    assert "--check-provenance" in verify["run"]
    assert "JANUARY_SEED_SHA256" in seed["run"]
    assert "scripts.deployment.operational_rollout" in rollout["run"]
    assert download["with"]["run-id"] == "${{ env.Q4_RUN_ID }}"
    assert "--install-seed-in-volume" in rollout["run"] and "--retain-previous" in rollout["run"]
    assert "--shipper-image \"$IMAGE\"" in rollout["run"]
    assert steps.index(verify) < steps.index(download) < steps.index(seed) < steps.index(rollout)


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


def test_vm_ci_uses_no_fit_synthetic_validation_and_defers_model_family_checks():
    ci = (ROOT / ".github/workflows/1_ci.yml").read_text()
    assert "-r requirements-flight-dev.txt" in ci
    assert "scripts.fixtures.validation_flight_fixture" in ci
    assert "scripts.fixtures.train_flight_fixture" not in ci
    assert "tests/deployment/test_model_runtime.py" not in ci
    assert " --with-fixture" not in ci
    assert "python -m pytest -v\n" not in ci
    assert "libgomp1" in (ROOT / "Dockerfile").read_text()


def test_vm_delivery_is_disabled_until_cascade_q4_path_is_ready():
    delivery = workflow("2_delivery.yml")["jobs"]["deliver"]
    assert delivery["if"].lstrip().startswith("false &&")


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
