from datetime import datetime, timezone
import hashlib
import json
import sys

import pytest

from scripts.deployment import release

REPO = "LAIA-Project/LAIA"
TREE = "b" * 40


@pytest.fixture
def bundle(tmp_path):
    data = {"phase": "candidate", "release_id": "r123-1", "previous_sha256": None,
            "source": {"repository": REPO, "branch": "develop", "sha": "a" * 40, "tree": TREE, "ci_run_id": "122"},
            "training": {"delivery_run_id": "123", "attempt": "1", "model_sha256": "c" * 64},
            "serving": {"image": "ghcr.io/laia-project/laia/ml-flask-app@sha256:" + "d" * 64}}
    raw = json.dumps(data).encode()
    staged = {"phase": "staging", "result": "pass", "release_id": "r123-1", "staging_run_id": "124",
              "staging_attempt": "1", "previous_sha256": hashlib.sha256(raw).hexdigest()}
    (tmp_path / "candidate.json").write_bytes(raw)
    (tmp_path / "staging.json").write_text(json.dumps(staged))
    return data, staged, raw, tmp_path


@pytest.mark.parametrize("field,value", [("result", "fail"), ("release_id", "r999-1"),
                                         ("staging_run_id", "125"), ("previous_sha256", "e" * 64),
                                         ("staging_attempt", True)])
def test_chain_rejects_failed_mixed_or_tampered_records(bundle, field, value):
    data, staged, raw, _ = bundle
    staged[field] = value
    with pytest.raises(ValueError):
        release.chain(data, staged, raw, REPO, TREE, "124")


def test_chain_uses_original_bytes_and_exact_tree(bundle):
    data, staged, raw, _ = bundle
    assert release.chain(data, staged, raw, REPO, TREE, "124")["RELEASE_ID"] == "r123-1"
    for changed, tree in [(raw + b"\n", TREE), (raw, "e" * 40), (raw, None)]:
        with pytest.raises(ValueError):
            release.chain(data, staged, changed, REPO, tree, "124")


def test_operational_candidate_requires_bound_model_config_report_and_image(bundle):
    data, staged, _, _ = bundle
    data["training"]["feature_config_sha256"] = "e" * 64
    data["serving"] = {
        "format": "operational-cascade",
        "report_sha256": "f" * 64,
        "image": "ghcr.io/laia-project/laia/operational-cascade@sha256:" + "d" * 64,
    }
    data["evaluation"] = {
        "q4_run_id": "125", "q4_attempt": "1", "report_sha256": "1" * 64,
        "data_manifest_sha256": "2" * 64, "seed_sha256": "3" * 64, "january_seed_sha256": "4" * 64,
    }
    raw = json.dumps(data).encode()
    staged["previous_sha256"] = hashlib.sha256(raw).hexdigest()
    admitted = release.chain(data, staged, raw, REPO, TREE, "124")
    assert admitted["SERVING_FORMAT"] == "operational-cascade"
    assert admitted["REPORT_SHA256"] == "f" * 64

    for section, field, invalid in (
        ("training", "feature_config_sha256", None),
        ("serving", "report_sha256", "not-a-checksum"),
        ("serving", "image", "ghcr.io/laia-project/laia/ml-flask-app@sha256:" + "d" * 64),
        ("serving", "format", "unknown"),
        ("evaluation", "q4_run_id", "0"),
        ("evaluation", "report_sha256", "invalid"),
        ("evaluation", "january_seed_sha256", "invalid"),
    ):
        original = data[section][field]
        data[section][field] = invalid
        with pytest.raises(ValueError):
            release.candidate(data, REPO)
        data[section][field] = original


