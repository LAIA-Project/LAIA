import csv
from datetime import date, datetime, timezone
import hashlib
import json
import sqlite3

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.monitoring.store import MonitoringStore
from laia_operational.api import create_app
from laia_operational.serving import build_request_features
from scripts.deployment.operational_seed import SeededOperationalStore, install_seed_cutoff_guard, require_unseeded_store
from scripts.deployment.operational_wsgi import install_request_defaults
from scripts.training.operational_q4 import evaluate_q4
from scripts.training.operational_seed import build_seed
from scripts.training.q4_history_seed import export_seed


REPORT = "a" * 64


@pytest.fixture
def seed_data(tmp_path):
    zones_bytes = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    zones_path = tmp_path / "zones.csv"
    zones_path.write_bytes(zones_bytes)
    zones = load_airport_timezones(zones_path, expected_sha256=hashlib.sha256(zones_bytes).hexdigest())
    config = load_config()
    fields = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline",
              "Origin", "Dest", "CRSDepTime", "CRSArrTime", "CRSElapsedTime", "Distance",
              "Cancelled", "Diverted", "ArrDelay", "DepDelay", "ActualElapsedTime", "ArrTime"]
    source = tmp_path / "source.csv"
    with source.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for day, number, delay in (("2023-09-28", 1, 70), ("2023-09-29", 2, 20),
                                   ("2023-09-30", 3, 0), ("2023-10-01", 4, 70)):
            writer.writerow(dict(FlightDate=day, Reporting_Airline="AA",
                                 Flight_Number_Reporting_Airline=number, Origin="JFK", Dest="LAX",
                                 CRSDepTime=800, CRSArrTime=1100, CRSElapsedTime=180, Distance=1000,
                                 Cancelled=0, Diverted=0, ArrDelay=delay, DepDelay=0,
                                 ActualElapsedTime=120, ArrTime=700))
    path = tmp_path / "seed.sqlite"
    evidence = build_seed([source], path, config, zones, as_of=date(2023, 10, 1),
                          trusted_report_sha256=REPORT, max_source_rows=10)
    return config, zones, source, path, evidence


def test_seed_uses_only_available_development_outcomes(seed_data):
    _, _, _, path, evidence = seed_data
    counts = evidence["metadata"]["counts"]
    assert counts["seeded"] == 2
    assert counts["outside_available_window"] == 1
    assert counts["outside_development_or_cutoff"] == 1
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT flight_date FROM events ORDER BY flight_date").fetchall() == [
            ("2023-09-28",), ("2023-09-29",)]


