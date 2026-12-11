"""Focused guards for the opt-in larger temporal study."""
from collections import Counter
import csv
import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from laia_flights.checkpoint import TrainingJournal, digest, file_digest
from laia_flights.features import load_config
from laia_flights.training import experiment_plan, mean_scores
from laia_flights.training.compact import best_encoding_unique, recipes
from laia_flights.training.compact_data import nested_learning_curve
from laia_flights.training.configuration import load_experiment_config, validate_experiment_config
from scripts.training.local_finalists import (
    _verified_curve_fit, enforce_export_minimum, local_plan, members_by_family_size,
)


def temporal_config():
    return json.loads(Path('configs/training/temporal-large.json').read_text())


def test_learning_curve_summary_uses_the_bundle_canonical_mean():
    members = [
        dict(seed=seed, training_n=50000, training_class_counts={'on_time': 50000},
             scores={'accuracy': accuracy, 'macro_f1': 0.3})
        for seed, accuracy in zip(range(42, 47), [0.5043, 0.5173, 0.5162, 0.5168, 0.5104])
    ]
    summary = members_by_family_size({'50000': {'forest': members}}, [50000])
    assert summary['50000']['forest']['mean_scores'] == mean_scores(
        [member['scores'] for member in members])


def test_temporal_plan_has_exact_cpu_workload_and_requires_auto_retry_budget():
    raw = temporal_config()
    assert local_plan(raw, load_config())[2] == 3738
    raw['resources']['execution']['accelerator'] = 'cpu'
    config = validate_experiment_config(raw)
    _, plan = experiment_plan(config, load_config())
    assert plan['stages'] == dict(screen=1920, tune=384, final=60)
    assert plan['total_fits_upper_bound'] == 2364
    assert plan['seed_candidate_runs'] == 636
    assert plan['final_validation_evaluations'] == 60
    assert plan['full_export_models'] == 20 and plan['vm_candidate_models'] == 4

    raw['resources']['execution']['accelerator'] = 'auto'
    raw['resources']['max_fits'] = 2364
    with pytest.raises(ValueError, match='3738 fits'):
        local_plan(raw, load_config())
    raw['resources']['max_fits'] = 3738
    assert local_plan(raw, load_config())[2] == 3738


def test_fixed_categorical_plan_uses_full_grids_without_feature_search():
    from sklearn.model_selection import ParameterGrid
    from laia_flights.training.compact import policies_for_model

    raw = json.loads(Path('configs/training/temporal-categorical.json').read_text())
    assert local_plan(raw, load_config())[2] == 3186
    assert all(len(ParameterGrid(grid)) == 128
               for grid in raw['compact_search']['parameter_grids'].values())
    raw['resources']['execution']['accelerator'] = 'cpu'
    config = validate_experiment_config(raw)
    catalog = recipes(config, load_config())
    assert len(catalog) == 1
    assert all(f['encoding'] == 'categorical'
               for f in catalog[0]['features'] if f['extract'] != 'identity')
    assert {f['source'] for f in catalog[0]['features']} == {
        'FL_DATE', 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'CRS_DEP_TIME',
        'CRS_ARR_TIME', 'DISTANCE', 'CRS_ELAPSED_TIME'}
    assert {name: policies_for_model(config, name) for name in
            ('lightgbm', 'catboost', 'extra_trees', 'balanced_forest')} == {
        'lightgbm': ['class_weighted'], 'catboost': ['class_balanced'],
        'extra_trees': ['class_weighted'], 'balanced_forest': ['natural']}
    _, plan = experiment_plan(config, load_config())
    assert plan['stages'] == dict(screen=0, baseline=16, tune=2048, final=60)
    assert plan['total_fits_upper_bound'] == 2124
    assert plan['encoding_recipes'] == 1 and 'promoted_encoding_diverse_finalists' not in plan
    assert plan['seed_candidate_runs'] == 576 and plan['final_validation_evaluations'] == 60
    raw['resources']['execution']['accelerator'] = 'auto'
    raw['resources']['max_fits'] = 3185
    with pytest.raises(ValueError, match='3186 fits'):
        local_plan(raw, load_config())


