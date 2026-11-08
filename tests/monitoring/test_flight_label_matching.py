"""Real outcomes join a complete flight identity, never a convenient row guess."""
import csv
import io
import json
import sys

import pytest

from laia_flights.monitoring.store import MonitoringStore, utc_timestamp
from scripts.monitoring.monitoring import main


PREDICTED_AT = "2023-03-02T08:00:00Z"
AVAILABLE_AT = "2023-03-02T16:00:00Z"
LATER = "2023-03-03T00:00:00Z"
FLIGHT = {"FL_DATE": "2023-03-02", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": "7",
          "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 900}


def add_prediction(store, request_id="request", *, identity=FLIGHT, count=1,
                   model_version="model-v1", occurred_at=PREDICTED_AT):
    source = identity or FLIGHT
    features = {key: value for key, value in source.items() if key != "OP_CARRIER_FL_NUM"}
    features.update(CRS_ELAPSED_TIME=350, DISTANCE=2475)
    return store.record_request(
        request_id=request_id, occurred_at=occurred_at, model_version=model_version,
        config_sha256="config-v1", status_code=200, latency_ms=5,
        records=[features] * count, classifications=["on_time"] * count,
        flight_identities=[identity] * count)


def outcome(identity=FLIGHT, classification="severe_delay", available_at=AVAILABLE_AT):
    return {"flight_identity": dict(identity), "classification": classification,
            "available_at": available_at}


def truth_by_id(store):
    return {row["prediction_id"]: row["label"] for row in store.snapshot(as_of=LATER)["predictions"]}


@pytest.mark.parametrize("difference", [
    {"FL_DATE": "2023-03-03"}, {"OP_UNIQUE_CARRIER": "DL"},
    {"OP_CARRIER_FL_NUM": "8"}, {"ORIGIN": "EWR"}, {"DEST": "SFO"},
    {"CRS_DEP_TIME": 1000},
])
def test_every_flight_identity_component_prevents_cross_linking(tmp_path, difference):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, "target")
    add_prediction(store, "different", identity={**FLIGHT, **difference})
    assert store.import_flight_labels([outcome()]) == {
        "matched_flights": 1, "unmatched_flights": 0, "matched_predictions": 1,
        "inserted": 1, "duplicates": 0}
    assert truth_by_id(store) == {"target:0": "severe_delay", "different:0": None}


def test_one_flight_outcome_labels_all_prior_predictions_without_picking_first(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, "batch", count=2)
    add_prediction(store, "repeat")
    add_prediction(store, "challenger", model_version="model-v2")
    expected = {"matched_flights": 1, "unmatched_flights": 0, "matched_predictions": 4,
                "inserted": 4, "duplicates": 0}
    assert store.import_flight_labels([outcome(), outcome()]) == expected
    assert set(truth_by_id(store).values()) == {"severe_delay"}
    assert store.import_flight_labels([outcome()]) == {
        **expected, "inserted": 0, "duplicates": 4}


def test_optional_model_filter_retains_other_models_as_pending(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, "v1")
    add_prediction(store, "v2", model_version="model-v2")
    result = store.import_flight_labels([outcome()], model_version="model-v2")
    assert result["matched_predictions"] == result["inserted"] == 1
    assert truth_by_id(store) == {"v1:0": None, "v2:0": "severe_delay"}
    assert store.import_flight_labels([outcome()], model_version="unknown-model")["unmatched_flights"] == 1
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome()], model_version="unknown-model", require_all_matched=True)


def test_a_prediction_made_after_answer_release_is_not_retroactively_labeled(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, "before")
    add_prediction(store, "after", occurred_at="2023-03-02T18:00:00Z")
    assert store.import_flight_labels([outcome()])["matched_predictions"] == 1
    assert truth_by_id(store) == {"before:0": "severe_delay", "after:0": None}
    assert all(row["label"] is None for row in store.snapshot(as_of=PREDICTED_AT)["predictions"])


