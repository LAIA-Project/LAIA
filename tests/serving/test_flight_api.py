"""Exercise the flight contract with complete predictors trained in this test run.

Offline/API parity, strict validation and serialization are checked independently
of historical pickles, network services and the separate Iris deployment.
"""
import joblib
import pytest

from laia_flights.serving.api import create_app
from laia_flights.features import load_config, with_profile
from laia_flights.models.predictor import fit_baseline


@pytest.fixture(scope='module')
def fitted():
    """Build a deterministic three-class fixture without using project datasets."""
    config = load_config()
    rows = [dict(FL_DATE='2022-01-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK',
                 DEST='LAX', CRS_DEP_TIME=h, CRS_ARR_TIME=1050, CRS_ELAPSED_TIME=350, DISTANCE=d)
            for h, d in [(800,100),(1200,1000),(2200,2500)] * 4]
    labels = ['on_time','moderate_delay','severe_delay'] * 4
    return fit_baseline(rows, labels, config), rows


def test_actual_pipeline_serialization_api_and_batch_parity(tmp_path, fitted):
    # Reordering and duplicates reveal positional mistakes that a one-row smoke
    # request would miss. Reload only the trusted fixture created immediately here.
    predictor, rows = fitted
    path = tmp_path / 'fresh-predictor.joblib'
    joblib.dump(predictor, path)
    restored = joblib.load(path)  # only our own newly trained fixture
    client = create_app(restored).test_client()
    batch = [rows[i] for i in (2,0,1,2)]
    response = client.post('/classify', json={'instances':batch})
    assert response.status_code == 200
    assert response.json == {'classifications':list(predictor.predict(batch))}
    singles = [client.post('/classify',json={'instances':[r]}).json['classifications'][0] for r in batch]
    assert response.json['classifications'] == singles
    assert client.get('/health').status_code == 200
    assert client.post('/classify',json={'instances':batch[::-1]}).json['classifications'] == singles[::-1]


def test_unknown_categories_have_stable_predictions(fitted):
    predictor, rows = fitted
    unknown = dict(rows[0], OP_UNIQUE_CARRIER='ZZ', ORIGIN='ZZZ', DEST='YYY')
    assert predictor.predict([unknown])[0] in predictor.config['classes']
    assert predictor.predict([unknown])[0] == predictor.predict([rows[1],unknown])[1]
    probabilities = predictor.predict_proba([unknown])[0]
    assert probabilities.sum() == pytest.approx(1)


def test_api_config_change_requires_retraining(fitted):
    # The same estimator cannot be reinterpreted with another encoding profile.
    predictor, _ = fitted
    with pytest.raises(ValueError, match='mismatch'):
        create_app(predictor, with_profile(predictor.config, 'numeric'))


@pytest.mark.parametrize('payload', [[], {}, {'instances': {}}, {'instances': None}])
def test_bad_requests_are_structured_errors(payload):
    response = create_app().test_client().post('/classify', json=payload)
    assert response.status_code == 400
    assert response.is_json


def test_validation_precedes_model_availability(fitted):
    predictor, rows = fitted
    client = create_app().test_client()
    assert client.post('/classify',json={'instances':[rows[0]]}).status_code == 503
    invalid = dict(rows[0], DISTANCE='100')
    response = client.post('/classify',json={'instances':[invalid]})
    assert response.status_code == 200
    assert response.json == {'classifications': ['on_time']}
    assert client.get('/health').status_code == 503


def test_limits_malformed_and_content_type(fitted):
    import json

    predictor, rows = fitted
    client = create_app(predictor).test_client()
    assert client.post('/classify',data='{',content_type='application/json').status_code == 400
    assert client.post('/classify',data='{}',content_type='text/plain').status_code == 415
    instances = rows * 125
    payload = json.dumps({'instances': instances}).encode()
    body = payload + b' ' * (8 * 1024 * 1024 - len(payload))
    response = client.post('/classify', data=body, content_type='application/json')
    assert response.status_code == 200
    assert response.json['classifications'] == list(predictor.predict(rows)) * 125
    assert client.post('/classify', json={'instances': [rows[0]] * 2001}).status_code == 400
    assert client.post('/classify', data=body + b' ', content_type='application/json').status_code == 413


def test_validation_only_uses_configured_raw_inputs(fitted):
    predictor, rows = fitted
    config = with_profile(predictor.config, 'cyclical_with_arrival')
    client = create_app(config=config).test_client()
    response = client.post('/classify',json={'instances':[{k: v for k, v in rows[0].items() if k != 'CRS_ARR_TIME'}]})
    assert response.status_code == 200
    assert response.json == {'classifications': ['on_time']}


def test_openapi_is_derived_from_active_config(fitted):
    from laia_flights.serving.contract import openapi_document
    predictor, _ = fitted
    document = create_app(predictor).test_client().get('/openapi.json').json
    assert document == openapi_document(predictor.config)
    envelope = document['paths']['/classify']['post']['requestBody']['content']['application/json']['schema']
    assert envelope['required'] == ['instances']
    assert envelope['properties']['instances']['maxItems'] == 2000
    assert document['components']['schemas']['ModelInput']['properties']['CRS_ARR_TIME']['type'] == 'integer'
    assert '/labels' in document['paths']


def test_openapi_aliases_and_validation_match(fitted):
    predictor, rows = fitted
    client = create_app(predictor).test_client()
    row = dict(rows[0])
    row['FlightDate'] = row.pop('FL_DATE')
    assert client.post('/classify',json={'instances':[row]}).status_code == 200
    row['FL_DATE'] = row['FlightDate']
    assert client.post('/classify',json={'instances':[row]}).json == {'classifications': ['on_time']}


@pytest.mark.parametrize('model', ['dummy', 'logistic'])
def test_training_command_saves_complete_predictor_and_protects_test(tmp_path, model):
    # Cover the CLI's shared training/export function without opening real test
    # outcomes. The deliberately invalid held-out label must remain unconsumed.
    import csv
    from scripts.training.train_flights import train
    path = tmp_path / 'fixture.csv'
    base = dict(FL_DATE='2022-01-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK',
                DEST='LAX', CRS_DEP_TIME=800, CRS_ARR_TIME=1050, CRS_ELAPSED_TIME=350, DISTANCE=2400,
                ARR_DELAY=0, CANCELLED=0, DIVERTED=0)
    rows = [dict(base, FL_DATE=day, ARR_DELAY=delay)
            for day in ('2022-01-01','2023-01-01') for delay in (0,30,90)]
    rows.append(dict(base, FL_DATE='2023-12-31', ARR_DELAY='protected'))
    with path.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=base.keys())
        writer.writeheader(); writer.writerows(rows)
    report = train([path], tmp_path / 'run', load_config(), model=model)
    assert report['test_evaluated'] is False
    assert report['counts']['protected_test_rows'] == 1
    assert report['input_sha256'][str(path)]
    predictor = joblib.load(tmp_path / 'run/predictor.joblib')
    import json
    assert report['configuration'] == predictor.config
    assert report['config_sha256'] == predictor.config_hash
    assert predictor.config == json.loads((tmp_path / 'run/feature_config.json').read_text())
    if model == 'logistic':
        assert predictor.config['experiment']['numeric_scaling'] == 'robust'
    assert create_app(predictor).test_client().post('/classify',json={
        'instances':[{k:v for k,v in base.items() if k not in ('ARR_DELAY','CANCELLED','DIVERTED')}]
    }).status_code == 200
