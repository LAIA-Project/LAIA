"""Configuration matrices, real classifier fits and fold-contained projections."""
from copy import deepcopy
import csv
import json

import joblib
import numpy as np
import pytest

from laia_flights.serving.api import create_app
from laia_flights.training.evaluation import evaluate
from laia_flights.features import extract_rows
from laia_flights.features import fingerprint, load_config
from laia_flights.training.configuration import (configurations, fit_research, gaussian_diagnostics,
                                  load_experiment_config)
from laia_flights.models.registry import LEGACY_MODEL_NAMES, MODEL_NAMES, dense_matrix, make_classifier
from scripts.training.run_experiments import experiment_plan, run_experiments
from tests.fixed_config import load_fixed_experiment_config


@pytest.fixture
def research_config():
    config = load_fixed_experiment_config('configs/training/all_models.json')
    config['models'] = [{'name': 'logistic', 'parameters': {}}]
    config['representations'] = [{'kind': 'none', 'scope': 'numeric'}]
    config['validation'].update(seeds=[42], max_per_split=1000)
    return config


@pytest.fixture
def data():
    rng = np.random.default_rng(17)
    config = load_config()
    rows, labels = [], []
    for month in range(1, 13):
        for repeat in range(24):
            for index, label in enumerate(config['classes']):
                rows.append(dict(FL_DATE=f'2022-{month:02d}-{repeat + 1:02d}',
                    OP_UNIQUE_CARRIER=['AA', 'DL'][repeat % 2], ORIGIN='JFK', DEST='LAX',
                    CRS_DEP_TIME=800 + (repeat % 10) * 100 + repeat,
                    CRS_ARR_TIME=1200 + repeat, CRS_ELAPSED_TIME=100 + index * 40 + rng.normal(0, 10),
                    DISTANCE=1000 + index * 100 + rng.normal(0, 50)))
                labels.append(label)
    return rows, labels


def spec(config, **overrides):
    settings = next(configurations(config, load_config()))
    settings.update(overrides)
    return settings


@pytest.mark.parametrize('name', sorted(MODEL_NAMES))
@pytest.mark.parametrize('projection', ['none', 'pca', 'lda'])
def test_every_model_fits_and_serializes_with_correct_class_order(name, projection, research_config, data, tmp_path):
    research_config['models'] = [{'name': name, 'parameters': {}}]
    # Continuous noncollinear inputs make Gaussian model fits well-defined.
    research_config['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME']
    representation = {'kind': projection, 'scope': 'all' if projection != 'none' and name != 'catboost' else 'numeric'}
    if projection != 'none':
        representation['components'] = 2
    settings = spec(research_config, representation=representation)
    rows, labels = data
    predictor = fit_research(rows[:216], labels[:216], settings)
    batch = rows[216:222]
    expected = list(predictor.predict(batch))
    assert set(expected) <= set(load_config()['classes'])
    if name in {'mdc', 'mahalanobis', 'fisher_lda', 'svm'}:
        assert not predictor.supports_probabilities
        metrics = evaluate(predictor, batch, labels[216:222])
        assert metrics['log_loss'] is None
        assert metrics['macro_ovr_auc'] is None
        assert metrics['severe_ap'] is None
        assert metrics['probability_metrics_status'] == 'unavailable_no_predict_proba'
    else:
        assert predictor.supports_probabilities
        probabilities = predictor.predict_proba(batch)
        assert probabilities.shape == (6, 3)
        assert np.allclose(probabilities.sum(axis=1), 1)
        assert evaluate(predictor, batch, labels[216:222])['log_loss'] is not None
    path = tmp_path / f'{name}.joblib'
    joblib.dump(predictor, path)
    restored = joblib.load(path)  # only the trusted fixture trained above
    assert list(restored.predict(batch)) == expected
    response = create_app(restored).test_client().post('/classify', json={'instances': batch})
    assert response.status_code == 200
    assert response.json['classifications'] == expected


@pytest.mark.parametrize('kind,scope', [('pca', 'numeric'), ('pca', 'all'), ('lda', 'numeric'), ('lda', 'all')])
@pytest.mark.parametrize('scaler', ['standard', 'robust', 'maxabs'])
def test_both_projection_scopes_are_fold_fitted_and_do_not_change_on_inference(
        kind, scope, scaler, research_config, data):
    settings = spec(research_config, numeric_scaling=scaler,
                    representation=dict(kind=kind, scope=scope, components=1))
    rows, labels = data
    predictor = fit_research(rows[:216], labels[:216], settings)
    transformer = predictor.estimator.steps[0][1]
    before = deepcopy(transformer.base_.scaler_.__dict__)
    transformed = transformer.transform(extract_rows(rows[216:222], predictor.config))
    assert transformed.shape[1] == 1 if scope == 'all' else transformed.shape[1] > 1
    changed = dict(rows[-1], ORIGIN='ZZZ', DISTANCE=1e6)
    expected = predictor.predict([changed])
    assert predictor.predict([rows[0], changed])[1] == expected[0]
    for key, value in before.items():
        assert np.array_equal(value, transformer.base_.scaler_.__dict__[key])


