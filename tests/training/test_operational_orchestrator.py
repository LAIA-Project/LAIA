import json
import resource
import subprocess

import pytest

from scripts.training.run_operational_local import main


def arguments(tmp_path):
    return [
        "--index", str(tmp_path / "index"), "--evidence", str(tmp_path / "evidence"),
        "--targets", str(tmp_path / "targets"), "--features", str(tmp_path / "features"),
        "--airport-timezones", str(tmp_path / "zones"), "--output", str(tmp_path / "run"),
        "--evidence-sha256", "abc", "--coverage-days", "2023-02-01",
        "--threads", "2", "--max-source-rows-per-day", "100",
        "--max-history-rows", "500", "--memory-gib", "4", "--timeout-seconds", "30",
    ]


def test_orchestrator_runs_replay_before_fit_and_records_address_space(tmp_path, monkeypatch):
    commands = []

    def run(command, *, check, timeout, preexec_fn):
        assert check is True and 0 < timeout <= 30 and callable(preexec_fn)
        commands.append(command)
        output = tmp_path / "run" / ("features" if len(commands) == 1 else "candidate")
        output.mkdir()
        (output / ("input_evidence.json" if len(commands) == 1 else "report.json")).write_text("{}")

    monkeypatch.setattr(subprocess, "run", run)
    main(arguments(tmp_path))
    assert commands[0][2] == "scripts.training.prepare_operational_features"
    assert commands[1][2] == "scripts.training.train_operational_cascade"
    assert commands[1][commands[1].index("--evidence-sha256") + 1] != "abc"
    report = json.loads((tmp_path / "run" / "run.json").read_text())
    assert report["address_space_limit_gib"] == 4
    assert report["timeout_seconds"] == 30


def test_replay_timeout_never_starts_training_or_reports_success(tmp_path, monkeypatch):
    calls = []

    def run(command, *, check, timeout, preexec_fn):
        calls.append(command)
        raise subprocess.TimeoutExpired(command, timeout)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.TimeoutExpired):
        main(arguments(tmp_path))
    assert len(calls) == 1
    assert not (tmp_path / "run" / "run.json").exists()


def test_orchestrator_sets_child_address_space_limit(tmp_path, monkeypatch):
    limits = []
    monkeypatch.setattr(resource, "getrlimit", lambda kind: (resource.RLIM_INFINITY, resource.RLIM_INFINITY))
    monkeypatch.setattr(resource, "setrlimit", lambda kind, values: limits.append((kind, values)))

    def run(command, *, check, timeout, preexec_fn):
        preexec_fn()
        raise subprocess.TimeoutExpired(command, timeout)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.TimeoutExpired):
        main(arguments(tmp_path))
    assert limits == [(resource.RLIMIT_AS, (4 * 1024**3, resource.RLIM_INFINITY))]


def test_rejects_resource_budget_above_authorization(tmp_path):
    args = arguments(tmp_path)
    args[args.index("--memory-gib") + 1] = "49"
    with pytest.raises(SystemExit):
        main(args)
    assert not (tmp_path / "run").exists()