def test_paired_presets_reproduce_released_mixed_recipe_without_retuning():
    from copy import deepcopy
    from laia_flights.training import compact
    from laia_flights.training.baselines import load_baselines
    from laia_flights.training.compact_data import paired_protocol

    manifest = json.loads(Path('configs/finalists/manifest.json').read_text())
    finalist = next(value for value in manifest['finalists'] if value['model'] == 'lightgbm')
    member = next(value for value in finalist['members'] if value['seed'] == finalist['selected_member']['seed'])
    released = member['configuration']['experiment']
    baseline = json.loads(Path('configs/training/paired-phase-a-baseline.json').read_text())
    history = json.loads(Path('configs/training/paired-phase-a-history.json').read_text())
    assert paired_protocol(baseline) == paired_protocol(history)
    assert 'natural_history_features' not in baseline['compact_search']
    assert history['compact_search']['rolling_holdout_history'] is True
    features = load_config()
    specs = []
    for raw in (baseline, history):
        config, _, fits = local_plan(raw, features)
        catalog = load_baselines(config)
        candidates = list(compact.parameters(config, 'lightgbm', catalog))
        assert candidates == [released['model']['parameters']] == [catalog['models']['lightgbm']['parameters']]
        recipe, = compact.recipes(config, features)
        policy, = compact.policies_for_model(config, 'lightgbm')
        spec = compact.make_spec(config, features, 'lightgbm', recipe, policy, candidates[0])
        for key in ('model', 'encoding_recipe', 'imbalance_policy', 'representation', 'numeric_scaling'):
            assert spec[key] == released[key]
        assert spec['name'] == finalist['recipe']
        assert config['validation']['seeds'] == manifest['experiment']['validation']['seeds']
        plan = compact.plan(config, features)
        assert fits == plan['total_fits_upper_bound'] == config['resources']['max_fits'] == 46
        assert plan['seed_candidate_runs'] == config['resources']['max_runs'] == 17
        assert plan['stages'] == dict(screen=0, baseline=8, tune=8, final=30)
        assert plan['final_validation_evaluations'] == 15
        assert plan['vm_candidate_models'] == (0 if raw is history else 1)
        if raw is history:
            assert plan['history_mode'] == 'offline_research'
        cpu = deepcopy(config)
        cpu['resources']['execution']['accelerator'] = 'cpu'
        assert compact.plan(cpu, features)['total_fits_upper_bound'] == 23
        specs.append(spec)
    assert specs[0]['configuration'] == {
        key: value for key, value in member['configuration'].items() if key != 'experiment'}
    assert specs[0]['derived_features'] == released['derived_features']
    added = set(specs[1]['derived_features']) - set(specs[0]['derived_features'])
    assert len(added) == 10 and all(name.startswith('historical_') for name in added)
    assert set(specs[0]['derived_features']) <= set(specs[1]['derived_features'])


@pytest.mark.parametrize('mutate', [
    lambda c: c['temporal_study'].update(learning_curve_sizes=[50000, 100000]),
    lambda c: c['temporal_study'].update(learning_curve_seeds=[42, 43, 44, 45, 47]),
    lambda c: c['validation'].update(seeds=[42, 43, 44, 45, 47]),
    lambda c: c['validation'].update(max_per_split=9000),
    lambda c: c['validation'].update(folds=2),
    lambda c: c['validation'].update(search_protocol='staged'),
    lambda c: c['compact_search']['windows'][0].update(train_end='2022-04-17'),
    lambda c: c['compact_search'].update(final_train_limit=100000),
])
def test_temporal_protocol_rejects_inconsistent_sizes_seeds_caps_or_windows(mutate):
    config = temporal_config()
    mutate(config)
    with pytest.raises((ValueError, ValidationError)):
        validate_experiment_config(config)


def test_learning_curve_samples_are_unique_balanced_and_nested():
    classes = load_config()['classes']
    natural = []
    balanced = []
    for label in classes:
        for i in range(12):
            item = dict(record=dict(FL_DATE='2022-01-01', id=f'{label}-{i}'), label=label)
            balanced.append(item)
            natural.append(item)
    result = nested_learning_curve(
        dict(natural=natural, balanced=balanced), [6, 12, 24], 42, classes)
    def identities(items):
        return {item['record']['id'] for item in items}

    for policy in ('natural', 'balanced'):
        previous = set()
        for cap in [6, 12, 24]:
            items = result[str(cap)][policy]
            assert identities(items) >= previous
            assert len(identities(items)) == len(items)
            previous = identities(items)
    for cap, quota in [(6, 2), (12, 4), (24, 8)]:
        counts = Counter(item['label'] for item in result[str(cap)]['balanced'])
        assert counts == {label: quota for label in classes}
        assert result[str(cap)]['balanced_class_quota'] == quota


