import hashlib
import importlib.metadata
import json
import platform

import joblib
import pytest

from laia_flights.features import fingerprint, load_config
from laia_flights.training.hierarchical_research import _source_tree_hash
from laia_operational.candidate import load_candidate
from laia_operational.provenance import operational_source_hash
from scripts.training.package_operational_candidate import package
from scripts.deployment.operational_wsgi import create_application


def sha(data):
    return hashlib.sha256(data).hexdigest()


def test_candidate_checks_all_bytes_before_loading(tmp_path, monkeypatch):
    model = b"trusted synthetic model bytes"
    config = load_config()
    encoded = json.dumps(config).encode()
    report = {
        "scope": "local_operational_candidate_not_released",
        "runtime": {"python": platform.python_version(), **{
            name: importlib.metadata.version(name) for name in
            ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")
        }},
        "research_source_sha256": _source_tree_hash(),
        "operational_source_sha256": operational_source_hash(),
        "feature_config_file_sha256": sha(encoded), "feature_config_sha256": fingerprint(config),
        "airport_timezone_sha256": "a" * 64, "model_sha256": sha(model),
    }
    report_bytes = json.dumps(report).encode()
    (tmp_path / "report.json").write_bytes(report_bytes)
    (tmp_path / "feature_config.json").write_bytes(encoded)
    (tmp_path / "cascade.joblib").write_bytes(model)
    calls = []

    class Predictor:
        def predict(self, rows):
            return rows

    def fake_load(stream):
        calls.append(stream.read())
        return Predictor()

    monkeypatch.setattr(joblib, "load", fake_load)
    predictor, loaded_config, _ = load_candidate(tmp_path, trusted_report_sha256=sha(report_bytes))
    assert predictor.predict(["ok"]) == ["ok"] and loaded_config == config
    assert calls == [model]
    (tmp_path / "cascade.joblib").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="checksum"):
        load_candidate(tmp_path, trusted_report_sha256=sha(report_bytes))
    assert calls == [model]
    with pytest.raises(ValueError, match="checksum"):
        load_candidate(tmp_path, trusted_report_sha256="0" * 64)


def test_candidate_package_checks_exact_inputs_and_does_not_overwrite(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    source.mkdir()
    files = {
        "report.json": b'{"scope":"test"}',
        "feature_config.json": b'{"config":"test"}',
        "cascade.joblib": b"model",
    }
    for name, data in files.items():
        (source / name).write_bytes(data)
    zones = tmp_path / "zones.csv"
    zones.write_bytes(b"iata,tz\nJFK,America/New_York\n")
    report = {
        "feature_config_file_sha256": sha(files["feature_config.json"]),
        "model_sha256": sha(files["cascade.joblib"]),
        "airport_timezone_sha256": sha(zones.read_bytes()),
    }
    monkeypatch.setattr("scripts.training.package_operational_candidate.load_candidate",
                        lambda *args, **kwargs: (None, None, report))
    digest = sha(files["report.json"])
    output = tmp_path / "bundle"
    metadata = package(source, output, zones, digest)
    assert (output / "cascade.joblib").read_bytes() == files["cascade.joblib"]
    assert metadata["files_sha256"]["airport_timezones.csv"] == sha(zones.read_bytes())
    with pytest.raises(ValueError, match="new path"):
        package(source, output, zones, digest)
    (source / "cascade.joblib").write_bytes(b"modified")
    with pytest.raises(ValueError, match="checksum"):
        package(source, tmp_path / "bad", zones, digest)
    assert not (tmp_path / "bad").exists()


def test_wsgi_factory_verifies_candidate_before_initializing_monitoring(tmp_path, monkeypatch):
    model = b"trusted model"
    config = load_config()
    encoded = json.dumps(config).encode()
    timezone = b"iata,tz\nJFK,America/New_York\n"
    report = {
        "scope": "local_operational_candidate_not_released",
        "runtime": {"python": platform.python_version(), **{
            name: importlib.metadata.version(name) for name in
            ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")
        }},
        "research_source_sha256": _source_tree_hash(),
        "operational_source_sha256": operational_source_hash(),
        "feature_config_file_sha256": sha(encoded), "feature_config_sha256": fingerprint(config),
        "airport_timezone_sha256": sha(timezone), "model_sha256": sha(model),
        "logical_features": ["synthetic_feature"],
    }
    report_bytes = json.dumps(report).encode()
    for name, contents in (("report.json", report_bytes), ("feature_config.json", encoded),
                           ("cascade.joblib", b"tampered"), ("zones.csv", timezone)):
        (tmp_path / name).write_bytes(contents)
    database = tmp_path / "monitor.sqlite"
    for name, value in {
        "LAIA_CANDIDATE_DIR": str(tmp_path), "LAIA_TRUSTED_REPORT_SHA256": sha(report_bytes),
        "LAIA_AIRPORT_TIMEZONES": str(tmp_path / "zones.csv"), "LAIA_MONITOR_DB": str(database),
        "LAIA_MAX_HISTORY_ROWS": "100",
    }.items():
        monkeypatch.setenv(name, value)

    class Predictor:
        def predict(self, rows):
            return rows

    monkeypatch.setattr(joblib, "load", lambda stream: Predictor())
    with pytest.raises(ValueError, match="checksum"):
        create_application()
    assert not database.exists()
    (tmp_path / "cascade.joblib").write_bytes(model)
    assert create_application().test_client().get("/health").status_code == 200
    assert database.exists()
