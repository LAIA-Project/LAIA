"""Configurable Delivery admission, thresholds and exact-winner export."""
from copy import deepcopy
import json

import joblib
import pytest

from laia_flights.features import load_config
from laia_flights.models.registry import MODEL_NAMES
from scripts.training.delivery import delivery_config, export_winner, train_delivery
from tests.fixed_config import bounded_config_dict
from tests.models.test_research_experiments import data
from tests.training.test_chronological_training import inject_population


def fixed_delivery_path(tmp_path):
    path = tmp_path / 'fixed-delivery.json'
    path.write_text(json.dumps(bounded_config_dict()))
    return path


def inject_delivery_population(monkeypatch, population, tmp_path):
    import csv
    from laia_flights import training
    from laia_flights.training.q4 import prepare_population

    inject_population(monkeypatch, population)
    path = tmp_path / 'q4.csv'
    rows, labels = population
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=[*rows[0], 'ARR_DELAY', 'CANCELLED', 'DIVERTED'])
        writer.writeheader()
        for index, (row, label) in enumerate(zip(rows, labels)):
            writer.writerow(dict(row, FL_DATE=f'2023-{10 + index // 3 % 3:02d}-01',
                                 ARR_DELAY={'on_time': 0, 'moderate_delay': 30, 'severe_delay': 90}[label],
                                 CANCELLED=0, DIVERTED=0))
    monkeypatch.setattr(training, 'prepare_population',
                        lambda paths, *args: prepare_population([path], *args))


class Recorder:
    def __init__(self):
        self.winners = []

    def candidate(self, report, lineage):
        return 'e' * 32

    def winner(self, directory, name):
        self.winners.append(directory)
        return dict(run_id='f' * 32, model_name=name, model_version='1')


def test_baseline_delivery_covers_all_encodings_projections_and_five_seeds():
    from laia_flights.training import experiment_plan

    features = load_config()
    config = delivery_config('configs/training/delivery.json', features,
                             feature_selection_policy='configs/training/policies/feature-selection-policy.json')
    assert [model['name'] for model in config['models']] == ['logistic']
    assert config['models'][0]['search'] == {'enabled': True, 'param_grid': {'C': [.1, 1., 10.]}}
    assert set(config['features']['date_encodings']) == {'numeric', 'categorical', 'cyclic', 'cyclic_trend'}
    assert set(config['features']['clock_encodings']) == {'numeric', 'categorical', 'cyclic'}
    assert set(config['features']['numeric_scalers']) == {'standard', 'robust', 'maxabs', 'none'}
    assert 'include_arrival' not in config['features']
    assert config['features']['drop_sources'] == []
    assert {(value['kind'], value['scope'], value.get('components'))
            for value in config['representations']} == {
                ('none', 'numeric', None), ('pca', 'numeric', .95), ('pca', 'all', .95),
                ('lda', 'numeric', 2), ('lda', 'all', 2)}
    assert config['validation']['seeds'] == [42, 43, 44, 45, 46]
    assert config['validation']['classifier_seed'] == config['validation']['final_refit_seed'] == 42
    assert config['selection'] == {'metric': 'macro_f1', 'minimum': {}, 'q4_comparison': {'seed': 42}}
    assert config['export_models'] is True
    candidates, plan = experiment_plan(config, features)
    assert all('CRS_ARR_TIME' in {
        feature['source'] for feature in candidate['configuration']['profiles']['baseline_study']
    } for candidate in candidates)
    assert config['feature_selection']['policy_path'] == 'configs/training/policies/feature-selection-policy.json'
    assert plan['feature_selection_candidates'] == 240
    assert plan['feature_selection_association_tests'] == plan['max_feature_selection_tests'] == 1320256
    assert plan['candidates'] == 480
    assert plan['seed_candidate_runs'] == 2400
    assert plan['fold_fits'] == 12000
    assert plan['inner_fold_fits'] == 486000
    assert plan['final_search_fits_upper_bound'] == 72
    assert plan['refits'] == 1
    assert plan['total_fits_upper_bound'] == plan['max_fits'] == 498073
    assert plan['test_evaluated'] is False