def test_diverse_promotions_choose_at_most_one_policy_per_encoding():
    catalog = recipes(load_experiment_config('configs/training/temporal-large.json'), load_config())
    grouped = []
    for index, recipe in enumerate(catalog[:3]):
        for policy, score in [('natural', .9 - index * .1), ('class_weighted', .8 - index * .1),
                              ('class_balanced', .7 - index * .1)]:
            grouped.append(dict(spec=dict(name=f'{index}/{policy}', encoding_recipe={
                key: recipe[key] for key in ('calendar', 'departure', 'arrival')},
                imbalance_policy=policy), status='evaluated',
                scores=dict(macro_f1=score, delay_precision=.5, severe_recall=.5)))
    selected = best_encoding_unique(grouped, 3)
    assert len(selected) == 3
    assert len({digest(value['spec']['encoding_recipe']) for value in selected}) == 3
    assert [value['spec']['imbalance_policy'] for value in selected] == ['natural'] * 3


def test_completed_learning_curve_task_resumes_by_size_and_verifies_path_config(tmp_path):
    output = tmp_path / 'curve'
    artifact = output / 'diagnostics' / 'learning_curve' / 'models' / '50000' / 'forest-seed-42.joblib'
    expected_config = {'experiment': {'seed': 42}}
    calls = []
    identity = {'config': digest(expected_config), 'source': 'fixture'}
    task = dict(size=50000, family='forest', seed=42, training_hash='train', validation_hash='valid')
    with TrainingJournal(output, identity) as journal:
        artifact.parent.mkdir(parents=True)
        artifact.write_bytes(b'verified fitted artifact')
        value = dict(sha256=file_digest(artifact),
                     artifact_path='diagnostics/learning_curve/models/50000/forest-seed-42.joblib',
                     configuration=expected_config, parameters={'max_depth': 4})
        expected_path = value['artifact_path']
        assert _verified_curve_fit(output, value, {'max_depth': 4}, expected_config, expected_path)
        assert not _verified_curve_fit(output, dict(value, artifact_path='blobs/elsewhere'),
                                       {'max_depth': 4}, expected_config, expected_path)
        assert not _verified_curve_fit(output, value, {'max_depth': 4}, {'experiment': {'seed': 43}}, expected_path)
        journal.task('learning_curve_refit', task, lambda: calls.append('fit') or value,
                     verify=lambda saved: _verified_curve_fit(output, saved, {'max_depth': 4},
                                                              expected_config, expected_path))
    with TrainingJournal(output, identity, resume=True) as journal:
        journal.task('learning_curve_refit', task, lambda: pytest.fail('Repeated completed fit'),
                     verify=lambda saved: _verified_curve_fit(output, saved, {'max_depth': 4},
                                                              expected_config, expected_path))
        journal.task('learning_curve_refit', dict(task, size=100000),
                     lambda: calls.append('larger') or value)
    assert calls == ['fit', 'larger']
    changed_config = {'experiment': {'seed': 43}}
    with TrainingJournal(output, identity, resume=True) as journal:
        journal.task('learning_curve_refit', task,
            lambda: calls.append('changed-config') or dict(value, configuration=changed_config),
            verify=lambda saved: _verified_curve_fit(output, saved, {'max_depth': 4},
                                                      changed_config, expected_path))
        assert journal.counts['invalidated_tasks'] == 1
    alternate_path = 'diagnostics/learning_curve/models/50000/forest-seed-43.joblib'
    alternate_file = output / alternate_path
    with TrainingJournal(output, identity, resume=True) as journal:
        def relocated_artifact():
            alternate_file.write_bytes(b'changed path artifact')
            relocated = dict(value, sha256=file_digest(alternate_file),
                             artifact_path=alternate_path, configuration=changed_config)
            calls.append('changed-path')
            return relocated

        journal.task('learning_curve_refit', task, relocated_artifact,
            verify=lambda saved: _verified_curve_fit(output, saved, {'max_depth': 4},
                                                      changed_config, alternate_path))
        assert journal.counts['invalidated_tasks'] == 1
    assert calls == ['fit', 'larger', 'changed-config', 'changed-path']


def test_validation_minimum_is_applied_only_to_predesignated_export_size():
    minimum = {'macro_f1': .7}
    enforce_export_minimum({'macro_f1': .1}, 50000, 200000, minimum, 'forest')
    enforce_export_minimum({'macro_f1': .8}, 200000, 200000, minimum, 'forest')
    with pytest.raises(ValueError, match='export size'):
        enforce_export_minimum({'macro_f1': .6}, 200000, 200000, minimum, 'forest')