def test_seed_supplies_priors_without_creating_monitoring_events(seed_data, tmp_path):
    config, zones, _, path, evidence = seed_data
    monitor = MonitoringStore(tmp_path / "monitor.sqlite")
    store = SeededOperationalStore(
        monitor, config=config, timezones=zones, seed=path, expected_sha256=evidence["sha256"],
        trusted_report_sha256=REPORT, activated_at=datetime(2023, 10, 1, tzinfo=timezone.utc),
    )
    flight = {"FL_DATE": "2023-10-01", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 5,
              "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
              "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}
    now = datetime(2023, 10, 1, 0, 0, 1, tzinfo=timezone.utc)
    features, _ = build_request_features([flight], "live", now, config, zones, store, max_history_rows=10)
    assert features[0]["prior_route_severe_delay"] == pytest.approx(0.5)
    sandbox, _ = build_request_features([flight], "sandbox", now, config, zones, store, max_history_rows=10)
    assert sandbox[0]["prior_route_severe_delay"] is None
    with monitor._connection() as db:
        assert db.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM labels").fetchone()[0] == 0
    with pytest.raises(ValueError, match="row limit"):
        build_request_features([flight], "live", now, config, zones, store, max_history_rows=1)

    class Predictor:
        def predict(self, rows):
            return ["on_time"] * len(rows)

    app = create_app(Predictor(), config, zones, store, model_version="test",
                     expected_features=list(features[0]), max_history_rows=10, clock=lambda: now)
    install_request_defaults(app)
    install_seed_cutoff_guard(app, store.seed_cutoff, config)
    response = app.test_client().post("/classify", json={"instances": [flight, {**flight, "FL_DATE": "2023-09-29"}]})
    assert response.status_code == 400
    alias = {**flight, "FlightDate": "2023-09-29"}
    del alias["FL_DATE"]
    assert app.test_client().post("/classify", json={"instances": [alias]}).status_code == 400


def test_seed_checks_identity_and_cannot_replace_existing_activation(seed_data, tmp_path):
    config, zones, _, path, evidence = seed_data
    monitor = MonitoringStore(tmp_path / "monitor.sqlite")
    with pytest.raises(ValueError, match="checksum"):
        SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                               expected_sha256="b" * 64, trusted_report_sha256=REPORT)
    with pytest.raises(ValueError, match="candidate"):
        SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                               expected_sha256=evidence["sha256"], trusted_report_sha256="b" * 64)
    with pytest.raises(ValueError, match="before its cutoff"):
        SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                               expected_sha256=evidence["sha256"], trusted_report_sha256=REPORT,
                               activated_at=datetime(2023, 9, 30, 23, 59, tzinfo=timezone.utc))
    store = SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                                   expected_sha256=evidence["sha256"], trusted_report_sha256=REPORT,
                                   activated_at=datetime(2023, 10, 1, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="activation time"):
        SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                               expected_sha256=evidence["sha256"], trusted_report_sha256=REPORT,
                               activated_at=datetime(2023, 10, 1, 0, 1, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="requires its configured history seed"):
        require_unseeded_store(monitor)
    with path.open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        store.received_history("live", date(2023, 10, 1),
                               datetime(2023, 10, 1, 0, 0, 1, tzinfo=timezone.utc), max_rows=10)
    with pytest.raises(ValueError, match="checksum"):
        SeededOperationalStore(monitor, config=config, timezones=zones, seed=path,
                               expected_sha256=evidence["sha256"], trusted_report_sha256=REPORT)


