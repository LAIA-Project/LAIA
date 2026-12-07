"""Independent subset oracle and exact frozen-feature contract integration."""
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path

import pytest

from laia_flights.features import extract_rows, input_fields, load_config
from laia_flights.features.ablation import candidate_features, count_subsets, feature_subsets
from laia_flights.training.configuration import configurations, validate_experiment_config
from scripts.training.local_finalists import local_plan


def feature(name, part, encoding='numeric', source='FL_DATE', **kwargs):
    return dict(name=name, source=source, extract=part, encoding=encoding, **kwargs)


def experiment(candidates=None):
    config = json.loads(Path('configs/training/notebook.json').read_text())
    config['models'] = [dict(name='tree', parameters={'max_depth': 2},
                            search=dict(enabled=True, param_grid={'min_samples_leaf': [1, 2]}))]
    config['features'].pop('source_sets')
    config['features'].update(date_encodings=['numeric', 'categorical', 'cyclic'],
                              clock_encodings=['numeric', 'categorical', 'cyclic'],
                              derived_ablation={'enabled': True})
    if candidates is not None:
        config['features']['derived_ablation']['candidates'] = candidates
    config['resources'].update(max_runs=1000, max_fits=10000)
    return config


def test_exhaustive_search_matches_independent_semantic_oracle():
    candidates = [feature('numeric_weekday', 'weekday'),
                  feature('categorical_weekday', 'weekday_name', 'categorical'),
                  feature('cyclic_weekday', 'weekday', 'cyclic', period=7, offset=1),
                  feature('month', 'month'),
                  feature('hour', 'hour', source='CRS_DEP_TIME'),
                  feature('minute', 'minute', source='CRS_DEP_TIME'),
                  feature('cyclic_clock', 'minutes_since_midnight', 'cyclic',
                          source='CRS_DEP_TIME', period=1440, offset=0)]
    expected = set()
    # Oracle deliberately does not call production conflict/grouping helpers.
    for size in range(1, len(candidates) + 1):
        for choice in combinations([item['name'] for item in candidates], size):
            names = set(choice)
            if len(names & {'numeric_weekday', 'categorical_weekday', 'cyclic_weekday'}) > 1:
                continue
            if 'cyclic_clock' in names and names & {'hour', 'minute'}:
                continue
            expected.add(frozenset(names))
    actual = [frozenset(item['name'] for item in subset) for subset in feature_subsets(candidates)]
    assert set(actual) == expected
    assert len(actual) == len(expected) == count_subsets(candidates) == 39
    assert frozenset({'month', 'minute'}) in actual  # Not a ranked prefix.
    assert frozenset({'hour', 'minute'}) in actual
    assert list(feature_subsets(candidates)) == list(feature_subsets(candidates))


def test_all_representations_have_exact_count_and_do_not_rank_sources():
    config = experiment()
    before = deepcopy(config)
    catalog = candidate_features(config['features'], load_config())
    assert len(catalog) == 28
    # Five identities, three calendar quantities, two local clocks. Per clock:
    # (absent/numeric/categorical/cyclic hour)*(same four minute choices)
    # plus a standalone cyclic time = 17 choices.
    assert count_subsets(catalog) == 2**5 * 4**3 * 17**2 - 1 == 591871
    assert config == before


def test_planner_rejects_full_catalog_before_expansion(monkeypatch):
    import laia_flights.training.configuration as module
    config = validate_experiment_config(experiment())
    monkeypatch.setattr(module, 'feature_subsets', lambda *args: pytest.fail('Expanded oversized grid'))
    with pytest.raises(ValueError, match='591871 valid feature subsets.*before subset expansion'):
        local_plan(config, load_config())
    config['resources']['max_runs'] = 10**9
    with pytest.raises(ValueError, match='fold fits.*before subset expansion'):
        local_plan(config, load_config())


@pytest.mark.parametrize('source,prefix', [('CRS_DEP_TIME', 'departure'), ('CRS_ARR_TIME', 'arrival')])
def test_automatic_clock_subsets_match_independent_oracle(source, prefix):
    catalog = candidate_features(experiment()['features'], load_config())
    clock = [item for item in catalog if item['source'] == source]
    hours = {f'{encoding}_{prefix}_hour' for encoding in ['numeric', 'categorical', 'cyclic']}
    minutes = {f'{encoding}_{prefix}_minute' for encoding in ['numeric', 'categorical', 'cyclic']}
    whole = f'cyclic_{prefix}_time'
    expected = set()
    for size in range(1, len(clock) + 1):
        for choice in combinations([item['name'] for item in clock], size):
            names = set(choice)
            if len(names & hours) > 1 or len(names & minutes) > 1:
                continue
            if whole in names and len(names) != 1:
                continue
            expected.add(frozenset(names))
    actual = [frozenset(item['name'] for item in subset) for subset in feature_subsets(clock)]
    assert len(clock) == 7
    assert len(actual) == len(set(actual)) == count_subsets(clock) == 16
    assert set(actual) == expected
    assert frozenset({f'cyclic_{prefix}_hour', f'cyclic_{prefix}_minute'}) in actual
    assert frozenset({f'cyclic_{prefix}_hour', f'categorical_{prefix}_minute'}) in actual


