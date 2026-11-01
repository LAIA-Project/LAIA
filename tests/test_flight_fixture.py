import joblib

from scripts.train_flight_fixture import train_fixture
from scripts.smoke_api import SAMPLES, CLASSES
from laia_flights.api import create_app


def test_fixture_predictor_passes_smoke_samples(tmp_path):
    predictor = joblib.load(train_fixture(tmp_path / "model.pkl"))
    response = create_app(predictor).test_client().post("/classify", json={"instances": list(SAMPLES)})
    assert response.status_code == 200
    assert len(response.json["classifications"]) == len(SAMPLES)
    assert set(response.json["classifications"]) <= set(CLASSES)
