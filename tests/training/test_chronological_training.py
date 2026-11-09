"""Nested chronology, complete-seed selection and exact winner lifecycle."""
import json

import joblib
import numpy as np
import pytest

from laia_flights.serving.api import create_app
from laia_flights.training.evaluation import chronological_folds
from laia_flights.features import load_config
from laia_flights.training.configuration import configurations
from laia_flights.models.registry import MODEL_NAMES
from laia_flights import training
from scripts.tracking.mlflow_tracking import ExperimentTracking
from tests.fixed_config import load_fixed_experiment_config


@pytest.fixture
def config():
    value = load_fixed_experiment_config('configs/training/all_models.json')
    value['models'] = [dict(name='logistic', parameters={}, search=dict(enabled=True, param_grid={'C': [.1, 1]}))]
    value['representations'] = [dict(kind='none', scope='numeric')]
    value['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME']
    value['validation'].update(seeds=[42, 43], inner_folds=3, max_per_split=1000,
                               classifier_seed=7, final_refit_seed=19)
    value['resources'].update(max_fits=1000)
    value['export_models'] = True
    return value


@pytest.fixture
def population():
    rng = np.random.default_rng(29)
    rows, labels = [], []
    for day in range(1, 25):
        for _ in range(6):
            for index, label in enumerate(load_config()['classes']):
                rows.append(dict(FL_DATE=f'2022-01-{day:02d}', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK',
                    DEST='LAX', CRS_DEP_TIME=800, CRS_ARR_TIME=1200,
                    CRS_ELAPSED_TIME=100 + index * 35 + rng.normal(0, 8),
                    DISTANCE=1000 + index * 80 + rng.normal(0, 30)))
                labels.append(label)
    return rows, labels


def inject_population(monkeypatch, population, calls=None):
    rows, labels = population

    def sample(paths, features, **kwargs):
        if calls is not None:
            calls.append(kwargs['seed'])
        return {'train': [dict(record=row, label=label) for row, label in zip(rows, labels)],
                'validation': []}, dict(raw=len(rows), protected_test_rows=1)

    monkeypatch.setattr(training, 'development_sample', sample)


def test_nested_grid_is_train_only_and_single_winner_uses_declared_final_seed(config, population, tmp_path, monkeypatch):
    samples = []
    inject_population(monkeypatch, population, samples)
    original = training.fit_research
    fits = []

    def fit(rows, labels, spec):
        fits.append((set(row['FL_DATE'] for row in rows), spec['classifier_seed']))
        return original(rows, labels, spec)

    monkeypatch.setattr(training, 'fit_research', fit)
    summary = training.run_training([], tmp_path / 'run', config, load_config())
    assert summary['status'] == 'completed'
    assert summary['selected']['completed_seeds'] == 2
    assert samples == [42, 43, 19]
    assert summary['fits_executed'] == summary['plan']['total_fits_upper_bound'] == 77
    assert [seed for _, seed in fits] == [7] * 76 + [19]
    assert len(fits[-1][0]) == 24
    rows, labels = population
    expected_dates = []
    for _ in (42, 43):
        for train, _ in chronological_folds(rows, labels, load_config()['classes']):
            outer_rows, outer_labels = training.subset(rows, labels, train)
            for _ in (.1, 1):
                for inner_train, _ in chronological_folds(outer_rows, outer_labels, load_config()['classes'], 3):
                    expected_dates.append({outer_rows[i]['FL_DATE'] for i in inner_train})
            expected_dates.append({row['FL_DATE'] for row in outer_rows})
    for _ in (.1, 1):
        for train, _ in chronological_folds(rows, labels, load_config()['classes'], 3):
            expected_dates.append({rows[i]['FL_DATE'] for i in train})
    expected_dates.append({row['FL_DATE'] for row in rows})
    assert [dates for dates, _ in fits] == expected_dates
    for seed in (42, 43):
        report = json.loads((tmp_path / f'run/seed-{seed}/candidate-0000/report.json').read_text())
        assert len(report['folds']) == 5
        for outer in report['folds']:
            assert outer['train_end'] < outer['validation_start']
            assert outer['subgroups']['ORIGIN']['JFK']['n'] == outer['validation_n']
            for trial in outer['search']['candidates']:
                assert len(trial['folds']) == 3
                for inner in trial['folds']:
                    assert inner['train_end'] < inner['validation_start']
                    assert inner['validation_end'] <= outer['train_end']
            assert not (tmp_path / f'run/seed-{seed}/candidate-0000/predictor.joblib').exists()
    directory = tmp_path / 'run/selected'
    final = json.loads((directory / 'report.json').read_text())
    assert final['final_refit_seed'] == 19
    assert final['selection_score_not_independent_test']
    assert len(final['final_search']['candidates']) == 2
    assert final['final_parameters'] == final['final_search']['selected_parameters']
    model = joblib.load(directory / 'predictor.joblib')  # only the trusted new fixture
    assert final['config_sha256'] == model.config_hash
    assert final['configuration'] == model.config == json.loads((directory / 'feature_config.json').read_text())
    assert final['settings']['classifier_seed'] == 19
    assert model.estimator.steps[-1][1].C == final['final_parameters']['C']
    assert model.estimator.steps[-1][1].random_state == 19
    batch = population[0][:9]
    assert create_app(model).test_client().post('/classify', json={'instances': batch}).json['classifications'] == list(model.predict(batch))


