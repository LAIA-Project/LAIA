from copy import deepcopy
from datetime import date, timedelta
import json
from pathlib import Path

import pytest

from laia_flights.features import fingerprint, load_config
from laia_flights.features.selection import build_policy_artifact, component_test_count
from laia_flights import training
from laia_flights.training import (
    FitBudget,
    _feature_selection_candidate_key,
    experiment_plan,
    refit_procedure,
    run_training,
)
from tests.fixed_config import load_fixed_experiment_config

ROOT = Path(__file__).resolve().parents[2]


def test_feature_selection_candidate_ties_use_requested_complete_trial_order():
    def candidate(candidate_id, k, macro=.8, delay=.8, severe=.7):
        return dict(candidate_id=candidate_id, selected_k=k, scores=dict(
            macro_f1=macro, delay_precision=delay, severe_recall=severe))

    candidates = [candidate('best-macro', 8, macro=.9, delay=.1),
                  candidate('best-delay', 8, delay=.9),
                  candidate('best-severe', 2, severe=.8),
                  candidate('fewer-sources', 1),
                  candidate('more-sources', 2)]
    assert min(candidates, key=_feature_selection_candidate_key)['candidate_id'] == 'best-macro'
    assert min(candidates[1:], key=_feature_selection_candidate_key)['candidate_id'] == 'best-delay'
    assert min(candidates[2:], key=_feature_selection_candidate_key)['candidate_id'] == 'best-severe'
    assert min(candidates[3:], key=_feature_selection_candidate_key)['candidate_id'] == 'fewer-sources'
    assert min([candidate('z', 1), candidate('a', 1)],
               key=_feature_selection_candidate_key)['candidate_id'] == 'a'


def _population():
    features = load_config()
    rows, labels = [], []
    start = date(2022, 1, 1)
    for day in range(72):
        flight_date = (start + timedelta(days=day)).isoformat()
        for repeat in range(2):
            for class_index, label in enumerate(features['classes']):
                departure = 800 + class_index * 400 + repeat
                elapsed = 100 + class_index * 50 + repeat
                rows.append(dict(
                    FL_DATE=flight_date,
                    OP_UNIQUE_CARRIER=['AA', 'BB', 'CC'][class_index],
                    ORIGIN=['JFK', 'LAX', 'SFO'][class_index],
                    DEST=['SEA', 'ORD', 'MIA'][class_index],
                    CRS_DEP_TIME=departure,
                    CRS_ARR_TIME=departure + elapsed,
                    CRS_ELAPSED_TIME=elapsed,
                    DISTANCE=500 + class_index * 100 + repeat,
                ))
                labels.append(label)
    return features, rows, labels


def _policy_artifact(tmp_path, features, rows, labels):
    settings = json.loads((ROOT / 'configs/feature_selection_policy.json').read_text())
    policy_path = ROOT / 'configs/feature_selection_policy.json'
    provenance = dict(
        generated_at='2026-11-08T00:00:00Z', input_scope='synthetic training fixture',
        sample_limit=len(rows), sampling_seed=42, training_rows=len(rows),
        date_start=rows[0]['FL_DATE'], date_end=rows[-1]['FL_DATE'],
        feature_contract_sha256=fingerprint(features), feature_evidence_sha256='a' * 64,
        policy_configuration_sha256='b' * 64,
        input_sha256={'fixture': 'c' * 64},
        source_sha256={'fixture': 'd' * 64},
    )
    artifact = build_policy_artifact(rows, labels, features, settings, provenance)
    policy_dir = tmp_path / 'configs' / 'training'
    policy_dir.mkdir(parents=True)
    policy_path = policy_dir / 'feature-selection-policy.json'
    policy_path.write_text(json.dumps(artifact, allow_nan=False))
    return policy_path


def _experiment(policy_relative_path):
    config = load_fixed_experiment_config('configs/training/all_models.json')
    config['models'] = [dict(
        name='logistic', parameters={'max_iter': 1500},
        search=dict(enabled=False, param_grid={}),
    )]
    config['features'].update(
        date_encodings=['numeric'], clock_encodings=['numeric'],
        numeric_scalers=['standard'], drop_sources=[])
    config['representations'] = [dict(kind='none', scope='numeric')]
    config['validation'].update(
        period='2022_only', seeds=[42], folds=5, inner_folds=2,
        max_per_split=1000, classifier_seed=42, final_refit_seed=42,
    )
    config['resources'].update(
        max_runs=10, max_fits=1000, max_feature_selection_tests=1000000)
    config['feature_selection'] = {'enabled': True, 'policy_path': policy_relative_path}
    config['export_models'] = True
    config['selection'] = {'metric': 'macro_f1', 'minimum': {}}
    return config


