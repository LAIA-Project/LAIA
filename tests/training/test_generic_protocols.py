"""Model-compatible protocol configuration and native frozen preprocessing."""
from copy import deepcopy
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from laia_flights.cache import TrainingCache, training_cache, training_fit
from laia_flights.features import extract_rows, load_config
from laia_flights.training import experiment_plan
from laia_flights.training.baselines import load_baselines
from laia_flights.training.compact import make_spec, parameters, recipes, verify_spec
from laia_flights.training.configuration import (
    NativeCategoricalRepresentation, ResearchRepresentation, configurations,
    fit_research, gaussian_diagnostics, validate_experiment_config,
)
from tests.models.test_research_experiments import data


def generic_config():
    config = json.loads(Path('configs/training/compact.json').read_text())
    config['baseline_catalog_version'] = 2
    config['models'] = [dict(name=name, parameters={}) for name in ('knn', 'catboost', 'balanced_forest')]
    config['validation'].update(seeds=[11, 13, 17], folds=3, max_per_split=120)
    config['compact_search']['windows'].append(dict(
        train_start='2022-01-01', train_end='2022-12-16',
        validation_start='2022-12-16', validation_end='2023-01-01'))
    config['compact_search'].update(shortlist=1, final_train_limit=120,
        window_train_limit=90, window_validation_limit=36,
        model_imbalance_policies={'knn': ['natural', 'class_balanced'], 'balanced_forest': ['natural']},
        parameter_grids={'knn': {'n_neighbors': [1, 3, 5]},
                         'catboost': {'depth': list(range(2, 11))},
                         'balanced_forest': {'max_depth': [4, 8]}})
    config['resources'].update(max_runs=1000, max_fits=2000)
    config['resources']['execution']['enabled'] = False
    return config


def test_generic_plan_counts_compatible_policies_arbitrary_windows_seeds_and_larger_grid():
    config = validate_experiment_config(generic_config())
    _, plan = experiment_plan(config, load_config())
    assert plan['stages'] == dict(screen=864, tune=42, final=9)
    assert plan['seed_candidate_runs'] == 311
    assert plan['final_validation_evaluations'] == 9
    assert len(parameters(config, 'catboost')) == 9
    spec = make_spec(config, load_config(), 'balanced_forest', recipes(config, load_config())[0],
                     'natural', load_baselines(config)['models']['balanced_forest']['parameters'])
    assert 'Per-tree balanced sampling' in spec['intrinsic_balancing']
    verify_spec(spec, config, load_config())
    altered = deepcopy(spec)
    del altered['intrinsic_balancing']
    with pytest.raises(ValueError, match='complete frozen'):
        verify_spec(altered, config, load_config())


@pytest.mark.parametrize('change,match', [
    (lambda c: c.pop('baseline_catalog_version'), 'catalog_version'),
    (lambda c: c['compact_search']['model_imbalance_policies'].pop('knn'), 'class_weighted'),
    (lambda c: c['compact_search']['model_imbalance_policies'].update(balanced_forest=['class_balanced']), 'balances internally'),
    (lambda c: c['representations'].append(dict(kind='pca', scope='all', components=2)), 'projection'),
    (lambda c: c['resources'].update(max_fits=1), 'fit budget'),
    (lambda c: c['compact_search']['model_imbalance_policies'].update(tree=['natural']), 'selected models'),
    (lambda c: c['validation'].update(seeds=[11]), 'two seeds'),
])
def test_incompatible_requests_are_rejected_not_omitted(change, match):
    config = generic_config()
    change(config)
    with pytest.raises(ValueError, match=match):
        validate_experiment_config(config)


def test_conditional_grids_are_lazy_and_reject_overlapping_branches():
    config = generic_config()
    config['compact_search']['parameter_grids']['knn'] = [
        {'n_neighbors': [1, 3], 'weights': ['uniform']},
        {'n_neighbors': [5], 'weights': ['distance']},
    ]
    config = validate_experiment_config(config)
    assert [(p['n_neighbors'], p['weights']) for p in parameters(config, 'knn')] == [
        (1, 'uniform'), (3, 'uniform'), (5, 'distance')]
    config['compact_search']['parameter_grids']['knn'].append({'n_neighbors': [1], 'weights': ['uniform']})
    with pytest.raises(ValueError, match='duplicate parameter'):
        validate_experiment_config(config)