@pytest.mark.parametrize('fixed', [False, True])
def test_temporal_export_fits_all_curves_and_resumes_verified_work(tmp_path, monkeypatch, fixed):
    from copy import deepcopy
    from laia_flights import training
    from laia_flights.training import baselines
    from laia_flights.training import compact
    from laia_flights.training import staged
    from laia_flights.training.evaluation import evaluate as actual_evaluate
    from scripts.training import local_finalists
    from scripts.training.finalist_contract import validate_bundle

    raw = temporal_config()
    # Preserve the original three-family export/resume regression independently of the current preset.
    legacy = json.loads(Path('configs/training/compact.json').read_text())
    raw['models'] = legacy['models']
    raw['baseline_catalog_version'] = 1
    raw['compact_search']['parameter_grids'] = legacy['compact_search']['parameter_grids']
    raw['compact_search'].pop('model_imbalance_policies')
    raw['resources']['execution']['enabled'] = False
    catalog = deepcopy(baselines.load_baselines())
    for family in ('forest', 'xgboost', 'lightgbm'):
        catalog['models'][family]['parameters']['n_estimators'] = 1
    monkeypatch.setattr(baselines, 'load_baselines', lambda config=None: catalog)
    monkeypatch.setattr(compact, 'load_baselines', lambda config=None: catalog)
    monkeypatch.setattr(staged, 'load_baselines', lambda config=None: catalog)

    path = tmp_path / 'flights.csv'
    fields = ['FL_DATE', 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'CRS_DEP_TIME',
              'CRS_ARR_TIME', 'CRS_ELAPSED_TIME', 'DISTANCE', 'ARR_DELAY', 'CANCELLED', 'DIVERTED']
    labels = [('on_time', 0, 24), ('moderate_delay', 25, 8), ('severe_delay', 70, 4)]
    rows = []

    def add_rows(day, amount_by_label):
        serial = 0
        for label, delay, amount in amount_by_label:
            for _ in range(amount):
                rows.append(dict(FL_DATE=day, OP_UNIQUE_CARRIER='AA' if serial % 2 else 'UA',
                    ORIGIN='JFK' if serial % 2 else 'LAX', DEST='LAX' if serial % 2 else 'JFK',
                    CRS_DEP_TIME=800 + serial % 100, CRS_ARR_TIME=1100 + serial % 100,
                    CRS_ELAPSED_TIME=180, DISTANCE=100 + serial * 3,
                    ARR_DELAY=delay, CANCELLED=0, DIVERTED=0))
                serial += 1

    for month in range(1, 13):
        add_rows(f'2022-{month:02d}-15', labels)
    for day in ('2022-04-20', '2022-07-20', '2022-10-20', '2022-12-20'):
        add_rows(day, labels)
    for index in range(10000):
        label = 'on_time' if index % 10 < 7 else 'moderate_delay' if index % 10 < 9 else 'severe_delay'
        delay = {'on_time': 0, 'moderate_delay': 25, 'severe_delay': 70}[label]
        add_rows('2023-01-15', [(label, delay, 1)])
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    policies = {'forest': 'class_weighted', 'xgboost': 'natural', 'lightgbm': 'class_balanced'}
    if fixed:
        raw['features'].update(date_encodings=['categorical'], clock_encodings=['categorical'])
        raw['compact_search'].update(
            fixed_encoding=dict.fromkeys(('calendar', 'departure', 'arrival'), 'categorical'),
            shortlist=1, model_imbalance_policies={name: [policy] for name, policy in policies.items()})
    baseline_parameters = {family: entry['parameters'] for family, entry in catalog['models'].items()}
    def screened_score(rows, labels, spec, validation, budget, **options):
        policy = policies[spec['model']['name']]
        score = .95 if spec['imbalance_policy'] == policy and spec['model']['parameters'] != baseline_parameters[spec['model']['name']] else (
            .9 if spec['imbalance_policy'] == policy else .3)
        return dict(status='evaluated', folds=[], scores=dict(
            macro_f1=score, delay_precision=.5, severe_recall=.5))

    monkeypatch.setattr(training, 'evaluate_procedure', screened_score)
    evaluate_hashes = []
    def record_evaluation(predictor, records, outcomes):
        evaluate_hashes.append(digest([records, outcomes]))
        return actual_evaluate(predictor, records, outcomes)

    monkeypatch.setattr(local_finalists, 'evaluate', record_evaluation)
    fit_calls = []
    original_fit = training.fit_research
    def capture_fit(records, outcomes, spec):
        fit_calls.append((spec['model']['name'], spec['classifier_seed'],
                          spec['cache_identity']['learning_curve_size'],
                          spec['imbalance_policy'], dict(Counter(outcomes)),
                          spec['cache_identity']['training_population_sha256']))
        return original_fit(records, outcomes, spec)

    real_weights = __import__('sklearn.utils.class_weight', fromlist=['compute_sample_weight']).compute_sample_weight
    weight_calls = []
    def capture_weights(kind, outcomes):
        result = real_weights(kind, outcomes)
        weight_calls.append((list(outcomes), result.copy()))
        return result

    import sklearn.utils.class_weight
    monkeypatch.setattr(sklearn.utils.class_weight, 'compute_sample_weight', capture_weights)
    interrupt_after = 3
    def interrupting_fit(records, outcomes, spec):
        if len(fit_calls) == interrupt_after:
            raise KeyboardInterrupt('resume after three verified learning-curve fits')
        return capture_fit(records, outcomes, spec)

    monkeypatch.setattr(training, 'fit_research', interrupting_fit)
    output = tmp_path / 'run'
    with pytest.raises(KeyboardInterrupt):
        local_finalists.export_finalists([path], output, raw, load_config())
    assert len(fit_calls) == 3

    monkeypatch.setattr(training, 'fit_research', capture_fit)
    manifest = local_finalists.export_finalists([path], output, raw, load_config(), resume=True)
    assert len(fit_calls) == 45
    assert len(evaluate_hashes) == 45 and len(set(evaluate_hashes)) == 1
    assert len(weight_calls) == 15
    assert len(manifest['finalists']) == 3
    assert sum(len(finalist['members']) for finalist in manifest['finalists']) == 15
    assert len(list((output / 'blobs').iterdir())) == 15
    thin = output / manifest['vm_bundle_path']
    assert len(list((thin / 'blobs').iterdir())) == 3
    assert len(list((output / 'diagnostics' / 'learning_curve' / 'models').glob('*/*.joblib'))) == 30
    state = json.loads((output / 'run_state.json').read_text())
    assert state['reused_tasks'] >= 6
    cache = json.loads((output / 'cache.json').read_text())
    assert cache['prepared_misses'] == 42 and cache.get('prepared_hits', 0) == 0

    for family, seed, size, policy, counts, population_hash in fit_calls:
        assert family in policies and policy == policies[family]
        assert size in raw['temporal_study']['learning_curve_sizes']
        assert len(population_hash) == 64
        if policy == 'class_balanced':
            assert len(set(counts.values())) == 1
        elif policy == 'natural' or policy == 'class_weighted':
            assert counts == {'on_time': 384, 'moderate_delay': 128, 'severe_delay': 64}
    assert len({(family, size, seed) for family, seed, size, *_ in fit_calls}) == 45
    for family in policies:
        for size in raw['temporal_study']['learning_curve_sizes']:
            hashes = {population_hash for model, _, cap, _, _, population_hash in fit_calls
                      if model == family and cap == size}
            assert len(hashes) == 1
    assert {family for family, *_ in fit_calls} == set(policies)
    for outcomes, weights in weight_calls:
        counts = Counter(outcomes)
        assert counts == {'on_time': 384, 'moderate_delay': 128, 'severe_delay': 64}
        total = len(outcomes)
        for label, count in counts.items():
            observed = {weights[index] for index, value in enumerate(outcomes) if value == label}
            assert len(observed) == 1
            assert next(iter(observed)) == pytest.approx(total / (3 * count))
    assert json.loads((output / 'learning_curve.json').read_text())['evaluation_population']['n'] == 10000
    validate_bundle(manifest, output / 'blobs', raw, load_config())
    validate_bundle(json.loads((thin / 'manifest.json').read_text()), thin / 'blobs', raw, load_config())
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    prepared = tmp_path / 'prepared'
    staged = prepare_bundle(tmp_path, 'run/manifest.json', prepared, load_config())
    assert staged['finalists'] == manifest['finalists'] and staged['artifact_scope'] == 'selected_only'
    assert 'learning_curve_sha256' not in staged
    assert {path.name for path in prepared.iterdir()} == {
        'manifest.json', 'experiment.json', 'validation.json', 'selection.json', 'blobs'}
    assert {path.name for path in (prepared / 'blobs').iterdir()} == {
        finalist['selected_member']['sha256'] for finalist in manifest['finalists']}
