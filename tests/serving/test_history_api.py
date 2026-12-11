"""Synthetic model-bound historical lookup, isolation and HTTP failure policy."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import sqlite3

import pytest

from laia_flights.checkpoint import canonical, digest
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.features import fingerprint, load_config
from laia_flights.features.historical_rates import Flight
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring.history_ingestion import HistoryIngestor, resolve_history_departure
from laia_flights.monitoring.identity import extract_flight_identity, flight_key
from laia_flights.monitoring.store import MonitoringStore, utc_timestamp
from laia_flights.serving.api import create_app
from laia_flights.serving.history import HistoryServing
from laia_flights.training.compact_data import _history_feature_config
from laia_flights.training.history_store import _timezone_hashes
from scripts.training.history_seed import _publish


def row(number=1):
    return dict(FL_DATE="2023-03-02", OP_UNIQUE_CARRIER="AA", OP_CARRIER_FL_NUM=str(number),
                ORIGIN="JFK", DEST="LAX", CRS_DEP_TIME=800, CRS_ARR_TIME=1050,
                CRS_ELAPSED_TIME=350, DISTANCE=2475)


class RecordingPredictor:
    def __init__(self):
        self.config = _history_feature_config(load_config())
        self.config["max_batch_size"] = 2
        self.config_hash = fingerprint(self.config)
        self.seen = []
        self.batch_sizes = []

    def predict(self, records):
        self.seen.extend(deepcopy(records))
        self.batch_sizes.append(len(records))
        return ["severe_delay" if "HISTORY_P_ON_TIME" in record else "on_time" for record in records]


@pytest.fixture
def serving(tmp_path):
    predictor = RecordingPredictor()
    zones = AirportTimezones("a" * 64, {"JFK": "America/New_York", "LAX": "America/Los_Angeles"})
    identity = dict(airport_source_sha256=zones.sha256,
                    airport_mapping_sha256=digest(zones.zones),
                    timezone_data_sha256=digest(_timezone_hashes(zones)))
    binding = dict(model_sha256="b" * 64, model_configuration_sha256=digest(predictor.config),
                   history_identity=identity,
                   natural_history_features=dict(sigma_time=60, sigma_duration=20, m=10))
    clock = [datetime(2023, 3, 2, 10, tzinfo=timezone.utc)]
    stores = {}
    for mode in ("live", "sandbox"):
        temporary = HistoryEventStore(tmp_path / f"temporary-{mode}.db", namespace=mode)
        _publish(temporary, tmp_path / f"{mode}.db", dict(
            version=1, kind="activated_seed", namespace=mode, availability_policy="seed_activation",
            activated_at=utc_timestamp(clock[0] - timedelta(days=1)), seed_sha256="c" * 64,
            model=binding, source=dict(identity=identity)))
        stores[mode] = HistoryEventStore(tmp_path / f"{mode}.db", namespace=mode)
    history = HistoryServing(stores, zones, model_binding=binding,
                             seed_sha256={mode: "c" * 64 for mode in stores})
    monitor = MonitoringStore(tmp_path / "monitor.db")
    ingestor = HistoryIngestor(monitor, stores, zones)
    client = create_app(predictor, history=history, history_ingestor=ingestor,
                        monitor=monitor, model_version="synthetic", clock=lambda: clock[0]).test_client()
    return predictor, history, clock, monitor, client


def record(history, raw, at, *, mode="live", label="severe_delay"):
    identity = extract_flight_identity(raw, required=True)
    scheduled = resolve_history_departure(identity, raw, history.timezones)
    return history.stores[mode].record(
        identity, Flight(flight_key(identity), identity["ORIGIN"], identity["DEST"], scheduled,
                         raw["CRS_ELAPSED_TIME"]),
        label, at, event_id=f"{mode}:{flight_key(identity)}", provenance="synthetic")


def test_order_ties_self_exclusion_isolation_and_live_callback_evolution(serving):
    predictor, history, clock, monitor, client = serving
    target = row()
    other = row(2)
    record(history, target, clock[0] - timedelta(seconds=1))
    record(history, other, clock[0])
    record(history, row(4), clock[0] + timedelta(hours=1))
    response = client.post("/classify", json=dict(mode="live", request_id="first",
                                                 instances=[target, other, target]))
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time", "severe_delay", "on_time"]}
    assert ["HISTORY_P_ON_TIME" in item for item in predictor.seen] == [False, True, False]
    assert predictor.batch_sizes == [2, 1]
    assert all("OP_CARRIER_FL_NUM" not in item for item in predictor.seen)
    assert client.post("/classify", json=dict(mode="sandbox", instances=[target])).json == {
        "classifications": ["on_time"]}
    clock[0] += timedelta(microseconds=1)
    assert client.post("/classify", json=dict(mode="live", instances=[target])).json == {
        "classifications": ["severe_delay"]}
    future = row(3)
    assert client.post("/classify", json=dict(mode="live", request_id="callback",
                                             instances=[future])).status_code == 200
    clock[0] += timedelta(seconds=1)
    result = client.post("/labels", json=dict(mode="live", request_id="callback",
                                              labels=["moderate_delay"], outcomes=[{}]))
    assert result.status_code == 200 and result.json["inserted"] == 1
    assert monitor.history_outbox_status() == {"pending": 0, "blocked": 0, "applied": 1}
    clock[0] += timedelta(microseconds=1)
    assert client.post("/classify", json=dict(mode="live", instances=[target])).status_code == 200
    assert "HISTORY_P_ON_TIME" in predictor.seen[-1]
    assert client.get("/health").json["history_ready"] is True


@pytest.mark.parametrize("change", ["identity", "mode", "schedule", "departure", "spoof", "alias"])
def test_invalid_context_rejects_whole_batch_without_inference(serving, change):
    predictor, _, clock, _, client = serving
    invalid, mode = row(), "live"
    if change == "identity":
        invalid.pop("OP_CARRIER_FL_NUM")
    elif change == "mode":
        mode = []
    elif change == "schedule":
        invalid["ORIGIN"] = "ZZZ"
    elif change == "departure":
        clock[0] = datetime(2023, 3, 2, 13, tzinfo=timezone.utc)
    elif change == "spoof":
        invalid["HISTORY_P_ON_TIME"] = 0.9
    else:
        invalid["FlightDate"] = invalid["FL_DATE"]
    response = client.post("/classify", json=dict(mode=mode, instances=[row(9), invalid]))
    assert response.status_code == 400
    assert response.json["error"] == "invalid_history_context"
    assert predictor.seen == []


def test_missing_or_changed_state_fails_closed_at_readiness_and_lookup(serving):
    predictor, history, _, _, client = serving
    store = history.stores["live"]
    with sqlite3.connect(store.path) as db:
        value = json.loads(db.execute("SELECT metadata FROM history_seed_metadata").fetchone()[0])
        value["model"]["model_configuration_sha256"] = "0" * 64
        db.execute("UPDATE history_seed_metadata SET metadata=?, sha256=?", (canonical(value), digest(value)))
    assert client.get("/health").status_code == 503
    response = client.post("/classify", json=dict(mode="live", instances=[row()]))
    assert response.status_code == 503 and response.json["error"] == "history_unavailable"
    assert predictor.seen == []
    assert client.post("/classify", json=dict(mode="sandbox", instances=[row()])).status_code == 200
    store.path.rename(store.path.with_suffix(".missing"))
    assert client.get("/health").status_code == 503
    assert not store.path.exists()
    assert client.post("/classify", json=dict(mode="live", instances=[row()])).status_code == 503
    assert not store.path.exists()
    with sqlite3.connect(history.stores["sandbox"].path) as db:
        db.execute("UPDATE history_seed_metadata SET metadata=?, sha256=?", (canonical([]), digest([])))
    assert client.post("/classify", json=dict(mode="sandbox", instances=[row()])).status_code == 503
    assert len(predictor.seen) == 1


def test_startup_binding_and_public_schema(serving):
    predictor, history, clock, _, client = serving
    with pytest.raises(ValueError, match="explicit historical serving"):
        create_app(predictor)
    wrong = deepcopy(predictor.config)
    wrong["max_batch_size"] += 1
    with pytest.raises(ValueError, match="incompatible"):
        history.check_ready(wrong, clock[0])
    changed = deepcopy(history.model_binding)
    changed["natural_history_features"]["m"] += 1
    with pytest.raises(ValueError, match="incompatible"):
        HistoryServing(history.stores, history.timezones, model_binding=changed,
                       seed_sha256=history.seed_sha256).check_ready(predictor.config, clock[0])
    document = client.get("/openapi.json").json
    schema = document["components"]["schemas"]["ModelInput"]
    assert not {
        "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY",
    } & set(schema["properties"])
    assert not any(name.startswith("HISTORY_") and name not in {
        "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY",
    } for name in schema["properties"])
    assert "OP_CARRIER_FL_NUM" in schema["properties"]
    request = document["paths"]["/classify"]["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert request["required"] == ["instances", "mode"]
    alias = row()
    alias["FlightDate"] = alias.pop("FL_DATE")
    assert client.post("/classify", json=dict(mode="live", instances=[alias])).status_code == 200


@pytest.mark.parametrize("table", ["history", "receipts"])
def test_missing_required_table_is_not_ready(serving, table):
    predictor, history, _, _, client = serving
    with sqlite3.connect(history.stores["live"].path) as db:
        db.execute(f"DROP TABLE {table}")
    assert client.get("/health").status_code == 503
    response = client.post("/classify", json=dict(mode="live", instances=[row()]))
    assert response.status_code == 503 and response.json["error"] == "history_unavailable"
    assert predictor.seen == []
