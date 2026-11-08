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