def test_selector_counterpart_searches_all_k_and_refits_with_train_only_scores(
        tmp_path, monkeypatch):
    features, rows, labels = _population()
    policy_path = _policy_artifact(tmp_path, features, rows, labels)
    monkeypatch.chdir(tmp_path)
    config = _experiment('configs/training/feature-selection-policy.json')
    originals = deepcopy(config['features'])
    specs, plan = experiment_plan(config, features)
    assert len(specs) == 2
    assert specs[0]['name'] == specs[1]['name'].removesuffix('/source-selection')
    assert specs[0]['configuration']['profiles']['baseline_study'] == (
        specs[1]['configuration']['profiles']['baseline_study'])
    assert not specs[0].get('feature_selection')
    assert specs[1]['feature_selection']['policy_sha256'] == __import__('hashlib').sha256(
        policy_path.read_bytes()).hexdigest()
    assert config['features'] == originals

    def sample(paths, feature_config, **kwargs):
        return ({'train': [dict(record=row, label=label)
                           for row, label in zip(rows, labels)],
                 'validation': []},
                dict(raw=len(rows), protected_test_rows=1))

    monkeypatch.setattr('laia_flights.training.development_sample', sample)
    summary = run_training([], tmp_path / 'run', config, features)
    assert summary['status'] == 'completed'
    assert summary['plan']['feature_selection_enabled']
    assert summary['plan']['feature_selection_candidates'] == 1
    assert summary['fits_executed'] <= plan['total_fits_upper_bound']
    assert 0 < summary['feature_selection_tests_executed'] <= (
        plan['feature_selection_association_tests'])

    candidate = json.loads(
        (tmp_path / 'run/seed-42/candidate-0001/report.json').read_text())
    assert candidate['status'] == 'evaluated'
    assert candidate['test_evaluated'] is False
    assert len(candidate['folds']) == 5
    for outer in candidate['folds']:
        search = outer['search']
        assert search['enabled']
        assert len(search['candidates']) == 8
        assert {trial['selected_k'] for trial in search['candidates']} == set(range(1, 9))
        assert all(trial['status'] == 'evaluated' and len(trial['folds']) == 2
                   for trial in search['candidates'])
        assert search['selected_k'] in range(1, 9)
        assert len(outer['feature_selection']['selected_sources']) == search['selected_k']
        assert outer['feature_selection']['source_scores']['blocks'][0]['date_end'] < (
            outer['validation_start'])
        assert all(inner['train_end'] < inner['validation_start']
                   and inner['validation_end'] <= outer['train_end']
                   for inner in search['source_scores'])

    selection_summary = json.loads(
        (tmp_path / 'run/feature-selection-summary.json').read_text())
    procedure = selection_summary['procedures'][candidate['name']]
    assert procedure['outer_observations'] == 5
    assert procedure['selected_source_frequency']


def test_final_refit_recomputes_selection_on_development_only(tmp_path, monkeypatch):
    features, rows, labels = _population()
    _policy_artifact(tmp_path, features, rows, labels)
    monkeypatch.chdir(tmp_path)
    config = _experiment('configs/training/feature-selection-policy.json')
    specs, plan = experiment_plan(config, features)
    selector = specs[1]
    budget = FitBudget(plan, config['resources'])
    report = refit_procedure(
        selector, dict(scores={'macro_f1': 0.5}, seed_std=None),
        tmp_path / 'development-refit', rows, labels,
        dict(raw=len(rows), protected_test_rows=1), config,
        dict(test_evaluated=False), [], budget)

    assert report['status'] == 'refitted'
    assert report['test_evaluated'] is False
    assert report['final_search']['selected_k'] in range(1, 9)
    assert len(report['final_search']['candidates']) == 8
    assert report['feature_selection']['selected_k'] == report['final_search']['selected_k']
    assert max(block['date_end'] for block in
               report['feature_selection']['source_scores']['blocks']) == rows[-1]['FL_DATE']
    assert report['feature_selection']['policy_sha256'] == selector['feature_selection']['policy_sha256']
    selected_feature_config = deepcopy(report['configuration'])
    selected_feature_config.pop('experiment', None)
    assert report['feature_selection']['selected_config_sha256'] == fingerprint(
        selected_feature_config)
    assert not report.get('q4_selection')
    assert budget.fits == plan['final_search_fits_upper_bound'] + plan['refits']
    assert budget.selection_tests == (
        component_test_count(selector['configuration'])
        * selector['feature_selection']['policy']['n_blocks'] * 3)