@pytest.mark.parametrize('name', sorted(MODEL_NAMES))
def test_every_model_runs_nested_grid_or_fixed_parameters(name, config, population):
    params = {}
    if name in {'forest', 'adaboost', 'xgboost', 'lightgbm'}:
        params['n_estimators'] = 2
    if name == 'knn':
        params['n_neighbors'] = 1
    if name == 'qda':
        params['reg_param'] = .1
    grids = {
        'logistic': {'C': [.1, 1]}, 'lda': {'solver': ['svd', 'lsqr']},
        'fisher_lda': {'n_components': [1, 2]}, 'gaussian_nb': {'var_smoothing': [1e-9, 1e-6]},
        'qda': {'reg_param': [.1, .2]}, 'knn': {'n_neighbors': [1, 3]}, 'svm': {'C': [.1, 1]},
        'tree': {'max_depth': [2, 4]}, 'forest': {'max_depth': [2, 4]},
        'adaboost': {'learning_rate': [.5, 1]}, 'xgboost': {'max_depth': [2, 3]},
        'lightgbm': {'num_leaves': [7, 15]}}
    grid = grids.get(name, {})
    trials = 2 if grid else 1
    config['models'] = [dict(name=name, parameters=params, search=dict(enabled=True, param_grid=grid))]
    spec = next(configurations(config, load_config()))
    _, plan = training.experiment_plan(config, load_config())
    budget = training.FitBudget(plan, config['resources'])
    result = training.evaluate_procedure(*population, spec, config['validation'], budget)
    assert result['status'] == 'evaluated', result
    assert budget.fits == 5 + 15 * trials
    assert all(fold['search']['enabled'] and len(fold['search']['candidates']) == trials for fold in result['folds'])
    spec['model']['search']['enabled'] = False
    spec['model']['search']['param_grid'] = {}
    result = training.evaluate_procedure(*population, spec, config['validation'], budget)
    assert result['status'] == 'evaluated', result
    assert budget.fits == 10 + 15 * trials
    assert all(not fold['search']['enabled'] for fold in result['folds'])


def test_incomplete_seed_and_thresholds_cannot_win():
    scores = dict(macro_f1=.9, delay_precision=.7, delay_recall=.6, severe_precision=.5, severe_recall=.3)
    reports = [dict(name='incomplete', seed=1, status='evaluated', scores=scores),
               dict(name='incomplete', seed=2, status='failed'),
               dict(name='complete', seed=1, status='evaluated', scores=scores),
               dict(name='complete', seed=2, status='evaluated', scores=scores)]
    ranking = training.rank_procedures(reports, [1, 2],
                                      dict(metric='macro_f1', minimum={'delay_precision': .8}))
    assert len(ranking) == 1 and ranking[0]['name'] == 'complete'
    assert not ranking[0]['eligible']
    assert ranking[0]['threshold_violations'] == ['delay_precision']
    assert not training.rank_procedures(reports[:1], [1, 2], dict(metric='macro_f1', minimum={}))