def test_memory_limits_and_unknown_parameters_fail_explicitly(research_config, data):
    from scipy import sparse
    with pytest.raises(ValueError, match='limit'):
        dense_matrix(sparse.csr_matrix(np.ones((10, 10))), 799)
    with pytest.raises(ValueError, match='limit'):
        dense_matrix(np.ones((1, 100)), 1000, covariance=True)
    with pytest.raises(ValueError, match='Unknown'):
        make_classifier('forest', {'made_up_parameter': True})
    settings = spec(research_config, max_dense_bytes=1,
                    representation={'kind': 'pca', 'scope': 'all'})
    with pytest.raises(ValueError, match='limit'):
        fit_research(*data, settings)


def test_json_validation_and_run_limit(research_config, tmp_path):
    from jsonschema import ValidationError
    path = tmp_path / 'config.json'
    research_config['models'][0]['name'] = 'made_up_model'
    path.write_text(json.dumps(research_config))
    with pytest.raises(ValidationError):
        load_experiment_config(path)
    research_config['models'][0]['name'] = 'logistic'
    research_config['representations'] = [{'kind': 'lda', 'scope': 'all', 'components': .95}]
    path.write_text(json.dumps(research_config))
    with pytest.raises(ValueError, match='integer'):
        load_experiment_config(path)
    research_config['representations'] = [{'kind': 'none', 'scope': 'numeric'}]
    research_config['validation']['seeds'] = [42, 43]
    research_config['resources']['max_runs'] = 1
    with pytest.raises(ValueError, match='max_runs'):
        experiment_plan(research_config, load_config())


def test_normality_and_correlation_are_within_class_training_diagnostics(data):
    rows, labels = data
    settings = spec(load_fixed_experiment_config('configs/training/logistic_feature_grid.json'))
    result = gaussian_diagnostics(rows, labels, settings['configuration'])
    assert result['scope'].startswith('training_only')
    assert 'carrier' in result['categorical_not_gaussian']
    assert all(row['n'] == 288 for row in result['normality'])
    assert all(row['status'] == ('constant' if row['feature'] == 'arrival_hour' else 'tested')
               for row in result['normality'])
    assert result['correlations']
    assert all(-1 <= row['pearson_r'] <= 1 for row in result['correlations'])


def test_undefined_normality_is_not_reported_as_gaussian_or_nan(data, monkeypatch):
    import laia_flights.training.configuration as research
    monkeypatch.setattr(research, 'normaltest', lambda *args: (np.nan, np.nan))
    rows, labels = data
    result = gaussian_diagnostics(rows, labels, spec(
        load_fixed_experiment_config('configs/training/logistic_feature_grid.json'))['configuration'])
    assert all(row['status'] == ('constant' if row['feature'] == 'arrival_hour'
                                  else 'undefined_numerical_normality')
               for row in result['normality'])
    assert all(row['p_value'] is None and row['q_value'] is None for row in result['normality'])
    json.dumps(result, allow_nan=False)


def test_projected_gaussian_diagnostics_inspect_actual_estimator_coordinates(research_config, data):
    rows, labels = data
    settings = spec(research_config, representation={'kind': 'pca', 'scope': 'all', 'components': 2})
    predictor = fit_research(rows[:216], labels[:216], settings)
    diagnostics = gaussian_diagnostics(rows[:216], labels[:216], settings['configuration'], predictor=predictor)
    assert diagnostics['estimator_input']['excluded_one_hot_columns'] == 0
    assert {row['feature'] for row in diagnostics['estimator_input']['normality']} == {
        'pca_component_1', 'pca_component_2'}


def test_svm_probability_option_and_classifier_parameters_are_applied(research_config, data):
    research_config['models'] = [{'name': 'svm', 'parameters': {'C': 2.0, 'probability': True}}]
    rows, labels = data
    predictor = fit_research(rows[:216], labels[:216], spec(research_config))
    assert predictor.estimator.steps[-1][1].C == 2.0
    assert predictor.supports_probabilities
    assert np.allclose(predictor.predict_proba(rows[216:222]).sum(axis=1), 1)