def test_no_eligible_prior_prediction_is_unmatched_not_a_time_nearest_guess(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, occurred_at="2023-03-02T18:00:00Z")
    assert store.import_flight_labels([outcome()]) == {
        "matched_flights": 0, "unmatched_flights": 1, "matched_predictions": 0,
        "inserted": 0, "duplicates": 0}
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome()], require_all_matched=True)
    assert truth_by_id(store) == {"request:0": None}


def test_incomplete_identity_rejects_the_whole_import(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    invalid = outcome({key: value for key, value in FLIGHT.items() if key != "CRS_DEP_TIME"})
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome(), invalid])
    assert truth_by_id(store) == {"request:0": None}


def test_never_predicted_flight_is_reported_without_blocking_known_flights(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    unknown = outcome({**FLIGHT, "OP_CARRIER_FL_NUM": "999"})
    assert store.import_flight_labels([outcome(), unknown]) == {
        "matched_flights": 1, "unmatched_flights": 1, "matched_predictions": 1,
        "inserted": 1, "duplicates": 0}
    assert truth_by_id(store) == {"request:0": "severe_delay"}


def test_strict_mode_rejects_the_whole_import_on_an_unmatched_flight(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    unknown = outcome({**FLIGHT, "OP_CARRIER_FL_NUM": "999"})
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome(), unknown], require_all_matched=True)
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome()], require_all_matched="yes")
    assert truth_by_id(store) == {"request:0": None}


def test_republished_truth_with_later_availability_is_a_duplicate(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, "first")
    assert store.import_flight_labels([outcome()])["inserted"] == 1
    # The flight is predicted again after the first release; a cumulative
    # release republishes the same truth with a later publication time.
    add_prediction(store, "again", occurred_at="2023-03-02T20:00:00Z")
    assert store.import_flight_labels([outcome(available_at=LATER)]) == {
        "matched_flights": 1, "unmatched_flights": 0, "matched_predictions": 2,
        "inserted": 1, "duplicates": 1}
    rows = {row["prediction_id"]: row for row in store.snapshot(as_of=LATER)["predictions"]}
    # The first recorded availability is retained, never moved later or earlier.
    assert rows["first:0"]["label_available_at"] == utc_timestamp(AVAILABLE_AT)
    assert rows["again:0"]["label_available_at"] == utc_timestamp(LATER)
    assert store.import_flight_labels([outcome()])["duplicates"] == 1


@pytest.mark.parametrize("conflicting", [
    outcome(classification="moderate_delay", available_at=LATER),
    outcome(available_at="2023-03-02T12:00:00Z"),
])
def test_changed_or_backdated_truth_for_a_labeled_flight_is_rejected(tmp_path, conflicting):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    store.import_flight_labels([outcome()])
    with pytest.raises(ValueError):
        store.import_flight_labels([conflicting])
    row = store.snapshot(as_of=LATER)["predictions"][0]
    assert (row["label"], row["label_available_at"]) == ("severe_delay", utc_timestamp(AVAILABLE_AT))


@pytest.mark.parametrize("conflicting", [
    outcome(classification="moderate_delay"),
    outcome(available_at="2023-03-02T17:00:00Z"),
])
def test_two_conflicting_answers_for_one_flight_do_not_silently_win(tmp_path, conflicting):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome(), conflicting])
    assert truth_by_id(store) == {"request:0": None}


