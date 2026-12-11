import hashlib
from datetime import datetime, timedelta, timezone
from time import perf_counter

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.monitoring.store import MonitoringStore
from laia_flights.training.hierarchical_research import ResearchExample
from laia_operational.api import create_app
from laia_operational.monitoring import OperationalMonitoringStore
from laia_operational.serving import build_request_features
from laia_operational.training import train_and_validate


def test_synthetic_cascade_serves_thousand_raw_requests(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    config = load_config()
    store = OperationalMonitoringStore(MonitoringStore(tmp_path / "monitor.sqlite"), config=config, timezones=zones)
    receipt = datetime(2026, 12, 10, tzinfo=timezone.utc)

    def row(day, number):
        return {"FL_DATE": day, "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": number,
                "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800, "CRS_ARR_TIME": 1100,
                "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000 + number}

    partitions = []
    for month in (1, 2, 3, 4):
        day = f"2022-{month:02d}-01"
        features, _ = build_request_features([row(day, i) for i in range(1, 10)], "live", receipt,
                                             config, zones, store, max_history_rows=10)
        at = datetime(2022, month, 1, 13, tzinfo=timezone.utc)
        labels = ("on_time", "moderate_delay", "severe_delay")
        partitions.append([
            ResearchExample(f"{month}-{i}", at, at + timedelta(hours=5), labels[i % 3], item)
            for i, item in enumerate(features)
        ])
    predictor, _ = train_and_validate(
        partitions, threads=1, lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3, "thread_count": 1},
    )
    app = create_app(predictor, config, zones, store, model_version="synthetic",
                     expected_features=list(partitions[0][0].features), max_history_rows=10)
    instances = [row("2023-01-09", i) for i in range(1, 1001)]
    instances[0]["DISTANCE"] = None
    instances[1]["ORIGIN"] = "ZZZ"
    started = perf_counter()
    response = app.test_client().post("/classify", json={
        "request_id": "batch", "mode": "live", "instances": instances,
    })
    elapsed = perf_counter() - started
    assert response.status_code == 200 and len(response.json["classifications"]) == 1000
    assert elapsed < 30