def test_synthetic_q4_uses_verified_seed(seed_data, tmp_path):
    config, zones, source, seed, evidence = seed_data
    with source.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    q4_paths = []
    archives = {}
    for day in ("2023-10-01", "2023-11-01", "2023-12-01"):
        path = tmp_path / f"{day}.csv"
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerow({**rows[-1], "FlightDate": day})
        q4_paths.append(path)
        archives[day[:7]] = {"filename": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"version": 1, "archives": archives}))
    manifest_sha = hashlib.sha256(manifest.read_bytes()).hexdigest()

    class Predictor:
        def __init__(self):
            self.rows = []

        def predict(self, rows):
            self.rows.extend(rows)
            return ["on_time"] * len(rows)

    from laia_operational.monitoring import OperationalMonitoringStore
    empty = OperationalMonitoringStore(MonitoringStore(tmp_path / "empty.sqlite"), config=config, timezones=zones)
    instance = {"FL_DATE": "2023-10-01", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 4,
                "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}
    features, _ = build_request_features([instance], "live", datetime(2023, 10, 1, tzinfo=timezone.utc),
                                         config, zones, empty, max_history_rows=10)
    predictor = Predictor()
    result = evaluate_q4(
        q4_paths, tmp_path / "evaluation", predictor, config, zones,
        {"model_sha256": "synthetic", "logical_features": list(features[0])},
        max_source_rows=10, max_history_rows=10, allow_partial=True, trusted_report_sha256=REPORT,
        seed=seed, seed_sha256=evidence["sha256"], data_manifest=manifest, data_manifest_sha256=manifest_sha,
    )
    assert predictor.rows[0]["prior_route_severe_delay"] == pytest.approx(0.5)
    assert result["history_seed_sha256"] == evidence["sha256"]
    assert result["scores"]["count"] == 3
    assert result["trusted_data_manifest"]["manifest_sha256"] == manifest_sha


def test_seed_builder_refuses_overwrite_and_unbounded_source(seed_data, tmp_path):
    config, zones, source, path, _ = seed_data
    with pytest.raises(ValueError, match="new path"):
        build_seed([source], path, config, zones, as_of=date(2023, 10, 1),
                   trusted_report_sha256=REPORT, max_source_rows=10)
    with pytest.raises(ValueError, match="row limit"):
        build_seed([source], tmp_path / "other.sqlite", config, zones, as_of=date(2023, 10, 1),
                   trusted_report_sha256=REPORT, max_source_rows=1)
    with source.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    with source.open("a", newline="") as stream:
        csv.DictWriter(stream, fieldnames=rows[0].keys()).writerow(rows[0])
    with pytest.raises(ValueError, match="Duplicate historical flight"):
        build_seed([source], tmp_path / "duplicates.sqlite", config, zones, as_of=date(2023, 10, 1),
                   trusted_report_sha256=REPORT, max_source_rows=10)


def test_q4_seed_uses_only_callbacks_available_before_january(seed_data, tmp_path):
    config, zones, source, _, _ = seed_data
    with source.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    q4 = tmp_path / "december.csv"
    with q4.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        for number, day in enumerate(("2023-12-01", "2023-12-02", "2023-12-28",
                                      "2023-12-30", "2023-12-31"), 1):
            writer.writerow({**rows[0], "FlightDate": day, "Flight_Number_Reporting_Airline": number})

    class Predictor:
        def predict(self, rows):
            return ["on_time"] * len(rows)

    from laia_operational.monitoring import OperationalMonitoringStore
    empty = OperationalMonitoringStore(MonitoringStore(tmp_path / "empty.sqlite"), config=config, timezones=zones)
    instance = {"FL_DATE": "2023-12-28", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
                "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
                "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}
    features, _ = build_request_features(
        [instance], "live", datetime(2023, 12, 28, tzinfo=timezone.utc), config, zones, empty, max_history_rows=10)
    candidate = {"model_sha256": "synthetic", "logical_features": list(features[0]),
                 "airport_timezone_sha256": zones.sha256}
    output = tmp_path / "evaluation"
    result = evaluate_q4([q4], output, Predictor(), config, zones, candidate,
                         max_source_rows=10, max_history_rows=10, allow_partial=True,
                         trusted_report_sha256=REPORT)
    report, database, seed = output / "report.json", output / "monitor.sqlite", tmp_path / "january.sqlite"
    assert result["monitor_sha256"] == hashlib.sha256(database.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="identity mismatch"):
        export_seed(database, report, seed, config, candidate, REPORT, max_rows=10)
    result["scope"] = "q4_inference_only"
    report.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="row limit"):
        export_seed(database, report, seed, config, candidate, REPORT, max_rows=1)
    evidence = export_seed(database, report, seed, config, candidate, REPORT, max_rows=10)
    assert evidence["metadata"]["counts"]["seeded"] == 3
    with sqlite3.connect(seed) as db:
        assert db.execute("SELECT flight_date FROM events ORDER BY flight_date").fetchall() == [
            ("2023-12-02",), ("2023-12-28",), ("2023-12-30",)]
    store = SeededOperationalStore(
        MonitoringStore(tmp_path / "january-monitor.sqlite"), config=config, timezones=zones,
        seed=seed, expected_sha256=evidence["sha256"], trusted_report_sha256=REPORT,
        activated_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
    received = store.received_history("live", date(2024, 1, 1),
                                      datetime(2024, 1, 1, 0, 0, 1, tzinfo=timezone.utc), max_rows=10)
    assert len(received) == 3
    with sqlite3.connect(database) as db:
        db.execute("""UPDATE labels SET available_at='2024-01-01T00:00:00.000000Z'
                      WHERE prediction_id IN (
                        SELECT prediction_id FROM predictions
                        WHERE json_extract(features, '$.FL_DATE')='2023-12-30')""")
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    result["monitor_sha256"] = hashlib.sha256(database.read_bytes()).hexdigest()
    report.write_text(json.dumps(result))
    boundary = export_seed(database, report, tmp_path / "boundary.sqlite", config, candidate, REPORT, max_rows=10)
    assert boundary["metadata"]["counts"]["seeded"] == 2
    database.write_bytes(database.read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="identity mismatch"):
        export_seed(database, report, tmp_path / "other.sqlite", config, candidate, REPORT, max_rows=10)
