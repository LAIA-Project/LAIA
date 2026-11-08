"""Family champions are frozen before Q4 selection; full/capped streaming."""
from copy import deepcopy
import csv
import json

import numpy as np
import pytest

from laia_flights import training
from laia_flights.features import load_config, with_profile
from laia_flights.training.configuration import load_experiment_config
from laia_flights.training.evaluation import evaluate
from laia_flights.training.q4 import evaluate_population, metrics_from_matrix, prepare_population
from tests.training.test_chronological_training import (
    population as population_fixture, inject_population, FakeClient)
from scripts.tracking.mlflow_tracking import ExperimentTracking


@pytest.fixture
def population():
    return population_fixture.__wrapped__()


def write_q4(path, rows, labels):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=[*rows[0], 'ARR_DELAY', 'CANCELLED', 'DIVERTED'])
        writer.writeheader()
        for index, (row, label) in enumerate(zip(rows, labels)):
            writer.writerow(dict(row, FL_DATE=f'2023-{10 + index // 3 % 3:02d}-01',
                ARR_DELAY={'on_time': 0, 'moderate_delay': 30, 'severe_delay': 90}[label],
                CANCELLED=0, DIVERTED=0))


@pytest.fixture
def q4_config():
    config = load_experiment_config('configs/training/delivery.json')
    config['models'] = [
        dict(name='logistic', parameters={'max_iter': 1500}, search={'enabled': False, 'param_grid': {}}),
        dict(name='tree', parameters={'max_depth': 3}, search={'enabled': False, 'param_grid': {}})]
    config['features']['date_encodings'] = ['numeric', 'categorical']
    config['features']['drop_sources'] = ['FL_DATE', 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST',
                                         'CRS_DEP_TIME', 'CRS_ARR_TIME']
    config['validation']['seeds'] = [42]
    config['representations'] = [{'kind': 'none', 'scope': 'numeric'}]
    return config


def test_full_q4_is_shared_and_only_frozen_family_champions_can_compete(
        tmp_path, monkeypatch, population, q4_config):
    rows, labels = population
    path = tmp_path / 'q4.csv'
    write_q4(path, rows, labels)
    inject_population(monkeypatch, population)
    events = []
    original_fit = training.fit_research
    original_prepare = training.prepare_population
    original_evaluate = training.evaluate_population

    def fitted(rows, labels, spec):
        events.append(('fit', spec['model']['name']))
        assert all(row['FL_DATE'] < '2023-10-01' for row in rows)
        return original_fit(rows, labels, spec)

    def development(rows, labels, spec, validation, budget):
        # Controlled development ordering: only these within-family champions
        # may reach Q4. The second stage reverses the global model ordering.
        best = (spec['model']['name'] == 'logistic') == (spec['date_encoding'] == 'categorical')
        score = .9 if spec['model']['name'] == 'logistic' else .7
        scores = dict(macro_f1=score if best else .1, delay_precision=.9, severe_recall=.5)
        return dict(status='evaluated', scores=scores, folds=[])

    def prepared(*args):
        assert events == [('fit', 'logistic'), ('fit', 'tree')]
        events.append(('q4',))
        return original_prepare(*args)

    def evaluated(predictor, population, check):
        result = original_evaluate(predictor, population, check)
        name = 'logistic' if predictor.estimator.steps[-1][1].__class__.__name__ == 'LogisticRegression' else 'tree'
        result['scores']['macro_f1'] = .4 if name == 'logistic' else .8
        return result

    monkeypatch.setattr(training, 'fit_research', fitted)
    monkeypatch.setattr(training, 'evaluate_procedure', development)
    monkeypatch.setattr(training, 'prepare_population', prepared)
    monkeypatch.setattr(training, 'evaluate_population', evaluated)
    output = tmp_path / 'run'
    summary = training.run_training([path], output, q4_config, load_config())
    assert summary['status'] == 'completed'
    assert summary['selected']['model'] == 'tree'
    assert len(summary['family_champions']) == len(summary['q4_comparison']['ranking']) == 2
    assert summary['family_champions'][0]['name'].startswith('logistic/categorical/')
    assert summary['family_champions'][1]['name'].startswith('tree/numeric/')
    assert summary['q4_comparison']['population']['rows'] == len(rows)
    assert summary['q4_comparison']['population']['population'] == 'full'
    assert summary['q4_comparison']['role'] == 'selection_validation_not_independent_test'
    assert summary['test_evaluated'] is False
    assert events == [('fit', 'logistic'), ('fit', 'tree'), ('q4',)]
    for name in ('predictor.joblib', 'feature_config.json', 'report.json'):
        assert (output / 'selected' / name).read_bytes() == (output / 'finalists/tree' / name).read_bytes()