def test_all_model_matrix_executes_with_both_projection_scopes(data, tmp_path, monkeypatch):
    import laia_flights.training as runner
    config = load_fixed_experiment_config('configs/training/all_models.json')
    config['validation']['seeds'] = [42]
    config['export_models'] = False
    # Isolate projection/model wiring from invalid Gaussian one-hot assumptions.
    config['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME']
    rows, labels = data
    monkeypatch.setattr(runner, 'development_sample', lambda *a, **k: (
        {'train': [dict(record=row, label=label) for row, label in zip(rows, labels)], 'validation': []}, {}))
    monkeypatch.setenv('LAIA_SOURCE_SHA', 'a' * 40)
    summary = runner.run_training([], tmp_path / 'matrix', config, load_config())
    assert summary['failures'] == []
    assert len(summary['ranking']) == 70
    for directory in (tmp_path / 'matrix/seed-42').iterdir():
        report = json.loads((directory / 'report.json').read_text())
        assert len(report['folds']) == 5
        assert report['folds'][0]['gaussian_diagnostics']['estimator_input']['normality']


def test_runner_persists_all_seeds_folds_diagnostics_and_matching_export(
        research_config, data, tmp_path, monkeypatch):
    rows, labels = data
    path = tmp_path / 'data.csv'
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=[*rows[0], 'ARR_DELAY', 'CANCELLED', 'DIVERTED'])
        writer.writeheader()
        for row, label in zip(rows, labels):
            writer.writerow(dict(row, ARR_DELAY={'on_time': 0, 'moderate_delay': 30, 'severe_delay': 90}[label],
                                 CANCELLED=0, DIVERTED=0))
        writer.writerow(dict(rows[0], FL_DATE='2023-12-01', ARR_DELAY='never-read', CANCELLED=0, DIVERTED=0))
    monkeypatch.setenv('LAIA_SOURCE_SHA', 'a' * 40)
    before = fingerprint(load_config())
    research_config['validation']['seeds'] = [42, 43]
    research_config['validation']['classifier_seed'] = 7
    research_config['validation']['final_refit_seed'] = 19
    output = tmp_path / 'run'
    summary = run_experiments([path], output, research_config, load_config())
    assert summary['failures'] == []
    assert summary['ranking'][0]['completed_seeds'] == 2
    assert summary['models_published'] is False
    assert fingerprint(load_config()) == before
    for seed in (42, 43):
        directory = output / f'seed-{seed}/candidate-0000'
        report = json.loads((directory / 'report.json').read_text())
        assert report['counts']['protected_test_rows'] == 1
        assert len(report['folds']) == 5
        for fold in report['folds']:
            assert fold['train_end'] < fold['validation_start'] < '2023'
            assert fold['gaussian_diagnostics']['scope'].startswith('training_only')
        assert not (directory / 'predictor.joblib').exists()
    directory = output / 'selected'
    predictor = joblib.load(directory / 'predictor.joblib')
    assert predictor.estimator.steps[-1][1].random_state == 19
    assert json.loads((directory / 'report.json').read_text())['final_refit_seed'] == 19
    assert predictor.config == json.loads((directory / 'feature_config.json').read_text())
    with pytest.raises(ValueError, match='new output'):
        run_experiments([path], output, research_config, load_config())


def test_runner_reports_failure_without_ranking_partial_success(research_config, data, tmp_path, monkeypatch):
    import laia_flights.training as runner
    rows, labels = data
    monkeypatch.setattr(runner, 'development_sample', lambda *a, **k: (
        {'train': [dict(record=row, label=label) for row, label in zip(rows, labels)], 'validation': []}, {}))
    monkeypatch.setattr(runner, 'fit_research', lambda *a, **k: (_ for _ in ()).throw(ValueError('fixture failure')))
    monkeypatch.setenv('LAIA_SOURCE_SHA', 'a' * 40)
    summary = runner.run_training([], tmp_path / 'failed', research_config, load_config())
    assert summary['ranking'] == []
    assert summary['failures'][0]['reason'] == 'ValueError: fixture failure'
    assert json.loads((tmp_path / 'failed/seed-42/candidate-0000/report.json').read_text())['status'] == 'failed'


def test_shipped_plans_are_prespecified_without_reading_data():
    config = load_fixed_experiment_config('configs/training/all_models.json')
    _, plan = experiment_plan(config, load_config())
    assert set(model['name'] for model in config['models']) == LEGACY_MODEL_NAMES
    assert plan['seed_candidate_runs'] == 350
    assert plan['fold_fits'] == 1750
    grid = load_fixed_experiment_config('configs/training/logistic_feature_grid.json')
    _, plan = experiment_plan(grid, load_config())
    assert plan['candidates'] == 36
    assert plan['fold_fits'] == 900
