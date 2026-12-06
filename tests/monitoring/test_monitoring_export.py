"""Verify the labelled-predictions export that feeds DVC, using no project models."""
import csv
import hashlib
import json

import pytest

from laia_flights.monitoring.store import MonitoringStore
from scripts.monitoring.monitoring import export_labelled, main


TIME = "2023-01-01T12:00:00Z"
LATER = "2023-01-02T12:00:00Z"
AS_OF = "2023-01-03T00:00:00Z"
ROW = {"FL_DATE": "2023-01-01", "OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK",
       "DEST": "LAX", "CRS_DEP_TIME": 800, "CRS_ELAPSED_TIME": 350, "DISTANCE": 2475}


def record(store, identity, **changes):
    values = dict(request_id=identity, occurred_at=TIME, model_version="model-v1",
                  config_sha256="config-sha", status_code=200, latency_ms=2.5,
                  records=[ROW, ROW], classifications=["on_time", "severe_delay"])
    values.update(changes)
    return store.record_request(**values)


def label(identity, classification, available_at=LATER):
    return dict(prediction_id=identity, classification=classification, available_at=available_at)


@pytest.fixture
def store(tmp_path):
    store = MonitoringStore(tmp_path / "ledger.sqlite3")
    live = record(store, "live-1", mode="live")
    sandbox = record(store, "sandbox-1", mode="sandbox")
    fallback = record(store, "live-2", mode="live", occurred_at="2023-01-01T13:00:00Z",
                      fallback=[True, False])
    late = record(store, "live-3", mode="live", occurred_at="2023-01-01T14:00:00Z")
    store.import_labels([label(live[0], "on_time"),                      # exported
                         label(sandbox[0], "on_time"),                   # sandbox is excluded by default
                         label(fallback[0], "on_time"),                  # fallback row is excluded
                         label(fallback[1], "severe_delay"),             # exported
                         label(late[0], "moderate_delay", "2023-01-04T00:00:00Z")])  # not yet available at AS_OF
    return store


def read(path):
    with open(path, encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_export_keeps_only_labelled_live_rows_known_at_as_of(store, tmp_path):
    output = tmp_path / "round.csv"
    meta = export_labelled(store, output, as_of=AS_OF)
    rows = read(output)
    assert [(row["request_id"], row["predicted_class"], row["label"]) for row in rows] == [
        ("live-1", "on_time", "on_time"), ("live-2", "severe_delay", "severe_delay")]
    assert {row["mode"] for row in rows} == {"live"}
    assert rows[0]["OP_UNIQUE_CARRIER"] == "AA" and rows[0]["ORIGIN"] == "JFK"
    assert meta["rows"] == 2 and meta["requests"] == 2 and meta["modes"] == ["live", "manual"]
    assert meta["csv_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert json.loads((tmp_path / "round.csv.meta.json").read_text()) == meta


def test_export_can_include_sandbox_and_respects_the_window(store, tmp_path):
    both = export_labelled(store, tmp_path / "all.csv", as_of=AS_OF, modes=("live", "manual", "sandbox"))
    assert both["rows"] == 3
    early = export_labelled(store, tmp_path / "early.csv", as_of=AS_OF,
                            start=TIME, end="2023-01-01T13:00:00Z")
    assert early["rows"] == 1 and early["end"] == "2023-01-01T13:00:00.000000Z"


def test_export_is_deterministic_and_never_overwrites(store, tmp_path):
    first = export_labelled(store, tmp_path / "a.csv", as_of=AS_OF)
    second = export_labelled(store, tmp_path / "b.csv", as_of=AS_OF)
    assert (tmp_path / "a.csv").read_bytes() == (tmp_path / "b.csv").read_bytes()
    assert first == second
    with pytest.raises(ValueError, match="already exists"):
        export_labelled(store, tmp_path / "a.csv", as_of=AS_OF)


def test_export_requires_timezone_aware_times(store, tmp_path):
    with pytest.raises(ValueError):
        export_labelled(store, tmp_path / "bad.csv", as_of="2023-01-03T00:00:00")


def test_command_line_exports_from_a_database_copy(store, tmp_path, capsys):
    output = tmp_path / "cli.csv"
    assert main(["export-labelled", "--db", str(store.path), "--output", str(output), "--as-of", AS_OF]) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == 2
    assert len(read(output)) == 2
    assert main(["export-labelled", "--db", str(tmp_path / "missing.db"), "--output", str(tmp_path / "x.csv")]) != 0