def test_selector_searches_each_k_with_every_grid_setting_on_inner_training_only(
        tmp_path, monkeypatch):
    features, rows, labels = _population()
    _policy_artifact(tmp_path, features, rows, labels)
    monkeypatch.chdir(tmp_path)
    config = _experiment('configs/training/feature-selection-policy.json')
    specs, _ = experiment_plan(config, features)
    selector = specs[1]
    selector['model']['search'] = dict(enabled=True, param_grid={'C': [.1, 1.0]})
    seen_parameters = []

    class Budget:
        def score_selection(self, amount):
            return None

        def fit(self, train_rows, train_labels, candidate_spec):
            selected_k = candidate_spec['feature_selection']['selected_k']
            parameters = candidate_spec['model']['parameters']
            seen_parameters.append((selected_k, parameters['C']))
            macro_f1 = .9 if selected_k == 3 and parameters['C'] == 1.0 else (
                .8 if parameters['C'] == 1.0 else .7)
            return dict(macro_f1=macro_f1, delay_precision=.6, severe_recall=.5)

    def score_sources(train_rows, train_labels, candidate_config, policy):
        return {'ranked_sources': [
            'DISTANCE', 'CRS_ELAPSED_TIME', 'FL_DATE', 'CRS_DEP_TIME',
            'CRS_ARR_TIME', 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST']}

    monkeypatch.setattr(training, 'score_sources', score_sources)
    monkeypatch.setattr(training, 'evaluate', lambda predictor, *_: predictor)
    monkeypatch.setattr(training, 'metric_scores', lambda metrics: metrics)
    parameters, trace = training.tune_feature_selection(rows, labels, selector, 2, Budget())

    assert trace['status'] == 'selected'
    assert len(trace['candidates']) == 16
    assert all(len(trial['folds']) == 2 and trial['status'] == 'evaluated'
               for trial in trace['candidates'])
    assert set(seen_parameters) == {
        (k, parameter) for k in range(1, 9) for parameter in (.1, 1.0)}
    assert trace['selected_k'] == 3
    assert parameters == {'C': 1.0, 'max_iter': 1500}
    assert all(fold['train_end'] < fold['validation_start']
               for fold in trace['source_scores'])


def test_selector_fit_and_association_budgets_reject_expanded_work(
        tmp_path, monkeypatch):
    features, rows, labels = _population()
    _policy_artifact(tmp_path, features, rows, labels)
    monkeypatch.chdir(tmp_path)
    config = _experiment('configs/training/feature-selection-policy.json')
    _, plan = experiment_plan(config, features)

    under_fit_cap = deepcopy(config)
    under_fit_cap['resources']['max_fits'] = plan['total_fits_upper_bound'] - 1
    with pytest.raises(ValueError, match='above max_fits'):
        experiment_plan(under_fit_cap, features)

    under_test_cap = deepcopy(config)
    under_test_cap['resources']['max_feature_selection_tests'] = (
        plan['feature_selection_association_tests'] - 1)
    with pytest.raises(ValueError, match='association tests'):
        experiment_plan(under_test_cap, features)


def test_selection_rejects_drop_sources_without_restoring_them(tmp_path, monkeypatch):
    features, rows, labels = _population()
    _policy_artifact(tmp_path, features, rows, labels)
    monkeypatch.chdir(tmp_path)
    config = _experiment('configs/training/feature-selection-policy.json')
    config['features']['drop_sources'] = ['ORIGIN']
    with pytest.raises(ValueError, match='excluded sources are never restored'):
        experiment_plan(config, features)