def test_plan_counts_each_family_search_and_refit(q4_config):
    q4_config['models'][0]['search'] = {'enabled': True, 'param_grid': {'C': [.1, 1, 10]}}
    q4_config['models'][1]['search'] = {'enabled': True, 'param_grid': {'max_depth': [2, 3]}}
    _, plan = training.experiment_plan(q4_config, load_config())
    assert plan['refits'] == plan['finalists_upper_bound'] == 2
    assert plan['final_search_fits_upper_bound'] == 3 * (3 + 2)
    assert plan['total_fits_upper_bound'] == 20 + 150 + 15 + 2
    q4_config['resources']['max_fits'] = plan['total_fits_upper_bound'] - 1
    with pytest.raises(ValueError, match='above max_fits'):
        training.experiment_plan(q4_config, load_config())


@pytest.mark.parametrize('cap', [None, 31])
def test_population_full_or_deterministic_cap(tmp_path, population, cap):
    rows, labels = population
    source = tmp_path / 'q4.csv'
    write_q4(source, rows, labels)
    config = with_profile(load_config(), 'cyclical_with_arrival')
    comparison = {'seed': 42}
    if cap is not None:
        comparison['max_rows'] = cap
    reports = []
    for i in range(2):
        destination = tmp_path / f'population-{i}.jsonl'
        reports.append(prepare_population([source], config, destination, comparison, lambda: None))
    assert reports[0] == reports[1]
    assert reports[0]['rows'] == (len(rows) if cap is None else cap)
    assert (tmp_path / 'population-0.jsonl').read_bytes() == (tmp_path / 'population-1.jsonl').read_bytes()


def test_streamed_metrics_match_batch_and_do_not_average_batch_f1(tmp_path, population):
    from laia_flights.training.configuration import configurations, fit_research

    rows, labels = population
    config = load_experiment_config('configs/training/delivery.json')
    spec = next(configurations(config, load_config()))
    spec['configuration']['max_batch_size'] = 7
    predictor = fit_research(rows, labels, spec)
    source = tmp_path / 'q4.csv'
    write_q4(source, rows, labels)
    destination = tmp_path / 'population.jsonl'
    prepare_population([source], with_profile(load_config(), 'cyclical_with_arrival'),
                       destination, {'seed': 42}, lambda: None)
    items = [json.loads(line) for line in destination.read_text().splitlines()]
    expected = evaluate(predictor, [item['record'] for item in items], [item['label'] for item in items])
    actual = evaluate_population(predictor, destination, lambda: None)['metrics']
    assert actual['confusion_matrix'] == expected['confusion_matrix']
    for key, value in actual['classification_report'].items():
        assert value == pytest.approx(expected['classification_report'][key])
    assert actual['log_loss'] == pytest.approx(expected['log_loss'])
    assert actual['macro_ovr_auc'] is actual['severe_ap'] is None
    assert actual['probability_metrics_status'] == 'log_loss_only_auc_ap_unavailable_streaming'


def test_confusion_metrics_include_zero_prediction_classes():
    classes = load_config()['classes']
    matrix = np.array([[10, 0, 0], [5, 0, 0], [2, 0, 0]])
    result = metrics_from_matrix(matrix, classes)
    assert result['classification_report']['moderate_delay']['precision'] == 0
    assert result['classification_report']['severe_delay']['recall'] == 0
    assert result['classification_report']['accuracy'] == 10 / 17


def test_missing_family_champion_prevents_q4_reads(tmp_path, monkeypatch, population, q4_config):
    inject_population(monkeypatch, population)
    original = training.evaluate_procedure

    def evaluate(rows, labels, spec, validation, budget):
        if spec['model']['name'] == 'tree':
            return dict(status='failed', reason='synthetic missing family', folds=[])
        return original(rows, labels, spec, validation, budget)

    monkeypatch.setattr(training, 'evaluate_procedure', evaluate)
    monkeypatch.setattr(training, 'prepare_population', lambda *args: pytest.fail('Q4 read without all families'))
    result = training.run_training([], tmp_path / 'missing', q4_config, load_config())
    assert result['status'] == 'no_eligible_candidate'
    assert result['selected'] is None
    assert 'tree' in result['selection_error']
    assert not (tmp_path / 'missing/finalists').exists()