def test_conflict_with_existing_truth_rolls_back_other_flights_in_batch(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    other = {**FLIGHT, "OP_CARRIER_FL_NUM": "8"}
    add_prediction(store, "new")
    add_prediction(store, "already-labeled", identity=other)
    store.import_labels([{"prediction_id": "already-labeled:0", "classification": "moderate_delay",
                          "available_at": AVAILABLE_AT}])
    with pytest.raises(ValueError):
        store.import_flight_labels([outcome(), outcome(other)])
    assert truth_by_id(store) == {"new:0": None, "already-labeled:0": "moderate_delay"}


def test_legacy_records_need_no_invented_flight_number_and_keep_id_import(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store, identity=None)
    row = store.snapshot(as_of=LATER)["predictions"][0]
    assert row["flight_identity"] is None and row["flight_key"] is None
    assert store.import_flight_labels([outcome()])["unmatched_flights"] == 1
    assert truth_by_id(store) == {"request:0": None}
    assert store.import_labels([{"prediction_id": "request:0", "classification": "severe_delay",
                                 "available_at": AVAILABLE_AT}]) == {"inserted": 1, "duplicates": 0}


def test_ship_export_import_preserves_flight_identity_separately_from_features(tmp_path):
    producer = MonitoringStore(tmp_path / "producer.sqlite3")
    central = MonitoringStore(tmp_path / "central.sqlite3")
    add_prediction(producer, "with-identity", count=2)
    add_prediction(producer, "legacy", identity=None)
    events = producer.export_requests()
    assert events[0]["flight_identities"] == [FLIGHT, FLIGHT]
    assert "flight_identities" not in events[1]
    assert "OP_CARRIER_FL_NUM" not in events[0]["records"][0]
    assert central.import_requests(events) == {"inserted": 2, "duplicates": 0}
    assert central.import_requests(events) == {"inserted": 0, "duplicates": 2}
    assert central.import_flight_labels([outcome()])["inserted"] == 2
    data = central.snapshot(as_of=LATER)["predictions"]
    assert [row["flight_identity"] for row in data if row["request_id"] == "with-identity"] == [FLIGHT, FLIGHT]
    assert truth_by_id(central)["legacy:0"] is None


def test_same_request_cannot_be_retried_with_changed_flight_identity(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    add_prediction(store)
    with pytest.raises(ValueError):
        add_prediction(store, identity={**FLIGHT, "OP_CARRIER_FL_NUM": "8"})
    assert store.snapshot(as_of=LATER)["predictions"][0]["flight_identity"] == FLIGHT


def test_identity_cannot_disagree_with_the_recorded_model_inputs(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    values = {key: value for key, value in FLIGHT.items() if key != "OP_CARRIER_FL_NUM"}
    with pytest.raises(ValueError):
        store.record_request(request_id="request", occurred_at=PREDICTED_AT,
                             model_version="v1", config_sha256="config", status_code=200,
                             latency_ms=1, records=[values], classifications=["on_time"],
                             flight_identities=[{**FLIGHT, "ORIGIN": "EWR"}])
    assert store.snapshot(as_of=LATER)["requests"] == []


def test_cli_imports_bts_csv_with_normalized_flight_number_and_raw_delay(tmp_path, capsys):
    path = tmp_path / "events.sqlite3"
    store = MonitoringStore(path)
    add_prediction(store)
    incoming = tmp_path / "released.csv"
    row = {"FlightDate": "2023-03-02", "Reporting_Airline": "AA",
           "Flight_Number_Reporting_Airline": "0007", "Origin": "JFK", "Dest": "LAX",
           "CRSDepTime": "0900", "ArrDelay": "60", "Cancelled": "0", "Diverted": "0"}
    with incoming.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    command = ["labels", "--db", str(path), "--input", str(incoming),
               "--match-flight", "--available-at", AVAILABLE_AT]
    assert main(command) == 0
    assert json.loads(capsys.readouterr().out) == {
        "matched_flights": 1, "unmatched_flights": 0, "matched_predictions": 1,
        "inserted": 1, "duplicates": 0, "ineligible_rows": 0}
    assert truth_by_id(store) == {"request:0": "severe_delay"}
    assert main(command) == 0
    assert json.loads(capsys.readouterr().out)["duplicates"] == 1


def test_cli_jsonl_can_match_without_an_internal_prediction_id(tmp_path, capsys):
    path = tmp_path / "events.sqlite3"
    store = MonitoringStore(path)
    add_prediction(store, "one")
    add_prediction(store, "two", model_version="model-v2")
    incoming = tmp_path / "released.jsonl"
    incoming.write_text(json.dumps({**FLIGHT, "classification": "moderate_delay",
                                    "available_at": AVAILABLE_AT}) + "\n", encoding="utf-8")
    assert main(["labels", "--db", str(path), "--input", str(incoming),
                 "--match-flight", "--model-version", "model-v2"]) == 0
    assert json.loads(capsys.readouterr().out)["matched_predictions"] == 1
    assert truth_by_id(store) == {"one:0": None, "two:0": "moderate_delay"}


def test_bad_cli_row_rejects_all_rows_without_partial_label_updates(tmp_path, capsys):
    path = tmp_path / "events.sqlite3"
    store = MonitoringStore(path)
    add_prediction(store)
    incoming = tmp_path / "released.jsonl"
    valid = {**FLIGHT, "classification": "severe_delay", "available_at": AVAILABLE_AT}
    incoming.write_text(json.dumps(valid) + "\n" + json.dumps({**valid, "ARR_DELAY": 0}) + "\n",
                        encoding="utf-8")
    assert main(["labels", "--db", str(path), "--input", str(incoming), "--match-flight"]) == 2
    assert truth_by_id(store) == {"request:0": None}
    assert not capsys.readouterr().out


@pytest.mark.parametrize("input_format", ["csv", "jsonl"])
def test_flight_labels_can_be_piped_without_writing_into_read_only_container_root(tmp_path, monkeypatch,
                                                                                capsys, input_format):
    path = tmp_path / "events.sqlite3"
    store = MonitoringStore(path)
    add_prediction(store)
    raw = {**FLIGHT, "classification": "severe_delay"}
    if input_format == "csv":
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=list(raw))
        writer.writeheader()
        writer.writerow(raw)
        payload = text.getvalue()
    else:
        payload = json.dumps(raw) + "\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO("\ufeff" + payload))
    assert main(["labels", "--db", str(path), "--input", "-", "--input-format", input_format,
                 "--match-flight", "--available-at", AVAILABLE_AT]) == 0
    assert json.loads(capsys.readouterr().out)["inserted"] == 1
    assert truth_by_id(store) == {"request:0": "severe_delay"}


def test_cli_imports_a_raw_release_with_unpredicted_cancelled_and_diverted_flights(tmp_path, capsys):
    path = tmp_path / "events.sqlite3"
    store = MonitoringStore(path)
    add_prediction(store)
    incoming = tmp_path / "raw-month.csv"
    columns = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin",
               "Dest", "CRSDepTime", "ArrDelay", "Cancelled", "Diverted"]
    rows = [
        ["2023-03-02", "AA", "7", "JFK", "LAX", "0900", "60.00", "0.00", "0.00"],   # predicted
        ["2023-03-02", "DL", "100", "ATL", "ORD", "1200", "-3.00", "0.00", "0.00"],  # never predicted
        ["2023-03-02", "UA", "200", "EWR", "SFO", "0700", "", "1.00", "0.00"],      # cancelled
        ["2023-03-02", "WN", "300", "DAL", "HOU", "0800", "", "0.00", "1.00"],      # diverted
    ]
    with incoming.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)
    command = ["labels", "--db", str(path), "--input", str(incoming),
               "--match-flight", "--available-at", AVAILABLE_AT]
    assert main([*command, "--require-all-matched"]) == 2
    assert not capsys.readouterr().out
    assert truth_by_id(store) == {"request:0": None}
    assert main(command) == 0
    assert json.loads(capsys.readouterr().out) == {
        "matched_flights": 1, "unmatched_flights": 1, "matched_predictions": 1,
        "inserted": 1, "duplicates": 0, "ineligible_rows": 2}
    assert truth_by_id(store) == {"request:0": "severe_delay"}


def test_cli_rejects_strict_flag_without_flight_matching(tmp_path):
    path = tmp_path / "events.sqlite3"
    MonitoringStore(path)
    incoming = tmp_path / "labels.jsonl"
    incoming.write_text("", encoding="utf-8")
    assert main(["labels", "--db", str(path), "--input", str(incoming), "--require-all-matched"]) == 2
