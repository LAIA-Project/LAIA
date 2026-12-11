import csv
import hashlib
import json
import subprocess

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.monitoring.store import MonitoringStore
from laia_operational.monitoring import OperationalMonitoringStore
from laia_operational.serving import build_request_features
from scripts.training.operational_q4 import evaluate_q4, verify_data_manifest, verify_dvc


class Predictor:
    def __init__(self):
        self.batches = []

    def predict(self, rows):
        self.batches.append(rows)
        return ["on_time"] * len(rows)


def test_synthetic_q4_is_chronological_inference_only_and_preserves_natural_labels(tmp_path):
    zones_bytes = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    zones_path = tmp_path / "zones.csv"
    zones_path.write_bytes(zones_bytes)
    zones = load_airport_timezones(zones_path, expected_sha256=hashlib.sha256(zones_bytes).hexdigest())
    config = load_config()
    fields = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline",
              "Origin", "Dest", "CRSDepTime", "CRSArrTime", "CRSElapsedTime", "Distance",
              "Cancelled", "Diverted", "ArrDelay", "DepDelay", "ActualElapsedTime", "ArrTime"]
    source = tmp_path / "synthetic.csv"
    with source.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for day in ("2023-10-03", "2023-10-01"):
            for number, delay in enumerate((0, 20, 70), start=1):
                writer.writerow(dict(FlightDate=day, Reporting_Airline="AA",
                                     Flight_Number_Reporting_Airline=number, Origin="JFK", Dest="LAX",
                                     CRSDepTime=800, CRSArrTime=1100, CRSElapsedTime=180, Distance=1000,
                                     Cancelled=0, Diverted=0, ArrDelay=delay, DepDelay=0,
                                     ActualElapsedTime=120, ArrTime=700))
    empty = OperationalMonitoringStore(MonitoringStore(tmp_path / "empty.sqlite"),
                                       config=config, timezones=zones)
    from datetime import datetime, timezone
    inputs = {"FL_DATE": "2023-10-01", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
              "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
              "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}
    features, _ = build_request_features([inputs], "live", datetime.now(timezone.utc), config, zones, empty,
                                         max_history_rows=10)
    predictor = Predictor()
    result = evaluate_q4([source], tmp_path / "out", predictor, config, zones,
                         {"model_sha256": "synthetic", "logical_features": list(features[0])},
                         max_source_rows=10, max_history_rows=10, allow_partial=True)
    assert result["scores"]["count"] == 6 and result["scores"]["accuracy"] == pytest.approx(1 / 3)
    assert result["scores"]["classes"]["severe_delay"]["support"] == 2
    assert result["counts"]["indexed_history"] == 6
    assert predictor.batches[0][0]["prior_route_severe_delay"] is None
    assert predictor.batches[1][0]["prior_route_severe_delay"] == pytest.approx(1 / 3)
    assert json.loads((tmp_path / "out" / "report.json").read_text())["scope"] == "synthetic_partial_inference_only"


def test_dvc_target_must_be_clean_and_contain_requested_archives(tmp_path, monkeypatch):
    pointer = tmp_path / "q4.dvc"
    pointer.write_text("outs: []\n")
    target = tmp_path / "q4"
    target.mkdir()
    archive = target / "data.zip"
    archive.write_bytes(b"synthetic")

    def run(command, **kwargs):
        output = "3.67.1\n" if command[-1] == "--version" else "{}"
        return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    evidence = verify_dvc(pointer, [archive])
    assert evidence["dvc_version"] == "3.67.1"
    with pytest.raises(ValueError, match="target directory"):
        verify_dvc(pointer, [tmp_path / "other.zip"])
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: subprocess.CompletedProcess(
        command, 1, stdout="", stderr="",
    ))
    with pytest.raises(ValueError, match="differs"):
        verify_dvc(pointer, [archive])


def test_direct_data_provenance_requires_independently_verified_manifest_and_all_archives(tmp_path):
    paths = []
    archives = {}
    for month in ("2023-10", "2023-11", "2023-12"):
        path = tmp_path / f"{month}.zip"
        path.write_bytes(month.encode())
        paths.append(path)
        archives[month] = {"filename": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"version": 1, "archives": archives}))
    trusted = hashlib.sha256(manifest.read_bytes()).hexdigest()
    evidence = verify_data_manifest(manifest, trusted, paths)
    assert evidence["manifest_sha256"] == trusted
    with pytest.raises(ValueError, match="manifest checksum"):
        verify_data_manifest(manifest, "0" * 64, paths)
    with pytest.raises(ValueError, match="archives differ"):
        verify_data_manifest(manifest, trusted, paths[:2])
    paths[0].write_bytes(b"tampered")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_data_manifest(manifest, trusted, paths)


def test_direct_data_manifest_rejects_duplicate_keys_and_path_traversal(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"version":1,"version":1,"archives":{}}')
    with pytest.raises(ValueError, match="Duplicate"):
        verify_data_manifest(manifest, hashlib.sha256(manifest.read_bytes()).hexdigest(), [])
    entries = {month: {"filename": f"{month}.zip", "sha256": "a" * 64}
               for month in ("2023-10", "2023-11", "2023-12")}
    entries["2023-10"]["filename"] = "../outside.zip"
    manifest.write_text(json.dumps({"version": 1, "archives": entries}))
    with pytest.raises(ValueError, match="archive identity"):
        verify_data_manifest(manifest, hashlib.sha256(manifest.read_bytes()).hexdigest(), [])