def test_resume_identity_binds_the_selected_catalog_not_only_the_legacy_file(tmp_path, monkeypatch):
    from laia_flights.checkpoint import file_digest, run_identity
    from laia_flights.training import baselines

    legacy = tmp_path / 'model-baselines.json'
    modern = tmp_path / 'model-baselines-v2.json'
    legacy.write_text('legacy reference')
    modern.write_text('native model reference')
    monkeypatch.setattr(baselines, 'CATALOG', legacy)
    first = run_identity([], generic_config(), load_config())
    assert first['baseline_catalog_sha256'] == file_digest(modern)
    modern.write_text('changed native model reference')
    second = run_identity([], generic_config(), load_config())
    assert first['baseline_catalog_sha256'] != second['baseline_catalog_sha256']


def test_temporal_settings_accept_other_models_and_a_nonlargest_export_cap():
    config = generic_config()
    config['temporal_study'] = dict(learning_curve_sizes=[30, 60, 120],
        learning_curve_seeds=[11, 13, 17], export_size=60, validation_sample_size=120)
    config = validate_experiment_config(config)
    _, plan = experiment_plan(config, load_config())
    assert plan['stages']['final'] == 27
    assert plan['full_export_models'] == 9
    assert plan['learning_curve_sizes'] == [30, 60, 120]
    config['compact_search']['final_train_limit'] = 60
    with pytest.raises(ValueError, match='reservoir'):
        validate_experiment_config(config)


def test_staged_uses_configured_final_folds_seeds_and_new_catalog_families():
    config = json.loads(Path('configs/training/ablations/staged.json').read_text())
    config['baseline_catalog_version'] = 2
    config['models'] = [dict(name=name, parameters={}) for name in ('catboost', 'extra_trees', 'balanced_forest')]
    config['representations'] = [dict(kind='none', scope='numeric')]
    config['validation'].update(seeds=[11, 13], folds=3)
    config['staged_search']['confirmation_seeds'] = [11]
    config = validate_experiment_config(config)
    _, plan = experiment_plan(config, load_config())
    assert plan['stages']['final'] == 6
    assert plan['stages']['confirm'] == 27
    assert plan['final_seeds'] == [11, 13]


def test_generic_temporal_exports_and_prepares_native_and_intrinsic_models(tmp_path, monkeypatch):
    from laia_flights import training
    from laia_flights.training import baselines, compact
    from scripts.training.finalist_contract import validate_bundle
    from scripts.training.local_finalists import export_finalists
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    from tests.training.test_compact_search import compact_inputs

    config, path, output = compact_inputs.__wrapped__(tmp_path)
    config['baseline_catalog_version'] = 2
    config['models'] = [dict(name=name, parameters={}) for name in ('catboost', 'balanced_forest')]
    config['validation'].update(seeds=[11, 13], max_per_split=36)
    config['compact_search'].update(final_train_limit=120, shortlist=1,
        model_imbalance_policies={'balanced_forest': ['natural']},
        parameter_grids={'catboost': {}, 'balanced_forest': {}})
    config['temporal_study'] = dict(learning_curve_sizes=[60, 90, 120],
        learning_curve_seeds=[11, 13], export_size=90, validation_sample_size=36)
    catalog = deepcopy(load_baselines(config))
    catalog['models']['catboost']['parameters']['iterations'] = 3
    catalog['models']['balanced_forest']['parameters']['n_estimators'] = 2
    monkeypatch.setattr(baselines, 'load_baselines', lambda config=None: catalog)
    monkeypatch.setattr(compact, 'load_baselines', lambda config=None: catalog)

    def screened(rows, labels, spec, validation, budget, **options):
        preferred = 'class_weighted' if spec['model']['name'] == 'catboost' else 'natural'
        return dict(status='evaluated', folds=[], scores=dict(
            macro_f1=.9 if spec['imbalance_policy'] == preferred else .1,
            delay_precision=.5, severe_recall=.5))

    monkeypatch.setattr(training, 'evaluate_procedure', screened)
    manifest = export_finalists([path], output, config, load_config())
    validate_bundle(manifest, output / 'blobs', config, load_config())
    curve = json.loads((output / 'learning_curve.json').read_text())
    for cap, groups in curve['sizes'].items():
        assert all(member['training_n'] == int(cap) for group in groups.values() for member in group['members'])
    assert manifest['seeds'] == [11, 13]
    assert len(list((output / 'blobs').iterdir())) == 4
    assert len(list((output / 'diagnostics' / 'learning_curve' / 'models').glob('*/*.joblib'))) == 8
    thin = output / manifest['vm_bundle_path']
    validate_bundle(json.loads((thin / 'manifest.json').read_text()), thin / 'blobs', config, load_config())
    prepared = tmp_path / 'reviewed'
    staged = prepare_bundle(tmp_path, 'run/manifest.json', prepared, load_config())
    assert staged['artifact_scope'] == 'selected_only'
    assert len(list((prepared / 'blobs').iterdir())) == 2
    assert staged['experiment']['baseline_catalog_version'] == 2
    for finalist in staged['finalists']:
        for member in finalist['members']:
            if finalist['model'] == 'catboost':
                assert member['configuration']['experiment']['input_backend'] == 'native_categorical'
            else:
                assert 'intrinsic_balancing' in member['configuration']['experiment']