def test_operational_q4_evidence_rejects_partial_or_mismatched_results(tmp_path, monkeypatch):
    candidate, manifest, seed = "c" * 64, "d" * 64, "e" * 64
    archives = {f"{month}.zip": str(month)[-1] * 64 for month in (10, 11, 12)}
    report = {
        "scope": "q4_inference_only", "trusted_candidate_report_sha256": candidate,
        "history_seed_sha256": seed, "scores": {"count": 12},
        "trusted_data_manifest": {"manifest_sha256": manifest, "archive_sha256": archives},
        "source_sha256": {f"/data/{name}": digest for name, digest in archives.items()},
    }
    raw = json.dumps(report).encode()
    evidence = {
        "repository": REPO, "source_sha": "a" * 40, "source_tree": TREE,
        "q4_run_id": "123", "q4_attempt": "1", "candidate_report_sha256": candidate,
        "report_sha256": hashlib.sha256(raw).hexdigest(),
        "data_manifest_sha256": manifest, "seed_sha256": seed,
    }
    def admit():
        return release.operational_q4(
            evidence, json.dumps(report).encode(), repository=REPO, source_sha="a" * 40, tree=TREE,
            run="123", attempt="1", candidate_report_sha256=candidate)

    assert admit() == evidence["report_sha256"]
    evidence["january_seed_sha256"] = "invalid"
    with pytest.raises(ValueError, match="January seed"):
        admit()
    evidence["january_seed_sha256"] = "f" * 64
    assert admit() == evidence["report_sha256"]
    (tmp_path / "evidence.json").write_text(json.dumps(evidence))
    (tmp_path / "report.json").write_bytes(raw)
    monkeypatch.setattr(sys, "argv", [
        "release", "operational-q4", "--repository", REPO,
        "--source-sha", "a" * 40, "--tree", TREE, "--run-id", "123", "--attempt", "1",
        "--candidate-report-sha256", candidate, "--evidence", str(tmp_path / "evidence.json"),
        "--report", str(tmp_path / "report.json"), "--github-env", str(tmp_path / "env"),
    ])
    release.main()
    assert (tmp_path / "env").read_text() == f"Q4_REPORT_SHA256={evidence['report_sha256']}\n"
    for obj, key, invalid in (
        (evidence, "source_sha", "f" * 40),
        (evidence, "report_sha256", "0" * 64),
        (report, "scope", "synthetic_partial_inference_only"),
        (report, "history_seed_sha256", "0" * 64),
        (report, "source_sha256", {"/data/one.zip": "0" * 64}),
    ):
        original = obj[key]
        obj[key] = invalid
        if obj is report:
            evidence["report_sha256"] = hashlib.sha256(json.dumps(report).encode()).hexdigest()
        with pytest.raises(ValueError):
            admit()
        obj[key] = original
        evidence["report_sha256"] = hashlib.sha256(raw).hexdigest()


