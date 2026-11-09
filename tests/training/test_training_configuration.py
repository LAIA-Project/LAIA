"""Stage 2 model meanings, seed expansion and declarative search settings."""
from copy import deepcopy

import numpy as np
import pytest
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from laia_flights.features import load_config
from laia_flights.training.configuration import (model_parameter_grid,
                                  validate_experiment_config)
from laia_flights.models.registry import FisherLDA, make_classifier
from scripts.training.run_experiments import experiment_plan
from tests.fixed_config import load_fixed_experiment_config


@pytest.fixture
def config():
    return load_fixed_experiment_config('configs/training/logistic_feature_grid.json')


@pytest.mark.parametrize('count', [5, 10, 20])
def test_sampling_seed_counts_expand_without_mutating_input(config, count):
    del config['validation']['seeds']
    config['validation'].update(seed_count=count, base_seed=100,
                                classifier_seed=7, final_refit_seed=9)
    config['resources']['max_runs'] = 1000
    before = deepcopy(config)
    result = validate_experiment_config(config)
    assert result['validation']['seeds'] == list(range(100, 100 + count))
    assert result['validation']['classifier_seed'] == 7
    assert result['validation']['final_refit_seed'] == 9
    assert config == before
    assert validate_experiment_config(result) == result
    _, plan = experiment_plan(config, load_config())
    assert plan['seed_candidate_runs'] == 36 * count


def test_fixed_classifier_seed_is_not_a_search_parameter(config):
    classifier = make_classifier('forest', {}, classifier_seed=19)
    assert classifier.random_state == 19
    config['models'][0]['parameters']['random_state'] = 8
    with pytest.raises(ValueError, match='conflicts'):
        validate_experiment_config(config)
    config['models'][0]['parameters'] = {}
    config['models'][0]['search'] = dict(enabled=True, param_grid={'random_state': [1, 2]})
    with pytest.raises(ValueError, match='not a search'):
        validate_experiment_config(config)


def test_grid_disabled_enabled_and_unknown_keys(config):
    model = {'name': 'logistic', 'parameters': {'max_iter': 1500},
             'search': dict(enabled=False, param_grid={})}
    assert list(model_parameter_grid(model)) == [{'max_iter': 1500}]
    model['search'] = dict(enabled=True, param_grid={'C': [.1, 1], 'fit_intercept': [True, False]})
    assert len(model_parameter_grid(model)) == 4
    config['models'] = [model]
    config['resources']['max_fits'] = 10000
    assert validate_experiment_config(config)['models'][0]['search']['enabled']
    model['search']['enabled'] = False
    with pytest.raises(ValueError, match='empty'):
        validate_experiment_config(config)
    model['search'] = dict(enabled=True, param_grid={'typo': [1]})
    with pytest.raises(ValueError, match='Unknown'):
        validate_experiment_config(config)


def test_fisher_classifier_has_distinct_decision_rule_and_no_fake_probability():
    rng = np.random.default_rng(42)
    X = np.vstack([rng.normal(loc=[i * 2, -i], scale=.8, size=(40, 2)) for i in range(3)])
    y = np.repeat(['moderate_delay', 'on_time', 'severe_delay'], 40)
    lda = make_classifier('lda', {}).fit(X, y)
    fisher = make_classifier('fisher_lda', {}).fit(X, y)
    assert isinstance(lda, LinearDiscriminantAnalysis)
    assert isinstance(fisher, FisherLDA)
    assert np.allclose(fisher.projection_.priors_, [1/3] * 3)
    assert not hasattr(fisher, 'predict_proba')
    projected = fisher.projection_.transform(X)
    assert np.array_equal(fisher.predict(X), fisher.classifier_.predict(projected))
    assert lda.predict_proba(X).shape == (120, 3)
    with pytest.raises(ValueError, match='components'):
        make_classifier('fisher_lda', {'n_components': 3}).fit(X, y)


@pytest.mark.parametrize('name,param', [('xgboost', 'device'), ('lightgbm', 'device_type')])
def test_supported_boosting_runtime_requires_cpu(name, param):
    with pytest.raises(ValueError, match='CPU'):
        make_classifier(name, {param: 'cuda'})
    classifier = make_classifier(name, {}, classifier_seed=11)
    parameters = classifier.parameters
    assert parameters['random_state'] == 11
    assert parameters[param] == 'cpu'


def test_seed_expansion_is_bounded_before_allocation(config):
    del config['validation']['seeds']
    config['validation'].update(seed_count=10**9, base_seed=42)
    with pytest.raises(ValueError, match='before sequence'):
        validate_experiment_config(config)
    config['validation'].update(seed_count=2, base_seed=2**32-1)
    with pytest.raises(ValueError, match='random-state range'):
        validate_experiment_config(config)


def test_lightgbm_adapter_preserves_native_probabilities_and_label_order(monkeypatch):
    rng = np.random.default_rng(9)
    X = rng.normal(size=(120, 3))
    y = np.repeat(['moderate_delay', 'on_time', 'severe_delay'], 40)
    model = make_classifier('lightgbm', {}, classifier_seed=9).fit(X, y)
    with pytest.warns(UserWarning, match='valid feature names'):
        native = model.estimator_.predict_proba(X)
    booster_predict = model.estimator_.booster_.predict
    calls = []

    def predict(matrix, **kwargs):
        calls.append(kwargs)
        return booster_predict(matrix, **kwargs)

    monkeypatch.setattr(model.estimator_.booster_, 'predict', predict)
    assert np.allclose(model.predict_proba(X), native)
    assert np.array_equal(model.predict(X), model.classes_[native.argmax(axis=1)])
    assert all(call['num_threads'] == 1 for call in calls)


def test_search_settings_plan_nested_workload():
    config = load_fixed_experiment_config('configs/training/unified_training.json')
    assert config['validation']['seeds'] == [42, 43, 44, 45, 46]
    _, plan = experiment_plan(config, load_config())
    assert plan['seed_candidate_runs'] == 20
    assert plan['inner_fold_fits'] == 825
    assert plan['search_execution_available'] is True
    assert plan['total_fits_upper_bound'] == 925