@pytest.mark.parametrize('source,prefix', [('CRS_DEP_TIME', 'departure'), ('CRS_ARR_TIME', 'arrival')])
def test_automatic_cyclic_clock_parts_extract_distinct_atomic_cycles(source, prefix):
    import math
    from laia_flights.features.ablation import subset_config
    catalog = candidate_features(experiment()['features'], load_config())
    parts = [item for item in catalog if item['source'] == source and
             item['encoding'] == 'cyclic' and item['extract'] in {'hour', 'minute'}]
    assert {(item['extract'], item['period'], item['offset']) for item in parts} == {
        ('hour', 24, 0), ('minute', 60, 0)}
    config = subset_config(load_config(), parts)
    rows = extract_rows([{source: time} for time in [0, 800, 855, 1915, 815, 2359]], config)
    expected_names = {f'cyclic_{prefix}_{part}_{axis}'
                      for part in ['hour', 'minute'] for axis in ['sin', 'cos']}
    assert all(set(row) == expected_names for row in rows)
    for row, time in zip(rows, [0, 800, 855, 1915, 815, 2359]):
        hour, minute = divmod(time, 100)
        for part, value, period in [('hour', hour, 24), ('minute', minute, 60)]:
            assert row[f'cyclic_{prefix}_{part}_sin'] == pytest.approx(math.sin(2 * math.pi * value / period))
            assert row[f'cyclic_{prefix}_{part}_cos'] == pytest.approx(math.cos(2 * math.pi * value / period))
    for axis in ['sin', 'cos']:
        assert rows[1][f'cyclic_{prefix}_hour_{axis}'] == rows[2][f'cyclic_{prefix}_hour_{axis}']
        assert rows[3][f'cyclic_{prefix}_minute_{axis}'] == rows[4][f'cyclic_{prefix}_minute_{axis}']


def test_clock_parts_respect_declared_encodings_and_explicit_catalog():
    config = experiment()
    config['features']['clock_encodings'] = ['numeric', 'categorical']
    catalog = candidate_features(config['features'], load_config())
    assert not any(item['encoding'] == 'cyclic' and item['source'] in {'CRS_DEP_TIME', 'CRS_ARR_TIME'}
                   for item in catalog)
    config['features']['clock_encodings'] = ['cyclic']
    catalog = candidate_features(config['features'], load_config())
    assert len([item for item in catalog if item['source'] in {'CRS_DEP_TIME', 'CRS_ARR_TIME'}]) == 6
    config['features']['derived_ablation']['candidates'] = [feature('month', 'month')]
    assert candidate_features(config['features'], load_config()) == [feature('month', 'month')]


def test_exhaustive_example_crosses_each_subset_with_all_projection_arms():
    example = json.loads(Path('configs/training/ablations/exhaustive.json').read_text())
    expected = {('none', 'numeric'), ('pca', 'numeric'), ('pca', 'all'),
                ('lda', 'numeric'), ('lda', 'all')}
    assert {(item['kind'], item['scope']) for item in example['representations']} == expected
    assert all(item['components'] == .95 for item in example['representations'] if item['kind'] == 'pca')
    assert all(item['components'] == 2 for item in example['representations'] if item['kind'] == 'lda')
    config = experiment([feature('month', 'month'), feature('weekday', 'weekday')])
    config['representations'] = example['representations']
    _, specs, fits = local_plan(config, load_config())
    assert len(specs) == 3 * 5
    assert fits == 3 * 5 * 5 * 5 * 7 + 5 * 7
    assert len({spec['name'] for spec in specs}) == len(specs)
    for subset in [{'month'}, {'weekday'}, {'month', 'weekday'}]:
        assert {(spec['representation']['kind'], spec['representation']['scope'])
                for spec in specs if set(spec['derived_features']) == subset} == expected


@pytest.mark.parametrize('representation', json.loads(
    Path('configs/training/ablations/exhaustive.json').read_text())['representations'],
    ids=lambda item: item['kind'] + '-' + item['scope'])