def test_arrival_exclusion_preserves_baseline_workload_and_other_features():
    from laia_flights.training import experiment_plan

    features = load_config()
    config = delivery_config('configs/training/delivery.json', features,
                             feature_selection_policy='configs/training/policies/feature-selection-policy.json')
    config['feature_selection'] = {'enabled': False}
    full, full_plan = experiment_plan(config, features)
    config['features']['drop_sources'] = ['CRS_ARR_TIME']
    reduced, reduced_plan = experiment_plan(config, features)
    assert full_plan == reduced_plan
    for included, excluded in zip(full, reduced):
        assert 'arrival' not in included
        assert '/arrival-' not in included['name']
        assert excluded['configuration']['profiles']['baseline_study'] == [
            feature for feature in included['configuration']['profiles']['baseline_study']
            if feature['source'] != 'CRS_ARR_TIME']


def test_removed_arrival_toggle_is_rejected(tmp_path):
    from jsonschema import ValidationError

    config = json.loads(open('configs/training/delivery.json').read())
    config['features']['include_arrival'] = [True]
    path = tmp_path / 'obsolete.json'
    path.write_text(json.dumps(config))
    with pytest.raises(ValidationError, match='include_arrival'):
        delivery_config(path, load_config(),
                        feature_selection_policy='configs/training/policies/feature-selection-policy.json')


@pytest.mark.parametrize('name', sorted(MODEL_NAMES))
def test_every_family_can_be_selected_and_exported_by_delivery(tmp_path, monkeypatch, name):
    rows, labels = data.__wrapped__()
    inject_delivery_population(monkeypatch, (rows, labels), tmp_path)
    raw = bounded_config_dict()
    raw['models'] = [dict(name=name, parameters={}, search=dict(enabled=False, param_grid={}))]
    raw['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME']
    raw['validation'].update(seed_count=2, base_seed=42, final_refit_seed=19)
    path = tmp_path / 'training.json'
    path.write_text(json.dumps(raw))
    features = load_config()
    config = delivery_config(path, features)
    tracker = Recorder()
    output = tmp_path / 'run'
    result = train_delivery([], output, config, features, tracker, 'synthetic-flight')
    assert result['model'] == name
    assert len(tracker.winners) == 1
    assert result['final_refit_seed'] == 19
    assert result['selection']['minimum'] == {}
    assert (output / 'predictor.joblib').read_bytes() == (output / 'selected/predictor.joblib').read_bytes()
    model = joblib.load(output / 'predictor.joblib')
    assert model.config == json.loads((output / 'feature_config.json').read_text())
    assert len(model.predict(rows[:3])) == 3


@pytest.mark.parametrize('fault', ['no_export', 'no_selection', 'no_minimum', 'no_q4', 'no_budget'])
def test_delivery_preflight_requires_explicit_config_and_bounds(tmp_path, fault):
    raw = bounded_config_dict()
    if fault == 'no_export':
        raw['export_models'] = False
    elif fault == 'no_selection':
        del raw['selection']
    elif fault == 'no_minimum':
        del raw['selection']['minimum']
    elif fault == 'no_q4':
        del raw['selection']['q4_comparison']
    else:
        del raw['resources']['max_fits']
    path = tmp_path / 'training.json'
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        delivery_config(path, load_config())


def test_empty_minima_select_below_example_precision_and_thresholds_reject(tmp_path, monkeypatch):
    from laia_flights import training
    rows, labels = data.__wrapped__()
    inject_delivery_population(monkeypatch, (rows, labels), tmp_path)
    config = delivery_config(fixed_delivery_path(tmp_path), load_config())
    config['validation']['seeds'] = [42]
    original = training.metric_scores

    def below_eighty(metrics):
        return dict(original(metrics), delay_precision=.2)

    monkeypatch.setattr(training, 'metric_scores', below_eighty)
    monkeypatch.setattr('laia_flights.training.q4.metric_scores', below_eighty)
    tracker = Recorder()
    result = train_delivery([], tmp_path / 'allowed', config, load_config(), tracker, 'synthetic-flight')
    assert result['scores']['delay_precision'] == .2
    gated = deepcopy(config)
    gated['selection']['minimum'] = {'delay_precision': .8}
    rejected = Recorder()
    with pytest.raises(ValueError, match='no completed'):
        train_delivery([], tmp_path / 'rejected', gated, load_config(), rejected, 'synthetic-flight')
    assert not rejected.winners
    assert not (tmp_path / 'rejected/predictor.joblib').exists()


def test_export_rejects_missing_registered_winner(tmp_path):
    with pytest.raises(ValueError, match='no completed'):
        export_winner(tmp_path, dict(status='refit_failed'))


