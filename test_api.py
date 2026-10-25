"""Exercise the real demo app using a model freshly trained in temporary storage."""
import importlib.util
import os
from pathlib import Path

import pytest

from scripts.train_fixture_model import train_model

ROOT = Path(__file__).resolve().parent
SAMPLES = ([5.1, 3.5, 1.4, 0.2], [6.0, 2.9, 4.5, 1.5], [6.3, 3.3, 6.0, 2.5])


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    work = tmp_path_factory.mktemp("iris-app")
    train_model(work / "model_data/model.pkl")
    spec = importlib.util.spec_from_file_location("iris_app_under_test", ROOT / "app.py")
    module = importlib.util.module_from_spec(spec)
    previous = Path.cwd()
    try:
        os.chdir(work)
        spec.loader.exec_module(module)
    finally:
        os.chdir(previous)
    module.app.config["TESTING"] = True
    return module.app.test_client()


@pytest.mark.parametrize("features, expected", zip(SAMPLES, (0, 1, 2)))
def test_predict_returns_expected_integer_class(client, features, expected):
    response = client.post("/predict", json={"features": features})
    assert response.status_code == 200
    assert response.is_json
    assert type(response.json["prediction"]) is int
    assert response.json == {"prediction": expected}


def test_batch_preserves_order_and_matches_single_predictions(client):
    features = [SAMPLES[i] for i in (2, 0, 1, 2, 0)]
    expected = [client.post("/predict", json={"features": row}).json["prediction"]
                for row in features]
    response = client.post("/predict_batch", json={"features": features})
    assert response.status_code == 200
    assert response.json == {"predictions": expected}
    assert all(type(value) is int for value in response.json["predictions"])


def test_single_item_batch(client):
    assert client.post("/predict_batch", json={"features": [SAMPLES[0]]}).json == {
        "predictions": [0]}


def test_malformed_json_is_rejected(client):
    assert client.post("/predict", data="{", content_type="application/json").status_code == 400


@pytest.mark.parametrize("endpoint", ("/predict", "/predict_batch"))
def test_prediction_endpoints_require_post(client, endpoint):
    assert client.get(endpoint).status_code == 405