def test_no_eligible_candidate_does_not_refit_or_register(config, population, tmp_path, monkeypatch):
    rows, labels = population
    rng = np.random.default_rng(30)
    noisy_labels = []
    for start in range(0, len(labels), 18):
        noisy_labels.extend(rng.permutation(labels[start:start + 18]))
    inject_population(monkeypatch, (rows, noisy_labels))
    config['selection'] = dict(metric='macro_f1', minimum={'delay_precision': 1})
    config['models'][0]['search'] = dict(enabled=False, param_grid={})
    summary = training.run_training([], tmp_path / 'none', config, load_config())
    assert summary['status'] == 'no_eligible_candidate'
    assert summary['selected'] is None
    assert summary['fits_executed'] == 10
    assert summary['ranking'][0]['scores']['delay_precision'] < 1
    assert summary['ranking'][0]['threshold_violations'] == ['delay_precision']
    assert not (tmp_path / 'none/selected').exists()


def test_failed_grid_is_visible_and_never_averages_successful_folds_only(config, population):
    spec = next(configurations(config, load_config()))
    spec['model']['search']['param_grid'] = {'C': [-1, 1]}
    _, plan = training.experiment_plan(config, load_config())
    result = training.evaluate_procedure(*population, spec, config['validation'],
                                         training.FitBudget(plan, config['resources']))
    assert result['status'] == 'evaluated'
    for fold in result['folds']:
        assert fold['search']['candidates'][0]['status'] == 'failed'
        assert fold['search']['selected_parameters']['C'] == 1
    spec['model']['search']['param_grid'] = {'C': [-1]}
    result = training.evaluate_procedure(*population, spec, config['validation'],
                                         training.FitBudget(plan, config['resources']))
    assert result['status'] == 'failed'
    assert result['folds'][0]['search']['candidates'][0]['status'] == 'failed'


def test_budget_rejects_work_before_reading_data(config, tmp_path, monkeypatch):
    config['resources']['max_fits'] = 1
    monkeypatch.setattr(training, 'development_sample', lambda *a, **k: pytest.fail('Read data before budget check'))
    with pytest.raises(ValueError, match='above max_fits'):
        training.run_training([], tmp_path / 'no-data', config, load_config())
    assert not (tmp_path / 'no-data').exists()
    config['resources'].update(max_fits=1000, max_seconds=1, estimated_seconds_per_fit=1)
    with pytest.raises(ValueError, match='Estimated workload'):
        training.experiment_plan(config, load_config())
    del config['resources']['max_fits']
    with pytest.raises(ValueError, match='explicit resources.max_fits'):
        training.experiment_plan(config, load_config())


def test_fit_timeout_is_not_an_invalid_hyperparameter_to_skip(config, population):
    _, plan = training.experiment_plan(config, load_config())
    budget = training.FitBudget(plan, dict(max_seconds=.001))
    budget.started -= 1
    spec = next(configurations(config, load_config()))
    with pytest.raises(TimeoutError, match='max_seconds'):
        training.tune_parameters(*population, spec, 3, budget)


def test_budget_abort_persists_non_success_and_does_not_publish(config, population, tmp_path, monkeypatch):
    inject_population(monkeypatch, population)
    monkeypatch.setattr(training.FitBudget, 'fit',
                        lambda *a, **k: (_ for _ in ()).throw(TimeoutError('synthetic deadline')))
    with pytest.raises(TimeoutError, match='deadline'):
        training.run_training([], tmp_path / 'aborted', config, load_config())
    summary = json.loads((tmp_path / 'aborted/summary.json').read_text())
    assert summary['status'] == 'budget_exceeded'
    assert summary['selected'] is None and not summary['models_published']


