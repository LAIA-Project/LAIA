"""Flight identity is retained for label joins, independently of model inputs."""
from copy import deepcopy
from datetime import datetime, timezone

import pytest

from laia_flights.serving.api import create_app
from laia_flights.features import fingerprint, load_config
from laia_flights.monitoring.store import MonitoringStore


PREDICTION_TIME = datetime(2023, 3, 2, 10, tzinfo=timezone.utc)
AS_OF = "2023-03-03T00:00:00Z"
ROW = {"FL_DATE": "2023-03-02", "OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK",
       "DEST": "LAX", "CRS_DEP_TIME": 800, "CRS_ARR_TIME": 1050, "CRS_ELAPSED_TIME": 350, "DISTANCE": 2475}
IDENTITY = {key: ROW[key] for key in ("FL_DATE", "OP_UNIQUE_CARRIER", "ORIGIN", "DEST", "CRS_DEP_TIME")}
IDENTITY["OP_CARRIER_FL_NUM"] = "123"


class CapturingPredictor:
    def __init__(self, config=None):
        self.config = deepcopy(config if config is not None else load_config())
        self.config_hash = fingerprint(self.config)
        self.calls = []

    def predict(self, records):
        self.calls.append(deepcopy(records))
        return ["on_time"] * len(records)


def client_for(store, predictor):
    return create_app(predictor, monitor=store, model_version="model-with-identity",
                      clock=lambda: PREDICTION_TIME).test_client()


def test_identity_is_persisted_without_changing_model_features_or_response(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    before_hash = predictor.config_hash
    row = dict(ROW, OP_CARRIER_FL_NUM=123, ARR_DELAY=150, password="must-not-be-retained")
    response = client_for(store, predictor).post("/classify", json={"instances": [row]})
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time"]}
    assert response.headers["X-Request-ID"]
    assert predictor.calls == [[ROW]]
    assert predictor.config_hash == before_hash == fingerprint(predictor.config)
    prediction = MonitoringStore(store.path).snapshot(as_of=AS_OF)["predictions"][0]
    assert prediction["flight_identity"] == IDENTITY
    assert prediction["features"] == ROW
    assert "OP_CARRIER_FL_NUM" not in prediction["features"]
    assert "ARR_DELAY" not in prediction["flight_identity"]
    assert "password" not in prediction["flight_identity"]


def test_original_bts_aliases_retain_the_same_canonical_identity(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    row = {"FlightDate": ROW["FL_DATE"], "Reporting_Airline": "AA",
           "Flight_Number_Reporting_Airline": "00123", "Origin": "JFK", "Dest": "LAX",
           "CRSDepTime": 800, "CRSArrTime": 1050, "CRSElapsedTime": 350, "Distance": 2475}
    response = client_for(store, predictor).post("/classify", json={"instances": [row]})
    assert response.status_code == 200
    assert predictor.calls == [[ROW]]
    assert store.snapshot(as_of=AS_OF)["predictions"][0]["flight_identity"] == IDENTITY


def test_flight_number_stays_optional_for_existing_clients(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    response = client_for(store, predictor).post("/classify", json={"instances": [ROW]})
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time"]}
    assert predictor.calls == [[ROW]]
    assert store.snapshot(as_of=AS_OF)["predictions"][0]["flight_identity"] is None


def test_mixed_batch_keeps_optional_identity_aligned_to_its_original_row(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    rows = [ROW, dict(ROW, OP_CARRIER_FL_NUM=123)]
    response = client_for(store, predictor).post("/classify", json={"instances": rows})
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time", "on_time"]}
    assert predictor.calls == [[ROW, ROW]]
    predictions = store.snapshot(as_of=AS_OF)["predictions"]
    assert [p["flight_identity"] for p in predictions] == [None, IDENTITY]
    assert [p["prediction_id"] for p in predictions] == [
        response.headers["X-Request-ID"] + ":0", response.headers["X-Request-ID"] + ":1"]


@pytest.mark.parametrize("value", [True, False, None, "", 0, -1, 1.5, "12X", "  12", "must-not-echo"])
def test_invalid_optional_identity_is_recorded_as_unknown_without_changing_the_outcome(tmp_path, value):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    rows = [dict(ROW, OP_CARRIER_FL_NUM=123), dict(ROW, OP_CARRIER_FL_NUM=value)]
    monitored = client_for(store, predictor).post("/classify", json={"instances": rows})
    unmonitored = create_app(CapturingPredictor()).test_client().post("/classify", json={"instances": rows})
    assert monitored.status_code == unmonitored.status_code == 200
    assert monitored.json == unmonitored.json == {"classifications": ["on_time", "on_time"]}
    assert predictor.calls == [[ROW, ROW]]
    predictions = store.snapshot(as_of=AS_OF)["predictions"]
    assert [p["flight_identity"] for p in predictions] == [IDENTITY, None]
    assert [p["flight_key"] is None for p in predictions] == [False, True]
    assert "must-not-echo" not in monitored.get_data(as_text=True)


def test_duplicate_identity_aliases_are_not_silently_selected(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    row = dict(ROW, OP_CARRIER_FL_NUM=123, Flight_Number_Reporting_Airline=123)
    response = client_for(store, predictor).post("/classify", json={"instances": [row]})
    assert response.status_code == 200
    assert predictor.calls == [[ROW]]
    # Neither alias is guessed: the prediction is kept without an identity.
    assert store.snapshot(as_of=AS_OF)["predictions"][0]["flight_identity"] is None


def test_same_flight_keeps_each_prediction_and_batch_row_distinct(tmp_path):
    store = MonitoringStore(tmp_path / "events.sqlite3")
    predictor = CapturingPredictor()
    client = client_for(store, predictor)
    row = dict(ROW, OP_CARRIER_FL_NUM=123)
    first = client.post("/classify", json={"instances": [row, row]})
    second = client.post("/classify", json={"instances": [row]})
    assert first.status_code == second.status_code == 200
    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]
    predictions = store.snapshot(as_of=AS_OF)["predictions"]
    assert len(predictions) == len({p["prediction_id"] for p in predictions}) == 3
    assert all(p["flight_identity"] == IDENTITY for p in predictions)
    assert len({p["flight_key"] for p in predictions}) == 1


def test_monitoring_disabled_preserves_unused_metadata_behavior():
    predictor = CapturingPredictor()
    row = dict(ROW, OP_CARRIER_FL_NUM="unused-metadata")
    response = create_app(predictor).test_client().post("/classify", json={"instances": [row]})
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time"]}
    assert "X-Request-ID" not in response.headers
    assert predictor.calls == [[ROW]]


def test_strict_extra_field_policy_is_not_bypassed_for_flight_identity(tmp_path):
    config = load_config()
    config["extra_fields"] = "reject"
    predictor = CapturingPredictor(config)
    store = MonitoringStore(tmp_path / "events.sqlite3")
    # Identity metadata is an opt-in side channel under the default ignore
    # policy. It does not weaken an explicitly strict prediction configuration.
    response = client_for(store, predictor).post(
        "/classify", json={"instances": [dict(ROW, OP_CARRIER_FL_NUM=123)]})
    assert response.status_code == 400
    assert any(detail["field"] == "OP_CARRIER_FL_NUM" for detail in response.json["details"])
    assert not predictor.calls
    assert store.snapshot(as_of=AS_OF)["predictions"] == []
