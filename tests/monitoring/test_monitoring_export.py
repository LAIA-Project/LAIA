"""Verify the labelled-predictions export that feeds DVC, using no project models."""
import csv
import gzip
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
FLIGHT = {"FL_DATE": "2023-01-01", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": "7",
          "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800}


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
    live = record(store, "live-1", mode="live", source_request_id="evaluator-uuid-1",
                  flight_identities=[FLIGHT, {**FLIGHT, "OP_CARRIER_FL_NUM": "8"}])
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
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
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
    assert meta["sha256"] == hashlib.sha256(output.read_bytes()).hexdigest() and meta["compressed"] is False
    assert json.loads((tmp_path / "round.csv.meta.json").read_text()) == meta


def test_export_keeps_the_evaluator_request_id_row_position_and_flight_number(store, tmp_path):
    export_labelled(store, tmp_path / "ids.csv", as_of=AS_OF, modes=("live",))
    first, second = read(tmp_path / "ids.csv")
    assert (first["source_request_id"], first["row_index"], first["OP_CARRIER_FL_NUM"]) == (
        "evaluator-uuid-1", "0", "7")
    assert (second["source_request_id"], second["row_index"]) == ("", "1")
    assert second["request_id"] == "live-2" and second["OP_CARRIER_FL_NUM"] == ""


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


def test_day_export_waits_for_late_labels_and_never_overlaps_other_days(store, tmp_path):
    with pytest.raises(ValueError, match="may still be arriving.*2023-01-02T12:00:00.000000Z"):
        export_labelled(store, tmp_path / "early.csv", day="2023-01-01", as_of="2023-01-02T11:59:59Z")
    assert not (tmp_path / "early.csv").exists() and not (tmp_path / "early.csv.meta.json").exists()
    done = export_labelled(store, tmp_path / "d1.csv", day="2023-01-01", as_of="2023-01-04T00:00:00Z")
    assert done["rows"] == 3 and done["day"] == "2023-01-01"      # includes the label that arrived on Jan 4
    assert done["start"] == "2023-01-01T00:00:00.000000Z" and done["end"] == "2023-01-02T00:00:00.000000Z"
    # A later run for the same day gives the same rows; the next day has none of them.
    again = export_labelled(store, tmp_path / "d1b.csv", day="2023-01-01", as_of="2023-01-09T00:00:00Z")
    assert read(tmp_path / "d1.csv") == read(tmp_path / "d1b.csv") and again["rows"] == 3
    assert export_labelled(store, tmp_path / "d2.csv", day="2023-01-02", as_of="2023-01-09T00:00:00Z")["rows"] == 0
    with pytest.raises(ValueError, match="replaces"):
        export_labelled(store, tmp_path / "bad.csv", day="2023-01-01", start=TIME, as_of="2023-01-09T00:00:00Z")


def test_gzip_output_is_readable_and_byte_identical_between_runs(store, tmp_path):
    first = export_labelled(store, tmp_path / "a.csv.gz", as_of=AS_OF)
    second = export_labelled(store, tmp_path / "b.csv.gz", as_of=AS_OF)
    assert (tmp_path / "a.csv.gz").read_bytes() == (tmp_path / "b.csv.gz").read_bytes()
    assert first["compressed"] is True and first == second
    assert first["sha256"] == hashlib.sha256((tmp_path / "a.csv.gz").read_bytes()).hexdigest()
    plain = export_labelled(store, tmp_path / "a.csv", as_of=AS_OF)
    assert read(tmp_path / "a.csv.gz") == read(tmp_path / "a.csv") and plain["rows"] == 2


def test_command_line_exports_one_day_from_a_database_copy(store, tmp_path, capsys):
    output = tmp_path / "cli.csv.gz"
    assert main(["export-labelled", "--db", str(store.path), "--output", str(output),
                 "--day", "2023-01-01", "--as-of", "2023-01-04T00:00:00Z"]) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == 3
    assert len(read(output)) == 3
    assert main(["export-labelled", "--db", str(store.path), "--output", str(tmp_path / "soon.csv"),
                 "--day", "2023-01-01", "--as-of", "2023-01-02T00:00:00Z"]) != 0
    assert main(["export-labelled", "--db", str(tmp_path / "missing.db"), "--output", str(tmp_path / "x.csv")]) != 0
