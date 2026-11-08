import sys
from pathlib import Path

import pytest

from scripts.deployment import runtime_workspace, runner_preflight


@pytest.mark.parametrize("kind", runtime_workspace.KINDS)
def test_only_current_marked_workspace_is_cleaned(tmp_path, kind):
    keep = tmp_path / "other-job"
    keep.mkdir()
    (keep / "evidence").write_text("keep")
    work = runtime_workspace.create(tmp_path, kind)
    (work / "nested").mkdir()
    (work / "nested/file").write_text("temporary")
    runtime_workspace.cleanup(tmp_path, work, kind)
    runtime_workspace.cleanup(tmp_path, work, kind)
    assert not work.exists() and (keep / "evidence").read_text() == "keep"


def test_unmarked_directory_and_outside_root_are_preserved(tmp_path):
    unmarked = tmp_path / "laia-training.somebody-else"
    unmarked.mkdir()
    with pytest.raises(ValueError):
        runtime_workspace.cleanup(tmp_path, unmarked, "training")
    with pytest.raises(ValueError):
        runtime_workspace.cleanup(tmp_path / "laia-training.somebody-else", tmp_path, "training")
    assert unmarked.exists()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux symbolic-link semantics")
def test_symlink_cannot_redirect_cleanup(tmp_path):
    work = runtime_workspace.create(tmp_path, "training")
    link = tmp_path / "laia-training.link"
    link.symlink_to(work, target_is_directory=True)
    with pytest.raises(ValueError):
        runtime_workspace.cleanup(tmp_path, link, "training")
    assert work.exists()


def test_wrong_workspace_kind_is_preserved(tmp_path):
    work = runtime_workspace.create(tmp_path, "staging")
    with pytest.raises(ValueError):
        runtime_workspace.cleanup(tmp_path, work, "training")
    assert work.exists()


def test_failed_workspace_creation_does_not_leave_an_orphan(monkeypatch, tmp_path):
    def full_disk(*args, **kwargs):
        raise OSError("Injected marker write failure")
    monkeypatch.setattr(Path, "write_text", full_disk)
    with pytest.raises(OSError):
        runtime_workspace.create(tmp_path, "training")
    assert list(tmp_path.iterdir()) == []


def test_preflight_rejects_missing_tools_before_docker(monkeypatch, tmp_path):
    monkeypatch.setattr(runner_preflight.shutil, "which", lambda tool: None if tool == "jq" else "/usr/bin/" + tool)
    with pytest.raises(ValueError, match="jq"):
        runner_preflight.preflight(tmp_path, tmp_path)


def test_preflight_blocks_exhausted_storage(tmp_path):
    with pytest.raises(ValueError, match="space or inodes"):
        runner_preflight.check_storage(tmp_path, 10**30, 0)


def test_cleanup_refuses_foreign_container_before_removal(monkeypatch):
    calls = []
    class Result:
        stdout = ""
    def command(args, **kwargs):
        calls.append(args)
        result = Result()
        result.stdout = "training-123-1" if "ls" in args else "999-1"
        return result
    monkeypatch.setattr(runtime_workspace.subprocess, "run", command)
    with pytest.raises(ValueError, match="another job"):
        runtime_workspace.cleanup_container("training-123-1", "123-1")
    assert not any("rm" in args for args in calls)


@pytest.mark.parametrize("name", ["training-123-1", "staging-123-1", "staging-model-123-1", "staging-registry-123-1"])
def test_cleanup_accepts_workflow_container_names(monkeypatch, name):
    class Result:
        stdout = ""
    monkeypatch.setattr(runtime_workspace.subprocess, "run", lambda args, **kwargs: Result())
    runtime_workspace.cleanup_container(name, "123-1")


def test_cleanup_rejects_unknown_container_name():
    with pytest.raises(ValueError, match="Unknown temporary container"):
        runtime_workspace.cleanup_container("staging-other-123-1", "123-1")