@pytest.mark.parametrize('projection', ['none', 'pca', 'lda'])
def test_native_catboost_freezes_categories_transforms_and_class_order(tmp_path, projection):
    rows, labels = data.__wrapped__()
    config = generic_config()
    config['models'] = [dict(name='catboost', parameters={'iterations': 3, 'depth': 2})]
    config['validation']['search_protocol'] = 'nested'
    del config['compact_search']
    config['representations'] = [dict(kind=projection, scope='numeric', **(
        {'components': 2} if projection != 'none' else {}))]
    settings = next(configurations(config, load_config()))
    predictor = fit_research(rows[:216], labels[:216], settings)
    transformer = predictor.estimator.steps[0][1]
    assert isinstance(transformer, NativeCategoricalRepresentation)
    assert transformer.base_.encoder_ is None
    before = joblib.hash(transformer)
    inputs = [rows[216], dict(rows[217], ORIGIN='ZZZ', OP_UNIQUE_CARRIER='ZZ')]
    prepared = transformer.transform(extract_rows(inputs, predictor.config))
    assert isinstance(prepared, pd.DataFrame)
    assert prepared['origin'].tolist() == ['JFK', 'ZZZ']
    predicted = list(predictor.predict(inputs))
    probabilities = predictor.predict_proba(inputs)
    assert np.asarray(probabilities).shape == (2, 3)
    assert np.asarray(probabilities).sum(axis=1) == pytest.approx([1, 1])
    assert joblib.hash(transformer) == before
    path = tmp_path / 'native.joblib'
    joblib.dump(predictor, path)
    restored = joblib.load(path)
    assert list(restored.predict(inputs)) == predicted
    assert np.allclose(restored.predict_proba(inputs), probabilities)
    assert restored.config['experiment']['input_backend'] == 'native_categorical'
    diagnostics = gaussian_diagnostics(rows[:216], labels[:216], predictor.config, predictor=predictor)
    assert diagnostics['estimator_input']['excluded_native_categorical_columns'] >= 3


def test_native_and_one_hot_cache_entries_cannot_collide_and_native_admission_is_bounded():
    rows = [{'number': 1., 'category': 'a'}, {'number': 2., 'category': 'b'}]
    cache = TrainingCache(1000000, 32)
    with training_cache(cache), training_fit(rows, ['a', 'b'], {'configuration': {}}):
        numeric = ResearchRepresentation().fit_transform(rows, ['a', 'b'])
        native = NativeCategoricalRepresentation().fit_transform(rows, ['a', 'b'])
        assert numeric.shape == (2, 3)
        assert isinstance(native, pd.DataFrame) and native.shape == (2, 2)
        assert isinstance(NativeCategoricalRepresentation().fit_transform(rows, ['a', 'b']), pd.DataFrame)
    assert cache.counts['prepared_hits'] == 1
    with pytest.raises(MemoryError, match='max_dense_bytes'):
        NativeCategoricalRepresentation(max_dense_bytes=8).fit(rows)