def test_operational_q4_accepts_only_matching_dvc_pointer_and_version():
    candidate, pointer, seed = "c" * 64, "d" * 64, "e" * 64
    sources = {f"/data/{month}.zip": str(month)[-1] * 64 for month in (10, 11, 12)}
    report = {
        "scope": "q4_inference_only", "trusted_candidate_report_sha256": candidate,
        "history_seed_sha256": seed, "scores": {"count": 12}, "source_sha256": sources,
        "dvc": {"pointer_sha256": pointer, "dvc_version": "3.67.1"},
        "trusted_data_manifest": None,
    }
    evidence = {
        "repository": REPO, "source_sha": "a" * 40, "source_tree": TREE,
        "q4_run_id": "123", "q4_attempt": "1", "candidate_report_sha256": candidate,
        "dvc_pointer_sha256": pointer, "seed_sha256": seed,
    }
    def admit():
        raw = json.dumps(report).encode()
        evidence["report_sha256"] = hashlib.sha256(raw).hexdigest()
        return release.operational_q4(
            evidence, raw, repository=REPO, source_sha="a" * 40, tree=TREE,
            run="123", attempt="1", candidate_report_sha256=candidate)

    assert admit() == evidence["report_sha256"]
    report["dvc"]["pointer_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="DVC evidence"):
        admit()
    report["dvc"]["pointer_sha256"] = pointer
    report["dvc"]["dvc_version"] = "3.0.0"
    with pytest.raises(ValueError, match="DVC evidence"):
        admit()
    report["dvc"]["dvc_version"] = "3.67.1"
    evidence["data_manifest_sha256"] = "f" * 64
    with pytest.raises(ValueError, match="Exactly one"):
        admit()


def test_operational_release_checks_dvc_q4_workflow_provenance(bundle):
    data, _, _, _ = bundle
    data["training"]["feature_config_sha256"] = "e" * 64
    data["serving"] = {
        "format": "operational-cascade", "report_sha256": "f" * 64,
        "image": "ghcr.io/laia-project/laia/operational-cascade@sha256:" + "d" * 64,
    }
    data["evaluation"] = {
        "q4_run_id": "125", "q4_attempt": "1", "report_sha256": "1" * 64,
        "dvc_pointer_sha256": "2" * 64, "seed_sha256": "3" * 64, "january_seed_sha256": "4" * 64,
    }
    release.candidate(data, REPO)

    class Runs:
        repository = REPO
        def get(self, path):
            run = int(path.rsplit("/", 1)[1])
            return {122: good_run(122, "1_ci.yml", "push"),
                    123: good_run(123, "2_delivery.yml"),
                    125: good_run(125, "5_operational_q4.yml", "workflow_dispatch")}[run]

    release.provenance(Runs(), data)
    data["evaluation"]["data_manifest_sha256"] = "4" * 64
    with pytest.raises(ValueError, match="Exactly one"):
        release.candidate(data, REPO)


def test_duplicate_json_and_symlink_records_are_rejected(tmp_path):
    path = tmp_path / "record.json"
    path.write_text('{"phase":"candidate","phase":"staging"}')
    with pytest.raises(ValueError, match="Duplicate"):
        release.load(path)
    if sys.platform == "linux":
        link = tmp_path / "link"
        link.symlink_to(path)
        with pytest.raises(ValueError):
            release.load(link)


def good_run(run_id, path="3_staging.yml", event="workflow_run"):
    return {"id": int(run_id), "status": "completed", "conclusion": "success", "event": event,
            "path": ".github/workflows/" + path, "run_attempt": 1,
            "head_repository": {"full_name": REPO}, "head_sha": "a" * 40, "head_branch": "develop"}


@pytest.mark.parametrize("field,value", [("conclusion", "failure"), ("event", "workflow_dispatch"),
                                         ("status", "in_progress"), ("run_attempt", 2),
                                         ("head_sha", "f" * 40), ("head_branch", "main")])
def test_ci_provenance_rejects_wrong_run_properties(field, value):
    run = good_run(122, "1_ci.yml", "push")
    run[field] = value
    with pytest.raises(ValueError):
        release.check_run(run, REPO, "122", ".github/workflows/1_ci.yml", "push", attempt="1", sha="a" * 40)


def test_all_three_workflow_provenance_links_are_checked(bundle):
    data, staged, _, _ = bundle
    class API:
        repository = REPO
        def get(self, path):
            run_id = int(path.rsplit("/", 1)[1])
            return {122: good_run(122, "1_ci.yml", "push"),
                    123: good_run(123, "2_delivery.yml"), 124: good_run(124)}[run_id]
    release.provenance(API(), data, staged)
    data["training"]["attempt"] = "2"
    with pytest.raises(ValueError, match="attempt"):
        release.provenance(API(), data, staged)


def test_q4_requires_a_successful_ci_push_for_the_same_source():
    class Runs:
        repository = REPO
        def __init__(self, runs):
            self.runs = runs
        def get(self, path):
            assert "head_sha=" + "a" * 40 in path
            return {"workflow_runs": self.runs}

    wrong = dict(good_run(122, "1_ci.yml", "push"), head_sha="f" * 40)
    with pytest.raises(ValueError, match="No successful"):
        release.matching_ci_run(Runs([wrong]), "a" * 40)
    assert release.matching_ci_run(Runs([wrong, good_run(123, "1_ci.yml", "push")]), "a" * 40) == "123"


def artifact(artifact_id, run=124, created="2026-10-24T12:00:00Z", expired=False):
    return {"id": artifact_id, "name": "staged-" + TREE, "workflow_run": {"id": run},
            "created_at": created, "expires_at": "2099-01-01T00:00:00Z", "expired": expired}


class API:
    repository = REPO
    def __init__(self, pages, runs=None):
        self.pages, self.runs, self.calls = pages, runs or {}, []
    def get(self, path):
        self.calls.append(path)
        if path.startswith("actions/artifacts?"):
            page = int(path.rsplit("page=", 1)[1])
            return {"artifacts": self.pages.get(page, [])}
        run = int(path.rsplit("/", 1)[1])
        return self.runs.get(run, good_run(run))


def test_selection_paginates_sorts_and_excludes_failed_runs():
    page = [artifact(i, expired=True) for i in range(1, 99)]
    page += [artifact(200, run=125, created="2026-10-25T00:00:00Z"), artifact(201)]
    api = API({1: page, 2: [artifact(300)]}, {125: dict(good_run(125), conclusion="failure")})
    result = release.select_artifact(api, TREE)
    assert result == {"artifact_id": "300", "run_id": "124", "tree": TREE}
    assert any("page=2" in path for path in api.calls)


def test_selection_can_pin_run_and_does_not_depend_on_api_order():
    items = [artifact(1, run=124), artifact(3, run=126), artifact(2, run=124)]
    for batch in (items, list(reversed(items))):
        assert release.select_artifact(API({1: batch}), TREE, "124")["artifact_id"] == "2"


def test_no_expired_or_incomplete_selection():
    with pytest.raises(ValueError, match="No successful"):
        release.select_artifact(API({1: [artifact(1, expired=True)]}), TREE)
    api = API({page: [artifact(i, expired=True) for i in range(1, 101)] for page in range(1, 21)})
    with pytest.raises(ValueError, match="pagination limit"):
        release.select_artifact(api, TREE)


def test_expiry_time_is_checked_even_if_expired_flag_is_false():
    item = artifact(1)
    item["expires_at"] = "2026-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        release.select_artifact(API({1: [item]}), TREE, now=datetime(2026, 10, 24, tzinfo=timezone.utc))


@pytest.mark.skipif(sys.platform != "linux", reason="Linux install/ACL directory semantics")
def test_success_archive_survives_later_failure_and_can_recover(bundle, tmp_path):
    _, staged, _, source = bundle
    root = tmp_path / "releases"
    root.mkdir()
    release.retain(source / "candidate.json", REPO, root, source / "staging.json")
    failed = dict(staged, result="fail", staging_run_id="125")
    (source / "failed.json").write_text(json.dumps(failed))
    release.retain(source / "candidate.json", REPO, root, source / "failed.json")
    assert json.loads((root / "r123-1/staging.json").read_text())["result"] == "pass"
    destination = tmp_path / "recovered"
    destination.mkdir()
    result = release.recover(root, "r123-1/staging-124-1", destination, REPO, TREE)
    assert result["artifact_id"] == ""
    assert (destination / "candidate.json").read_bytes() == (source / "candidate.json").read_bytes()
    with pytest.raises(ValueError):
        release.recover(root, "r123-1/staging-124-1", destination, REPO, "e" * 40)


@pytest.mark.parametrize("reference", ["../outside", "/tmp/record", "r123-1/../../outside", "r123-1/staging-0-1"])
def test_recovery_does_not_allow_arbitrary_paths(tmp_path, reference):
    with pytest.raises(ValueError):
        release.recover(tmp_path, reference, tmp_path, REPO, TREE)


def test_immutable_record_cannot_be_overwritten(tmp_path):
    path = tmp_path / "candidate.json"
    release.write(path, b"original")
    release.write(path, b"original")
    with pytest.raises(ValueError):
        release.write(path, b"changed")
    assert path.read_bytes() == b"original"
