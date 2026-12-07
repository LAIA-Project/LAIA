"""Static checks of the daily evaluator-round export job that runs on VM3."""
from pathlib import Path
import shutil
import subprocess

import pytest

from scripts.monitoring.monitoring import LABEL_WAIT

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy/monitoring/export-rounds.sh"
CRON = ROOT / "deploy/monitoring/cron/laia-rounds-export"


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_script_parses():
    # A relative path keeps this working with Git Bash on Windows as well as on Linux.
    result = subprocess.run(["bash", "-n", SCRIPT.relative_to(ROOT).as_posix()], capture_output=True, cwd=ROOT)
    assert result.returncode == 0, result.stderr


def test_script_is_fail_closed_isolated_and_cleans_up():
    text = SCRIPT.read_text()
    assert "set -euo pipefail" in text and "flock -n 9" in text
    assert text.count("--network none") == 2 and "--privileged" not in text and " -p " not in text
    assert "--day " in text and "export-labelled" in text and "--user 10001:10001" in text
    assert "trap 'rm -rf \"$WORK\"' EXIT" in text and "MIN_FREE_MB" in text
    # The marker file is moved into place last, so a half-finished export is retried.
    assert text.index('mv "$OUT_DIR/.$name.meta.json.part"') < text.index('mv "$OUT_DIR/.$name.part"')
    # The script never touches Git, DVC or the network: versioning stays a reviewed manual step.
    assert "git " not in text and "dvc " not in text and "scp" not in text and "curl" not in text


def test_cron_runs_daily_as_root_after_the_label_wait():
    lines = [line for line in CRON.read_text().splitlines() if line and not line.startswith("#")]
    job = next(line for line in lines if "export-rounds.sh" in line).split()
    minute, hour, day, month, weekday, user = job[:6]
    assert (day, month, weekday, user) == ("*", "*", "*", "root")
    assert job[6] == "/opt/laia/monitoring/current/deploy/monitoring/export-rounds.sh"
    # Yesterday ends at 00:00 UTC; the export refuses until LABEL_WAIT later.
    assert int(hour) * 60 + int(minute) >= LABEL_WAIT.total_seconds() / 60
