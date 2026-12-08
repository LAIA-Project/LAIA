"""Focused tests for the three bounded additional model factories."""
import json
import pickle

import joblib
import numpy as np
import pytest
from scipy import sparse

from laia_flights.models.registry import (
    LEGACY_MODEL_NAMES,
    MODEL_NAMES,
    make_classifier,
    model_capabilities,
)


def _categorical_data():
    import pandas as pd

    labels = np.tile(
        ['on_time', 'moderate_delay', 'severe_delay'],
        24,
    )
    index = np.arange(len(labels))
    frame = pd.DataFrame({
        'carrier': np.where(index % 2, 'AA', 'DL'),
        'origin': pd.Categorical(np.where(index % 3, 'JFK', 'LAX')),
        'scheduled_minutes': 300 + index % 20,
    })
    return frame, labels


def _small_catboost(parameters=None):
    settings = {'iterations': 16, 'depth': 3, 'random_seed': 7}
    settings.update(parameters or {})
    return make_classifier('catboost', settings, classifier_seed=19)


def test_native_catboost_categories_weights_and_project_label_order(monkeypatch, tmp_path):
    catboost = pytest.importorskip('catboost')
    from laia_flights.training.execution import execution_context

    monkeypatch.chdir(tmp_path)
    X, y = _categorical_data()
    weights = np.linspace(0.5, 2.0, len(y))
    fit = catboost.CatBoostClassifier.fit
    observed = {}

    def capture_weights(estimator, features, labels, **kwargs):
        observed['weights'] = np.asarray(kwargs['sample_weight']).copy()
        observed['labels'] = np.asarray(labels).copy()
        return fit(estimator, features, labels, **kwargs)

    monkeypatch.setattr(catboost.CatBoostClassifier, 'fit', capture_weights)
    with execution_context({'threads_per_worker': 2}, {'catboost': {'device': 'cpu'}}):
        model = _small_catboost().fit(X, y, sample_weight=weights)

    assert model.categorical_features_ == ['carrier', 'origin']
    assert np.array_equal(observed['weights'], weights)
    assert np.array_equal(model.classes_, np.sort(np.unique(y)))
    assert set(observed['labels']) == {0, 1, 2}
    assert model.estimator_.get_param('allow_writing_files') is False
    assert model.estimator_.get_param('thread_count') == 2

    unseen = X.iloc[:6].copy()
    unseen['origin'] = unseen['origin'].astype(object)
    unseen.loc[unseen.index[0], 'origin'] = 'SFO'
    predict_proba = model.estimator_.predict_proba
    inference_threads = []

    def capture_inference_threads(features, **kwargs):
        inference_threads.append(kwargs['thread_count'])
        return predict_proba(features, **kwargs)

    monkeypatch.setattr(model.estimator_, 'predict_proba', capture_inference_threads)
    predictions = model.predict(unseen)
    probabilities = model.predict_proba(unseen)
    assert set(predictions) <= set(model.classes_)
    assert probabilities.shape == (len(unseen), len(model.classes_))
    assert np.allclose(probabilities.sum(axis=1), 1.0)
    assert inference_threads == [1, 1]
    assert list(tmp_path.iterdir()) == []


def test_catboost_pickle_and_joblib_roundtrips_preserve_exact_predictions(tmp_path):
    pytest.importorskip('catboost')
    X, y = _categorical_data()
    model = _small_catboost().fit(X, y)
    expected_predictions = model.predict(X.iloc[:12])
    expected_probabilities = model.predict_proba(X.iloc[:12])

    pickled = pickle.loads(pickle.dumps(model))
    joblib_path = tmp_path / 'catboost.joblib'
    joblib.dump(model, joblib_path)
    joblib_loaded = joblib.load(joblib_path)

    for restored in (pickled, joblib_loaded):
        assert np.array_equal(restored.predict(X.iloc[:12]), expected_predictions)
        assert np.array_equal(restored.predict_proba(X.iloc[:12]), expected_probabilities)


def test_catboost_gpu_failure_preserves_categories_weights_and_cpu_portability(monkeypatch, tmp_path):
    catboost = pytest.importorskip('catboost')
    from laia_flights.training.execution import execution_context, retry_guard

    monkeypatch.chdir(tmp_path)
    X, y = _categorical_data()
    weights = np.linspace(0.5, 2.0, len(y))
    fit = catboost.CatBoostClassifier.fit
    calls, retries = [], []
    def gpu_unavailable(model, frame, labels, **options):
        calls.append((model.get_param('task_type'), options))
        if model.get_param('task_type') == 'GPU':
            assert model.get_param('devices') == '0'
            raise RuntimeError('CUDA driver is unavailable')
        return fit(model, frame, labels, **options)
    monkeypatch.setattr(catboost.CatBoostClassifier, 'fit', gpu_unavailable)
    with execution_context({'threads_per_worker': 1}, {'catboost': {'device': 'cuda'}}), \
            retry_guard(lambda: retries.append(1)):
        model = _small_catboost().fit(X, y, sample_weight=weights)
    assert [task for task, _ in calls] == ['GPU', 'CPU'] and retries == [1]
    for _, options in calls:
        assert np.array_equal(options['sample_weight'], weights)
        assert options['cat_features'] == ['carrier', 'origin']
    assert model.execution_['fallback'] and model.execution_['fit_attempts'] == 2
    assert 'CUDA driver' in model.execution_['reason']
    restored = pickle.loads(pickle.dumps(model))
    assert np.array_equal(restored.predict_proba(X), model.predict_proba(X))
    assert list(tmp_path.iterdir()) == []


