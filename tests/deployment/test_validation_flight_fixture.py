import joblib
import pytest

from laia_flights.serving.api import create_app
from scripts.deployment.smoke_api import SAMPLES
from scripts.deployment.operational_wsgi import create_application
from scripts.fixtures.validation_flight_fixture import create_fixture
from scripts.fixtures.validation_operational_fixture import create_fixture as create_operational_fixture


def test_synthetic_fixture_serves_predictions_without_fitting(tmp_path):
    model = create_fixture(tmp_path / "fixture.joblib")
    predictor = joblib.load(model)
    assert not hasattr(predictor.estimator, "fit")
    response = create_app(predictor).test_client().post(
        "/classify", json={"instances": SAMPLES[:2], "mode": "sandbox"},
    )
    assert response.status_code == 200
    assert response.json == {"classifications": ["on_time", "on_time"]}
    with pytest.raises(ValueError, match="new path"):
        create_fixture(model)


def test_synthetic_operational_fixture_serves_without_fitting(tmp_path, monkeypatch):
    candidate = tmp_path / "candidate"
    digest = create_operational_fixture(candidate)
    for name, value in {
        "LAIA_CANDIDATE_DIR": str(candidate), "LAIA_TRUSTED_REPORT_SHA256": digest,
        "LAIA_AIRPORT_TIMEZONES": str(candidate / "airport_timezones.csv"),
        "LAIA_MONITOR_DB": str(tmp_path / "monitor.sqlite"), "LAIA_MAX_HISTORY_ROWS": "100",
    }.items():
        monkeypatch.setenv(name, value)
    predictor = joblib.load(candidate / "cascade.joblib")
    assert not hasattr(predictor, "fit")
    client = create_application().test_client()
    response = client.post("/classify", json={
        "request_id": "synthetic", "mode": "live",
        "instances": [{"FL_DATE": "2024-01-08", "ORIGIN": "JFK", "DEST": "LAX"}],
    })
    assert response.status_code == 200 and response.json["classifications"] == ["on_time"]
    with pytest.raises(ValueError, match="new path"):
        create_operational_fixture(candidate)