def test_final_refit_failure_is_persisted_without_substituting_a_seed_model(
        config, population, tmp_path, monkeypatch):
    inject_population(monkeypatch, population)
    original = training.fit_research

    def fit(rows, labels, spec):
        if spec['classifier_seed'] == 19:
            raise ValueError('synthetic final refit failure')
        return original(rows, labels, spec)

    monkeypatch.setattr(training, 'fit_research', fit)
    summary = training.run_training([], tmp_path / 'failed-refit', config, load_config())
    assert summary['status'] == 'refit_failed'
    assert not summary['models_published'] and 'refit' not in summary
    assert not (tmp_path / 'failed-refit/selected/predictor.joblib').exists()
    report = json.loads((tmp_path / 'failed-refit/selected/report.json').read_text())
    assert report['status'] == 'failed'
    assert report['final_search']['status'] == 'selected'


def test_too_few_inner_dates_cannot_fall_back_to_random_folds(config, population):
    spec = next(configurations(config, load_config()))
    config['validation']['inner_folds'] = 5
    _, plan = training.experiment_plan(config, load_config())
    with pytest.raises(ValueError, match='distinct development dates'):
        training.evaluate_procedure(*population, spec, config['validation'],
                                     training.FitBudget(plan, config['resources']))
    with pytest.raises(ValueError, match='all classes'):
        chronological_folds(population[0], ['on_time'] * len(population[1]), load_config()['classes'])


class FakeClient:
    def __init__(self):
        self.events = []

    def get_experiment_by_name(self, name):
        return type('Experiment', (), {'experiment_id': '1'})()

    def create_run(self, experiment_id, tags):
        run_id = f'run-{len([e for e in self.events if e[0] == "run"])}'
        self.events.append(('run', run_id, tags))
        return type('Run', (), {'info': type('Info', (), {'run_id': run_id})()})()

    def log_param(self, *args): self.events.append(('param', *args))
    def log_metric(self, *args): self.events.append(('metric', *args))
    def log_artifact(self, *args): self.events.append(('artifact', *args))
    def set_terminated(self, *args, **kwargs): self.events.append(('terminated', *args, kwargs))


def test_tracking_logs_nested_lineage_and_registers_only_aggregate_winner(config, population, tmp_path, monkeypatch):
    inject_population(monkeypatch, population)
    client = FakeClient()
    tracker = ExperimentTracking(client, 'test', 'a' * 40, 'synthetic-release')
    publications = []

    def publish(run_id, output, model_name):
        publications.append((run_id, output, model_name))
        return dict(run_id=run_id, model_name=model_name, model_version='1')

    monkeypatch.setattr(tracker, 'publish', publish)
    summary = training.run_training([], tmp_path / 'tracked', config, load_config(),
                                    tracker=tracker, model_name='synthetic-model')
    assert summary['models_published']
    assert len(publications) == 1
    assert publications[0][1].name == 'selected'
    assert len([event for event in client.events if event[0] == 'run']) == 3
    keys = [event[2] for event in client.events if event[0] == 'metric']
    assert 'outer_1.grid_0.inner_1.macro_f1' in keys
    report = json.loads((tmp_path / 'tracked/selected/report.json').read_text())
    assert report['experiment_sha256']
    assert len(report['candidate_run_ids']) == 2
    assert {value['seed'] for value in report['candidate_run_ids']} == {42, 43}


def test_tracking_failure_is_explicit(config, population, tmp_path, monkeypatch):
    inject_population(monkeypatch, population)
    client = FakeClient()
    tracker = ExperimentTracking(client, 'test', 'a' * 40, 'synthetic-release')

    def fail(*args):
        raise ConnectionError('synthetic tracking failure')

    monkeypatch.setattr(client, 'log_artifact', fail)
    with pytest.raises(ConnectionError, match='tracking failure'):
        training.run_training([], tmp_path / 'tracking-failure', config, load_config(),
                              tracker=tracker, model_name='synthetic')
    assert client.events[-1] == ('terminated', 'run-0', {'status': 'FAILED'})