def test_catboost_gpu_success_keeps_cpu_prediction_and_does_not_retry(monkeypatch):
    catboost = pytest.importorskip('catboost')
    from laia_flights.training.execution import execution_context

    X, y = _categorical_data()
    fit = catboost.CatBoostClassifier.fit
    calls = []
    def simulated_gpu(model, frame, labels, **options):
        calls.append(model.get_param('task_type'))
        # A CPU fit stands in for accelerator hardware; GPU routing is asserted.
        model.set_params(task_type='CPU', devices=None)
        return fit(model, frame, labels, **options)
    monkeypatch.setattr(catboost.CatBoostClassifier, 'fit', simulated_gpu)
    with execution_context({'threads_per_worker': 1}, {'catboost': {'device': 'cuda'}}):
        model = _small_catboost().fit(X, y)
    assert calls == ['GPU']
    assert model.execution_ == dict(device='cuda', fallback=False, fit_attempts=1,
                                    reason='Execution backend selected')
    predict = model.estimator_.predict_proba
    def cpu_predict(frame, **options):
        assert options == dict(thread_count=1, task_type='CPU')
        return predict(frame, **options)
    monkeypatch.setattr(model.estimator_, 'predict_proba', cpu_predict)
    assert model.predict_proba(X).shape == (len(y), 3)


def test_catboost_rejects_missing_categories_instead_of_imputing_them():
    pytest.importorskip('catboost')
    X, y = _categorical_data()
    X.loc[0, 'carrier'] = None
    with pytest.raises(ValueError, match='missing values'):
        _small_catboost().fit(X, y)


def test_sparse_extra_trees_and_capabilities():
    rng = np.random.default_rng(42)
    X = sparse.csr_matrix(rng.normal(size=(90, 6)))
    y = np.repeat(['on_time', 'moderate_delay', 'severe_delay'], [60, 20, 10])

    extra_trees = make_classifier(
        'extra_trees', {'n_estimators': 12, 'max_depth': 5},
    ).fit(X, y)
    assert len(extra_trees.predict(X[:5])) == 5
    assert model_capabilities('extra_trees') == {
        'sample_weight': True,
        'native_categorical': False,
        'intrinsic_balancing': None,
    }


def test_sparse_balanced_forest_and_capabilities():
    pytest.importorskip('imblearn')
    rng = np.random.default_rng(42)
    X = sparse.csr_matrix(rng.normal(size=(90, 6)))
    y = np.repeat(['on_time', 'moderate_delay', 'severe_delay'], [60, 20, 10])

    balanced = make_classifier(
        'balanced_forest', {'n_estimators': 12, 'max_depth': 5},
    ).fit(X, y)

    assert len(balanced.predict(X[:5])) == 5
    balanced_capabilities = model_capabilities('balanced_forest')
    assert balanced_capabilities['sample_weight'] is True
    assert balanced_capabilities['native_categorical'] is False
    assert 'per-tree' in balanced_capabilities['intrinsic_balancing'].lower()


def test_catboost_advertises_native_categorical_support():
    pytest.importorskip('catboost')
    capabilities = model_capabilities('catboost')
    assert capabilities['sample_weight'] is True
    assert capabilities['native_categorical'] is True
    assert capabilities['intrinsic_balancing'] is None


def test_additional_model_catalog_preserves_legacy_entries():
    with open('configs/training/policies/model-baselines.json') as stream:
        legacy = json.load(stream)
    with open('configs/training/policies/model-baselines-v2.json') as stream:
        current = json.load(stream)

    assert current['version'] == 2
    assert set(legacy['models']) == LEGACY_MODEL_NAMES
    assert set(current['models']) == MODEL_NAMES
    for name in LEGACY_MODEL_NAMES:
        assert current['models'][name] == legacy['models'][name]
    assert current['models']['balanced_forest']['intrinsic_balancing']


def test_unregistered_models_fail_explicitly():
    with pytest.raises(ValueError, match='Unsupported'):
        make_classifier('linear_svm', {})

    with pytest.raises(ValueError, match='Unsupported'):
        model_capabilities('not_registered')


def test_balanced_forest_rejects_sampling_override():
    pytest.importorskip('imblearn')
    with pytest.raises(ValueError, match='per-tree balanced sampling'):
        make_classifier('balanced_forest', {'sampling_strategy': 'auto'})


@pytest.mark.parametrize(
    ('parameters', 'message'),
    [
        ({'task_type': 'GPU'}, 'CPU'),
        ({'allow_writing_files': True}, 'file writing'),
        ({'iterations_typo': 10}, 'Unknown'),
    ],
)
def test_catboost_rejects_unsupported_runtime_and_parameter_requests(parameters, message):
    pytest.importorskip('catboost')
    with pytest.raises(ValueError, match=message):
        make_classifier('catboost', parameters)
