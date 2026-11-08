import joblib

from scripts.fixtures.train_flight_fixture import train_fixture
from scripts.deployment.smoke_api import SAMPLES, CLASSES
from laia_flights.serving.api import create_app


def test_fixture_predictor_passes_smoke_samples(tmp_path):
    predictor = joblib.load(train_fixture(tmp_path / "model.pkl"))
    response = create_app(predictor).test_client().post("/classify", json={"instances": list(SAMPLES)})
    assert response.status_code == 200
    assert len(response.json["classifications"]) == len(SAMPLES)
    assert set(response.json["classifications"]) <= set(CLASSES)


def test_full_feature_predictor_accepts_scheduled_arrival_smoke_inputs():
    from laia_flights.features import load_config
    from laia_flights.training.configuration import configurations, fit_research, load_experiment_config
    from tests.models.test_research_experiments import data

    rows, labels = data.__wrapped__()
    config = load_experiment_config('configs/training/baseline_delivery.json')
    spec = next(configurations(config, load_config()))
    predictor = fit_research(rows[:216], labels[:216], spec)
    response = create_app(predictor).test_client().post('/classify', json={'instances': list(SAMPLES)})
    assert response.status_code == 200
    assert len(response.json['classifications']) == len(SAMPLES)