def test_derived_projection_is_fold_fitted_and_preserved_in_artifact(representation, tmp_path):
    import joblib
    import numpy as np
    from laia_flights.training.configuration import fit_research
    from laia_flights.serving.api import create_app

    config = experiment([feature('distance', 'identity', source='DISTANCE'),
        feature('cyclic_hour', 'hour', 'cyclic', source='CRS_DEP_TIME', period=24, offset=0),
        feature('carrier', 'identity', 'categorical', source='OP_UNIQUE_CARRIER')])
    config['representations'] = [representation]
    _, specs, _ = local_plan(config, load_config())
    spec = next(item for item in specs if len(item['derived_features']) == 3)
    records = [dict(DISTANCE=100 + 100 * (i % 3) + 3 * (i // 3),
                    CRS_DEP_TIME=100 * (6 + 3 * (i % 3) + (i // 3) % 2),
                    OP_UNIQUE_CARRIER='AA' if i % 2 else 'UA') for i in range(60)]
    labels = [load_config()['classes'][i % 3] for i in range(60)]
    predictor = fit_research(records, labels, spec)
    transform = predictor.estimator.steps[0][1]
    assert predictor.config['experiment']['representation'] == representation
    scaler_before = deepcopy(transform.base_.scaler_.__dict__)
    vocabulary_before = deepcopy(transform.base_.encoder_.vocabulary_)
    projection_before = deepcopy(transform.projection_.__dict__) if transform.projection_ is not None else None
    request = [dict(records[0], DISTANCE=1000000, OP_UNIQUE_CARRIER='ZZ')]
    expected = list(predictor.predict(request))
    assert transform.base_.encoder_.vocabulary_ == vocabulary_before
    for name, value in scaler_before.items():
        assert np.array_equal(transform.base_.scaler_.__dict__[name], value)
    if projection_before is not None:
        for name, value in projection_before.items():
            assert np.array_equal(transform.projection_.__dict__[name], value)
        matrix = transform.transform(extract_rows(records, predictor.config))
        if representation['scope'] == 'all' and representation['kind'] == 'lda':
            assert matrix.shape[1] <= 2
    path = tmp_path / 'predictor.joblib'
    joblib.dump(predictor, path)
    restored = joblib.load(path)  # Only this freshly fitted synthetic artifact.
    assert restored.config == predictor.config
    assert list(restored.predict(request)) == expected
    response = create_app(restored).test_client().post('/classify', json={'instances': request})
    assert response.status_code == 200 and response.json['classifications'] == expected


@pytest.mark.parametrize('kind', ['pca', 'lda'])
def test_numeric_projection_without_numeric_features_is_reported_as_failed(kind):
    from laia_flights.training import FitBudget, evaluate_procedure
    config = experiment([feature('carrier', 'identity', 'categorical', source='OP_UNIQUE_CARRIER')])
    config['representations'] = [dict(kind=kind, scope='numeric', components=.95 if kind == 'pca' else 2)]
    config, specs, _ = local_plan(config, load_config())
    records = [dict(FL_DATE=f'2022-01-{day:02d}', OP_UNIQUE_CARRIER='AA')
               for day in range(1, 25) for _ in range(3)]
    labels = load_config()['classes'] * 24
    report = evaluate_procedure(records, labels, specs[0], config['validation'],
                               FitBudget(config['resources'], config['resources']))
    assert report['status'] == 'failed'
    trials = report['folds'][0]['search']['candidates']
    assert len(trials) == 2
    assert all(trial['status'] == 'failed' and 'no nonconstant numeric inputs' in trial['reason']
               for trial in trials)


@pytest.mark.parametrize('bad', [
    [feature('late', 'identity', source='ARR_DELAY')],
    [feature('illegal', 'weekday', source='DISTANCE')],
    [feature('bad_period', 'weekday', 'cyclic', period=0, offset=1)],
    [feature('same', 'weekday'), feature('same', 'month')],
    [feature('weekday_a', 'weekday'), feature('weekday_b', 'weekday')],
    [feature('cat_a', 'weekday', 'categorical'), feature('cat_b', 'weekday_name', 'categorical')],
])
def test_invalid_or_duplicate_candidate_is_rejected(bad):
    from jsonschema import ValidationError
    with pytest.raises((ValueError, ValidationError)):
        list(configurations(validate_experiment_config(experiment(bad)), load_config()))


def test_legacy_source_filter_and_ranked_selector_cannot_restrict_ablation():
    for change in ['source_sets', 'drop_sources', 'ranked']:
        config = experiment()
        if change == 'source_sets':
            config['features'][change] = [['DISTANCE']]
        elif change == 'drop_sources':
            config['features'][change] = ['DISTANCE']
        else:
            config['feature_selection'] = dict(enabled=True,
                policy_path='configs/training/policies/feature-selection-policy.json')
            config['resources']['max_feature_selection_tests'] = 1
        with pytest.raises(ValueError, match='Derived ablations require'):
            validate_experiment_config(config)


def test_only_selected_derived_features_are_extracted_and_pairs_stay_atomic():
    config = validate_experiment_config(experiment([
        feature('weekday', 'weekday'), feature('cyclic_weekday', 'weekday', 'cyclic', period=7, offset=1),
        feature('month', 'month')]))
    _, specs, fits = local_plan(config, load_config())
    assert len(specs) == 5
    assert fits == 5 * 5 * 5 * 7 + 5 * 7 == 910
    row = dict(FL_DATE='2022-05-04')
    for spec in specs:
        assert input_fields(spec['configuration']) == ['FL_DATE']
        actual = extract_rows([row], spec['configuration'])[0]
        names = set(spec['derived_features'])
        expected = names - {'cyclic_weekday'}
        if 'cyclic_weekday' in names:
            expected |= {'cyclic_weekday_sin', 'cyclic_weekday_cos'}
        assert set(actual) == expected
        assert not {'weekday', 'cyclic_weekday'} <= names


def test_output_name_collision_is_not_a_valid_subset():
    candidates = [feature('clock', 'weekday', 'cyclic', period=7, offset=1),
                  feature('clock_sin', 'month')]
    assert count_subsets(candidates) == 2
    assert all(len(subset) == 1 for subset in feature_subsets(candidates))


def test_chronological_export_contract_and_serving_round_trip(tmp_path, monkeypatch):
    import csv
    import joblib
    from laia_flights import training
    from laia_flights.serving.api import create_app
    from scripts.training import local_finalists
    from scripts.training.finalist_contract import validate_bundle

    config = experiment([feature('weekday', 'weekday'),
        feature('cyclic_weekday', 'weekday', 'cyclic', period=7, offset=1)])
    features = load_config()
    path = tmp_path / 'development.csv'
    rows = [dict(FL_DATE=f'{month}-{day:02d}', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK', DEST='LAX',
                 CRS_DEP_TIME=800, CRS_ARR_TIME=1100, CRS_ELAPSED_TIME=180, DISTANCE=500,
                 ARR_DELAY=delay, CANCELLED=0, DIVERTED=0)
            for month in ['2022-01', '2022-04', '2022-08', '2023-02']
            for day in range(1, 9) for delay in (0, 25, 70)]
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    fit, evaluate = training.fit_research, local_finalists.evaluate
    observed = set()

    def train_only(records, labels, spec):
        assert all(row['FL_DATE'].startswith('2022-') for row in records)
        assert len(spec['derived_features']) == 1
        observed.add(spec['model']['parameters']['min_samples_leaf'])
        return fit(records, labels, spec)

    def validation_only(predictor, records, labels):
        assert all('2023-01-01' <= row['FL_DATE'] < '2023-10-01' for row in records)
        return evaluate(predictor, records, labels)

    monkeypatch.setattr(training, 'fit_research', train_only)
    monkeypatch.setattr(local_finalists, 'evaluate', validation_only)
    output = tmp_path / 'bundle'
    manifest = local_finalists.export_finalists([path], output, config, features)
    assert observed == {1, 2}
    validate_bundle(manifest, output / 'blobs', config, features)
    assert len(manifest['finalists'][0]['members']) == 5
    trials = json.loads((output / 'training.json').read_text())
    assert len(trials) == 2
    assert all(len(item) == 5 for item in trials.values())
    member = manifest['finalists'][0]['members'][0]
    predictor = joblib.load(output / 'blobs' / member['sha256'])  # Fresh test-owned artifact.
    profile = predictor.config['profiles'][predictor.config['active_profile']]
    assert len(profile) == 1
    request = [dict(FL_DATE='2023-02-01', DISTANCE='unused field')]
    response = create_app(predictor).test_client().post('/classify', json={'instances': request})
    assert response.status_code == 200
    assert response.json['classifications'] == list(predictor.predict(request))
    changed = deepcopy(manifest)
    changed['finalists'][0]['members'][0]['configuration']['profiles']['derived_ablation'][0]['name'] = 'tampered'
    with pytest.raises(ValueError, match='pipeline configuration differs'):
        validate_bundle(changed, output / 'blobs', config, features)