def test_delivery_exports_cannot_substitute_config_or_model(tmp_path, monkeypatch):
    rows, labels = data.__wrapped__()
    inject_delivery_population(monkeypatch, (rows, labels), tmp_path)
    config = delivery_config(fixed_delivery_path(tmp_path), load_config())
    config['validation']['seeds'] = [42]
    output = tmp_path / 'run'
    train_delivery([], output, config, load_config(), Recorder(), 'synthetic-flight')
    summary = json.loads((output / 'summary.json').read_text())
    model_path = output / 'selected/predictor.joblib'
    original = model_path.read_bytes()
    model_path.write_bytes(original + b'corrupted')
    with pytest.raises(ValueError, match='identity mismatch'):
        export_winner(output, summary)
    model_path.write_bytes(original)
    config_path = output / 'selected/feature_config.json'
    altered = json.loads(config_path.read_text())
    altered['max_batch_size'] += 1
    config_path.write_text(json.dumps(altered))
    with pytest.raises(ValueError, match='identity mismatch'):
        export_winner(output, summary)


@pytest.mark.parametrize('dropped', [None, 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST',
                                    'CRS_ELAPSED_TIME', 'DISTANCE', 'FL_DATE',
                                    'CRS_DEP_TIME', 'CRS_ARR_TIME'])
def test_delivery_feature_selection_survives_export_packaging_and_serving(tmp_path, monkeypatch, dropped):
    """Every source is included unless the selected JSON explicitly drops it."""
    from laia_flights.features import LEGAL_INPUTS, input_fields
    from laia_flights.serving.api import create_app
    from scripts.deployment.prepare_build_context import prepare_context

    rows, labels = data.__wrapped__()
    inject_delivery_population(monkeypatch, (rows, labels), tmp_path)
    features = load_config()
    config = delivery_config(fixed_delivery_path(tmp_path), features)
    assert config['features']['drop_sources'] == []
    config['features']['drop_sources'] = [] if dropped is None else [dropped]
    config['validation']['seeds'] = [42]
    output = tmp_path / 'run'
    train_delivery([], output, config, features, Recorder(), 'synthetic-flight')
    context = prepare_context(tmp_path / 'context', output / 'predictor.joblib',
                              config_path=output / 'feature_config.json')
    predictor = joblib.load(context / 'model_data/model.pkl')  # fixture trained above
    exported = json.loads((context / 'configs/flight_features.json').read_text())
    expected = LEGAL_INPUTS - ({dropped} if dropped else set())
    assert set(input_fields(exported)) == expected
    assert predictor.config == exported
    client = create_app(predictor, exported).test_client()
    fields = client.get('/openapi.json').json['components']['schemas']['ModelInput']['properties']
    assert set(fields) & LEGAL_INPUTS == expected
    batch = [{key: value for key, value in row.items() if key in expected} for row in rows[:3]]
    response = client.post('/classify', json={'instances': batch})
    assert response.status_code == 200
    assert response.json['classifications'] == list(predictor.predict(batch))
    if 'CRS_ARR_TIME' in expected:
        del batch[0]['CRS_ARR_TIME']
        fallback = client.post('/classify', json={'instances': batch})
        assert fallback.status_code == 200
        assert fallback.json['classifications'] == ['on_time', *response.json['classifications'][1:]]
    else:
        # An explicitly excluded field cannot influence extraction or inference.
        with_unused_arrival = [dict(row, CRS_ARR_TIME='not a model input') for row in batch]
        assert client.post('/classify', json={'instances': with_unused_arrival}).json == response.json


def test_training_configs_select_exactly_the_declared_sources():
    from pathlib import Path
    from laia_flights.features import LEGAL_INPUTS, input_fields
    from laia_flights.training import experiment_plan
    from laia_flights.training.configuration import load_experiment_config

    for path in Path('configs/training').glob('*.json'):
        if path.name == 'schema.json':
            continue
        config = load_experiment_config(path)
        default = LEGAL_INPUTS - set(config['features']['drop_sources'])
        expected = {frozenset(group) for group in config['features'].get('source_sets', [default])}
        settings, _ = experiment_plan(config, load_config())
        if config['validation'].get('search_protocol') == 'compact':
            from laia_flights.training.compact import recipes, make_spec
            from laia_flights.training.baselines import load_baselines
            baselines = load_baselines(config)
            settings = [make_spec(config, load_config(), model['name'], recipe, 'natural',
                        baselines['models'][model['name']]['parameters'])
                        for model in config['models'] for recipe in recipes(config, load_config())]
        for family in config['models']:
            actual = {frozenset(input_fields(spec['configuration'])) for spec in settings
                      if spec['model']['name'] == family['name']}
            assert actual == expected, (path, family['name'])