def test_empty_q4_fails_without_publishing(tmp_path, monkeypatch, population, q4_config):
    inject_population(monkeypatch, population)
    path = tmp_path / 'empty.csv'
    write_q4(path, population[0][:1], population[1][:1])
    path.write_text(path.read_text().replace('2023-10-01', '2023-09-01'))
    with pytest.raises(ValueError, match='no eligible flights'):
        training.run_training([path], tmp_path / 'empty', q4_config, load_config())
    summary = json.loads((tmp_path / 'empty/summary.json').read_text())
    assert summary['status'] == 'q4_comparison_failed'
    assert summary['selected'] is None and not summary['models_published']


def test_partial_quarter_is_rejected(tmp_path, population):
    source = tmp_path / 'october.csv'
    write_q4(source, population[0][:3], population[1][:3])
    with pytest.raises(ValueError, match='cover October, November and December'):
        prepare_population([source], with_profile(load_config(), 'cyclical_with_arrival'),
                           tmp_path / 'partial.jsonl', {'seed': 42}, lambda: None)


def test_q4_inference_failure_cannot_fallback_to_development_winner(
        tmp_path, monkeypatch, population, q4_config):
    inject_population(monkeypatch, population)
    source = tmp_path / 'q4.csv'
    write_q4(source, *population)
    monkeypatch.setattr(training, 'evaluate_population',
                        lambda *args: (_ for _ in ()).throw(ValueError('synthetic Q4 failure')))
    with pytest.raises(ValueError, match='synthetic Q4 failure'):
        training.run_training([source], tmp_path / 'failed', q4_config, load_config())
    summary = json.loads((tmp_path / 'failed/summary.json').read_text())
    assert summary['status'] == 'q4_comparison_failed'
    assert not summary['models_published'] and summary['selected'] is None
    assert not (tmp_path / 'failed/selected').exists()


def test_q4_threshold_rejection_blocks_export(tmp_path, monkeypatch, population, q4_config):
    inject_population(monkeypatch, population)
    source = tmp_path / 'q4.csv'
    write_q4(source, *population)
    q4_config['selection']['minimum'] = {'delay_precision': .8}
    original = training.evaluate_population

    def below_minimum(*args):
        result = original(*args)
        result['scores']['delay_precision'] = .7
        return result

    monkeypatch.setattr(training, 'evaluate_population', below_minimum)
    with pytest.raises(ValueError, match='No Q4 finalist meets'):
        training.run_training([source], tmp_path / 'threshold', q4_config, load_config())
    comparison = json.loads((tmp_path / 'threshold/q4-comparison.json').read_text())
    assert all(not value['eligible'] for value in comparison['ranking'])
    assert comparison['selected'] is None


def test_q4_tracking_logs_all_finalists_but_registers_only_selected(tmp_path, monkeypatch, population, q4_config):
    inject_population(monkeypatch, population)
    path = tmp_path / 'q4.csv'
    write_q4(path, *population)
    client = FakeClient()
    monkeypatch.setattr(client, 'set_tag', lambda *args: client.events.append(('tag', *args)), raising=False)
    tracker = ExperimentTracking(client, 'test', 'a' * 40, 'release')
    published = []
    monkeypatch.setattr(tracker, 'publish',
        lambda run_id, directory, model: published.append(directory) or
        dict(run_id=run_id, model_name=model, model_version='1'))
    result = training.run_training([path], tmp_path / 'tracked', q4_config, load_config(),
                                   tracker=tracker, model_name='test')
    assert result['models_published']
    assert published == [tmp_path / 'tracked/selected']
    keys = [event[2] for event in client.events if event[0] == 'metric']
    assert 'q4_selection.macro_f1' in keys
    assert 'finalist.logistic.q4_selection.macro_f1' in keys
    assert 'finalist.tree.q4_selection.macro_f1' in keys


@pytest.mark.parametrize('cap', [0, -1, None])
def test_explicit_invalid_cap_is_not_silently_unlimited(q4_config, cap):
    from jsonschema import ValidationError
    from laia_flights.training.configuration import validate_experiment_config

    config = deepcopy(q4_config)
    config['selection']['q4_comparison']['max_rows'] = cap
    with pytest.raises(ValidationError):
        validate_experiment_config(config)
