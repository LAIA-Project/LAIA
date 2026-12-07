"""Cache equivalence, train/held-out boundaries, invalidation and isolation."""
from copy import deepcopy
import json
from pathlib import Path

import joblib
import numpy as np
import pytest

from laia_flights.cache import TrainingCache, current_cache, training_cache
from laia_flights.features import InputError, load_config
from laia_flights.training.configuration import ResearchRepresentation, configurations, fit_research, validate_experiment_config


@pytest.fixture
def inputs():
    config = json.loads(Path('configs/training/notebook.json').read_text())
    config['models'] = [dict(name='tree', parameters={'max_depth': 3, 'min_samples_leaf': 1})]
    config['features'].update(source_sets=[['DISTANCE', 'CRS_ELAPSED_TIME', 'OP_UNIQUE_CARRIER']],
                              date_encodings=['numeric'], clock_encodings=['numeric'])
    config['representations'] = [dict(kind='none', scope='numeric')]
    spec = next(configurations(validate_experiment_config(config), load_config()))
    records = [dict(FL_DATE=f'2022-01-{i // 3 + 1:02d}', DISTANCE=100 + 100 * (i % 3) + i,
                    CRS_ELAPSED_TIME=60 + (i % 3) * 10 + (i // 3) % 4,
                    OP_UNIQUE_CARRIER='AA' if i % 2 else 'UA') for i in range(60)]
    labels = load_config()['classes'] * 20
    return records, labels, spec


@pytest.mark.parametrize('representation', [dict(kind='none', scope='numeric'),
    dict(kind='pca', scope='numeric', components=.95), dict(kind='pca', scope='all', components=.95),
    dict(kind='lda', scope='numeric', components=2), dict(kind='lda', scope='all', components=2)])
def test_reuses_preparation_across_parameters_and_models_with_equal_uncached_predictions(
        inputs, representation, monkeypatch, tmp_path):
    records, labels, spec = inputs
    spec['representation'] = representation
    baseline = fit_research(records, labels, spec)
    cache = TrainingCache(16 * 1024**2, 128)
    fit = ResearchRepresentation.fit
    calls = []

    def counted(self, X, y=None):
        calls.append(len(X))
        return fit(self, X, y)

    monkeypatch.setattr(ResearchRepresentation, 'fit', counted)
    with training_cache(cache):
        first = fit_research(records, labels, spec)
        other = deepcopy(spec)
        other['model']['parameters']['max_depth'] = 5
        second = fit_research(records, labels, other)
        forest = deepcopy(spec)
        forest['model'] = dict(name='forest', parameters={'n_estimators': 2, 'n_jobs': 1})
        fit_research(records, labels, forest)
        assert calls == [60]
        probe = [dict(records[0], DISTANCE=1e6, OP_UNIQUE_CARRIER='ZZ')]
        assert list(first.predict(probe)) == list(baseline.predict(probe))
        assert np.allclose(first.predict_proba(probe), baseline.predict_proba(probe))
        second.predict(probe)
        assert cache.statistics()['prepared_hits'] == 2
        assert cache.statistics()['extraction_hits'] >= 2
        assert cache.statistics()['transformed_hits'] >= 1
        assert first.estimator.steps[0][1] is not second.estimator.steps[0][1]
        artifact = tmp_path / 'predictor.joblib'
        joblib.dump(first, artifact)
    assert current_cache() is None
    restored = joblib.load(artifact)  # Only this newly fitted test-owned predictor.
    assert list(restored.predict(probe)) == list(baseline.predict(probe))
    assert np.allclose(restored.predict_proba(probe), baseline.predict_proba(probe))


@pytest.mark.parametrize('change', ['labels', 'rows', 'dates', 'order', 'seed', 'scaler',
                                  'projection', 'features', 'dense_limit', 'runtime'])
def test_preparation_invalidates_on_training_identity_or_transform_changes(inputs, change):
    records, labels, spec = inputs
    spec['representation'] = dict(kind='lda', scope='numeric', components=1)
    cache = TrainingCache(16 * 1024**2, 128)
    with training_cache(cache):
        fit_research(records, labels, spec)
        if change == 'labels':
            labels = labels[1:] + labels[:1]
        elif change == 'rows':
            records[0]['DISTANCE'] += 10
        elif change == 'dates':
            records[0]['FL_DATE'] = '2022-02-01'  # Same selected feature matrix, different fold identity.
        elif change == 'order':
            records, labels = list(reversed(records)), list(reversed(labels))
        elif change == 'seed':
            spec['classifier_seed'] += 1
        elif change == 'scaler':
            spec['numeric_scaling'] = 'standard'
        elif change == 'projection':
            spec['representation']['components'] = 2
        elif change == 'features':
            profile = spec['configuration']['profiles'][spec['configuration']['active_profile']]
            profile[:] = [f for f in profile if f['source'] != 'CRS_ELAPSED_TIME']
        elif change == 'dense_limit':
            spec['max_dense_bytes'] *= 2
        else:
            cache.identity['protocol'] += 1
        fit_research(records, labels, spec)
    assert cache.statistics()['prepared_misses'] == 2
    assert cache.statistics().get('prepared_hits', 0) == 0


def test_held_out_values_are_transformed_without_learning_future_categories(inputs, monkeypatch):
    records, labels, spec = inputs
    spec['representation'] = dict(kind='lda', scope='all', components=2)
    cache = TrainingCache(16 * 1024**2, 128)
    with training_cache(cache):
        predictor = fit_research(records, labels, spec)
        representation = predictor.estimator.steps[0][1]
        before = cache.fitted_identity(representation.__dict__)
        probe = [dict(records[0], FL_DATE='2023-02-01', DISTANCE=1e6, OP_UNIQUE_CARRIER='ZZ')]
        monkeypatch.setattr(ResearchRepresentation, 'fit', lambda *args: pytest.fail('Refit on validation'))
        predictor.predict(probe)
        predictor.predict_proba(probe)
        assert cache.fitted_identity(representation.__dict__) == before
        assert not any('ZZ' in key for key in representation.base_.encoder_.vocabulary_)
        misses = cache.statistics()['transformed_misses']
        predictor.predict([dict(probe[0], DISTANCE=2e6)])
        assert cache.statistics()['transformed_misses'] == misses + 1


def test_mutating_one_fitted_copy_cannot_poison_other_candidates(inputs):
    records, labels, spec = inputs
    cache = TrainingCache(16 * 1024**2, 128)
    baseline = fit_research(records, labels, spec)
    with training_cache(cache):
        first = fit_research(records, labels, spec)
        first.estimator.steps[0][1].base_.scaler_.center_ += 1e6
        first.predict(records[:3])
        second = fit_research(records, labels, spec)
        assert list(second.predict(records[:3])) == list(baseline.predict(records[:3]))
        assert not np.array_equal(first.estimator.steps[0][1].base_.scaler_.center_,
                                  second.estimator.steps[0][1].base_.scaler_.center_)


def test_extraction_cache_preserves_predict_batch_validation_and_copy_isolation(inputs):
    from laia_flights.features import extract_rows
    records, labels, spec = inputs
    spec['configuration']['max_batch_size'] = 2
    cache = TrainingCache(16 * 1024**2, 128)
    with training_cache(cache):
        first = cache.extract(records, spec['configuration'], extract_rows)
        first[0]['distance'] = -1
        second = cache.extract(records, spec['configuration'], extract_rows)
        assert second[0]['distance'] == records[0]['DISTANCE']
        predictor = fit_research(records, labels, spec)
        with pytest.raises(InputError):
            predictor.predict(records)  # Training extraction accepts chunks; API-style prediction does not.


def test_lru_payload_bounds_eviction_and_oversized_entries():
    cache = TrainingCache(1000, 2)
    cache.put('test', 'a', {'v': [1]})
    cache.put('test', 'b', {'v': [2]})
    hit, value = cache.get('test', 'a')
    assert hit
    value['v'][0] = 999
    cache.put('test', 'c', {'v': [3]})
    assert not cache.get('test', 'b')[0]
    assert cache.get('test', 'a')[1] == {'v': [1]}
    cache.put('test', 'large', bytes(2000))
    assert cache.statistics()['oversized_skips'] == 1
    assert cache.statistics()['stored_bytes'] <= 1000 and cache.statistics()['entries'] <= 2
    with pytest.raises(RuntimeError):
        with training_cache(cache):
            raise RuntimeError('Interrupted run')
    assert current_cache() is None


def test_extraction_reuses_atomic_derived_features_across_different_subsets(inputs):
    from laia_flights.features import extract_rows
    records, _, spec = inputs
    config = spec['configuration']
    cache = TrainingCache(16 * 1024**2, 128)
    assert cache.extract(records, config, extract_rows) == extract_rows(records, config)
    profile = config['profiles'][config['active_profile']]
    profile[:] = [f for f in profile if f['source'] != 'CRS_ELAPSED_TIME']
    assert cache.extract(records, config, extract_rows) == extract_rows(records, config)
    assert cache.statistics()['extraction_atoms_hits'] == 2
    assert cache.statistics()['extraction_atoms_misses'] == 3


def test_atomic_extraction_preserves_reject_extra_fields_policy(inputs):
    from laia_flights.features import extract_rows
    records, _, spec = inputs
    config = spec['configuration']
    config['extra_fields'] = 'reject'
    rows = [{key: row[key] for key in ['DISTANCE', 'CRS_ELAPSED_TIME', 'OP_UNIQUE_CARRIER']}
            for row in records]
    cache = TrainingCache(16 * 1024**2, 128)
    assert cache.extract(rows, config, extract_rows) == extract_rows(rows, config)
    with pytest.raises(InputError) as original:
        extract_rows(records, config)
    with pytest.raises(InputError) as cached:
        cache.extract(records, config, extract_rows)
    assert cached.value.errors == original.value.errors


def test_base_encoding_scaling_is_reused_between_projection_arms(inputs, monkeypatch):
    from laia_flights.training.representations import FeatureRepresentation
    records, labels, spec = inputs
    cache = TrainingCache(16 * 1024**2, 128)
    fit = FeatureRepresentation._fit_uncached
    calls = []

    def counted(self, X, y=None):
        calls.append(len(X))
        return fit(self, X, y)

    monkeypatch.setattr(FeatureRepresentation, '_fit_uncached', counted)
    with training_cache(cache):
        for representation in [dict(kind='none', scope='numeric'),
                               dict(kind='pca', scope='all', components=.95),
                               dict(kind='lda', scope='all', components=2)]:
            candidate = deepcopy(spec)
            candidate['representation'] = representation
            fit_research(records, labels, candidate)
    assert calls == [60]
    assert cache.statistics()['base_hits'] == 2
    assert cache.statistics()['base_matrix_hits'] >= 2
