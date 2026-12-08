"""Research-only transformations, validated experiment grids and diagnostics."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import normaltest
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.pipeline import make_pipeline
from laia_flights.cache import current_cache, fit_identity, training_fit

from laia_flights.training.representations import FeatureRepresentation
from laia_flights.features import LEGAL_INPUTS, extract_rows, fingerprint
from laia_flights.features.selection import load_policy_artifact
from laia_flights.features.ablation import candidate_features, count_subsets, feature_subsets, subset_config
from laia_flights.features.study import adjusted_p_values, study_config
from laia_flights.models.predictor import FlightPredictor
from laia_flights.models.registry import (COVARIANCE_MODELS, DENSE_MODELS, DenseInput,
                              dense_matrix, make_classifier, model_capabilities)

SCHEMA = Path(__file__).resolve().parents[2] / 'configs/training/schema.json'


def load_experiment_config(path):
    return validate_experiment_config(json.loads(Path(path).read_text()))


def validate_experiment_config(config):
    from sklearn.model_selection import ParameterGrid
    from jsonschema import Draft202012Validator
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(config)
    names = [model['name'] for model in config['models']]
    if len(names) != len(set(names)):
        raise ValueError('Model names must be unique; use separate files for parameter variants')
    config = deepcopy(config)
    ablation = config['features'].get('derived_ablation')
    if ablation and (config['features'].get('source_sets') or
                     config['features']['drop_sources'] or config['feature_selection']['enabled']):
        raise ValueError('Derived ablations require all raw sources, no source_sets and disabled ranked selection')
    subsets = config['features'].get('source_sets')
    if subsets:
        if config['features']['drop_sources'] or config['feature_selection']['enabled']:
            raise ValueError('Explicit source_sets require empty drop_sources and disabled automatic selection')
        if len({frozenset(subset) for subset in subsets}) != len(subsets):
            raise ValueError('Duplicate effective source sets')
    if config['feature_selection']['enabled']:
        excluded = config['features']['drop_sources']
        if excluded:
            raise ValueError(
                'Feature selection requires all eight raw source groups; '
                f'drop_sources excludes {", ".join(excluded)} and excluded sources are never restored')
        load_policy_artifact(
            config['feature_selection']['policy_path'],
            expected_classes=['on_time', 'moderate_delay', 'severe_delay'])
    validation = config['validation']
    if 'temporal_study' in config and validation.get('search_protocol') != 'compact':
        raise ValueError('temporal_study is an opt-in extension of the compact protocol only')
    if 'seed_count' in validation:
        if validation['seed_count'] > config['resources']['max_runs']:
            raise ValueError('Sampling seed_count exceeds max_runs before sequence expansion')
        end = validation['base_seed'] + validation['seed_count']
        if end > 2**32:
            raise ValueError('Sampling seed sequence exceeds the supported random-state range')
        validation['seeds'] = list(range(validation['base_seed'], end))
        del validation['seed_count']
        del validation['base_seed']
    validation.setdefault('classifier_seed', 42)
    validation.setdefault('final_refit_seed', 42)
    validation.setdefault('inner_folds', 3)
    config.setdefault('selection', dict(metric='macro_f1', minimum={}))
    execution = config['resources'].get('execution', {})
    if execution.get('enabled'):
        if validation.get('search_protocol', 'nested') not in {'joint', 'staged', 'compact'}:
            raise ValueError('Bounded execution currently requires joint finalist export')
        if not config['resources'].get('checkpoint', {}).get('enabled'):
            raise ValueError('Bounded execution requires checkpointing')
        for model in config['models']:
            for key, values in model.get('search', {}).get('param_grid', {}).items():
                if key in {'n_jobs', 'thread_count'} and any(value != 1 for value in values):
                    raise ValueError(f'Execution controls {key}; grid values must be one')
            for key in ('n_jobs', 'thread_count'):
                if model['parameters'].get(key, 1) != 1:
                    raise ValueError(f'Execution controls {key}; declared value must be one')
    if (config['resources'].get('checkpoint', {}).get('enabled') and
            validation.get('search_protocol', 'nested') not in {'joint', 'staged', 'compact'}):
        raise ValueError('Checkpointed export currently requires the joint search protocol')
    if validation.get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}:
        if (validation['period'] != '2022_only' or len(validation['seeds']) < 2 or
                not config['export_models'] or 'q4_comparison' in config['selection']):
            raise ValueError('Finalist search requires 2022_only, at least two seeds for sample SD, export and no local Q4')
        if config['feature_selection']['enabled']:
            raise ValueError('Joint search keeps rankings exploratory; disable ranked feature selection')
    if config['selection'].get('seed_policy') == 'best_validation' and (validation.get('search_protocol') not in {'staged', 'compact'} or
            not config['resources'].get('checkpoint', {}).get('enabled')):
        raise ValueError('Validation seed selection requires checkpointed staged export')
    if validation.get('search_protocol') == 'compact':
        if 'compact_search' not in config or not config['resources'].get('checkpoint', {}).get('enabled'):
            raise ValueError('Compact search requires its policy and checkpointing')
        from laia_flights.training.compact import validate_policy
        validate_policy(config)
    elif 'compact_search' in config:
        raise ValueError('compact_search requires the compact protocol')
    if 'q4_comparison' in config['selection'] and (
            not config['export_models'] or validation['period'] != 'pooled_development'):
        raise ValueError('Q4 comparison requires export_models=true and pooled_development')
    if validation.get('search_protocol') == 'staged':
        if 'staged_search' not in config or not ablation or not config['resources'].get('checkpoint', {}).get('enabled'):
            raise ValueError('Staged search requires its policy, derived ablations and checkpointing')
        policy = config['staged_search']
        if (len(set(validation['seeds'])) != len(validation['seeds']) or
                not set(policy['confirmation_seeds']) <= set(validation['seeds'])):
            raise ValueError('Staged export requires distinct final seeds and declared confirmation seeds')
        if (policy['confirm_candidates'] > policy['shortlist'] or
                policy['shortlist'] > policy['promote_candidates'] or
                policy['promote_candidates'] > policy['screen_candidates'] or
                policy['minimum_trials'] > policy['parameter_trials'] or
                policy['sample_limits']['screen'] > policy['sample_limits']['search'] or
                policy['sample_limits']['search'] > validation['max_per_split'] or
                len(config['features']['numeric_scalers']) != 1):
            raise ValueError('Inconsistent staged budgets/sample limits')
        if any(model['parameters'] or model.get('search', {}).get('enabled') or
               model.get('search', {}).get('param_grid') for model in config['models']):
            raise ValueError('Staged models select names only; baselines/search spaces belong to the catalog')
        from laia_flights.training.baselines import load_baselines
        load_baselines(config)
    elif 'staged_search' in config:
        raise ValueError('staged_search policy requires the staged protocol')
    for model in config['models']:
        model.setdefault('search', dict(enabled=False, param_grid={}))
        search = model['search']
        if not search['enabled'] and search['param_grid']:
            raise ValueError('Disabled search must have an empty param_grid')
        for seed_key in ('random_state', 'random_seed'):
            if seed_key in search['param_grid']:
                raise ValueError('Classifier seed is a stability setting, not a search hyperparameter')
            if seed_key in model['parameters'] and model['parameters'][seed_key] != validation['classifier_seed']:
                raise ValueError(f'Model {seed_key} conflicts with the fixed classifier_seed')
        if model_capabilities(model['name'], model['parameters'])['native_categorical']:
            if config['feature_selection']['enabled']:
                raise ValueError('Native categorical models require explicit feature recipes, not encoded feature selection')
            if any(r['scope'] == 'all' for r in config['representations']):
                raise ValueError('Native categorical models support only numeric-scope projections')
        if search['enabled']:
            if 'max_fits' not in config['resources']:
                raise ValueError('Enabled search requires an explicit resources.max_fits')
            # Validate grid keys with the same factory as fixed model parameters.
            first = next(iter(ParameterGrid(search['param_grid'])))
            make_classifier(model['name'], dict(model['parameters'], **first),
                            classifier_seed=validation['classifier_seed'])
    for representation in config['representations']:
        kind = representation['kind']
        if kind == 'none':
            if representation['scope'] != 'numeric' or 'components' in representation:
                raise ValueError('No projection uses numeric scope and has no components')
        elif kind == 'lda':
            if type(representation.get('components', 2)) is not int:
                raise ValueError('LDA components must be an integer')
            if representation.get('components', 2) > 2:
                raise ValueError('Three-class LDA has at most two components')
    return config


def model_metadata(name, parameters):
    capabilities = model_capabilities(name, parameters)
    metadata = {}
    if capabilities['native_categorical']:
        metadata['input_backend'] = 'native_categorical'
    if capabilities['intrinsic_balancing']:
        metadata['intrinsic_balancing'] = capabilities['intrinsic_balancing']
    return metadata


def model_parameter_grid(model):
    """Return fixed settings or a lazy Cartesian grid; never run selection here."""
    from sklearn.model_selection import ParameterGrid
    search = model.get('search', dict(enabled=False, param_grid={}))
    grid = search['param_grid'] if search['enabled'] else {}
    return ParameterGrid({**{key: [value] for key, value in model['parameters'].items()}, **grid})


def configurations(config, feature_config):
    """Expand complete candidates; joint grids never tune inside CV/refits."""
    if config['validation'].get('search_protocol') == 'staged':
        raise ValueError('Staged candidates are generated adaptively, not as an exhaustive grid')
    joint = config['validation'].get('search_protocol', 'nested') == 'joint'
    for spec in _configurations(config, feature_config):
        if not joint:
            yield spec
            continue
        for index, parameters in enumerate(model_parameter_grid(spec['model'])):
            candidate = deepcopy(spec)
            candidate['name'] += f'/parameters-{index:04d}'
            candidate['search_protocol'] = 'joint'
            candidate['model']['parameters'] = parameters
            # The declared grid remains in the experiment/manifest, while each
            # fitted candidate contains exactly one fixed parameter setting.
            candidate['model']['search'] = dict(enabled=False, param_grid={})
            yield candidate


def _configurations(config, feature_config):
    grid = config['features']
    if grid.get('derived_ablation'):
        candidates = candidate_features(grid, feature_config)
        count = count_subsets(candidates)
        if not count:
            raise ValueError('Derived ablation catalog has no nonempty subsets')
        seeds = len(config['validation']['seeds'])
        transforms = len(grid['numeric_scalers']) * len(config['representations'])
        joint = config['validation'].get('search_protocol', 'nested') == 'joint'
        model_count = (sum(len(model_parameter_grid(model)) for model in config['models'])
                       if joint else len(config['models']))
        runs = count * model_count * transforms * seeds
        fold_fits = count * transforms * seeds * config['validation']['folds'] * sum(
            len(model_parameter_grid(model)) if joint else
            (1 + config['validation']['inner_folds'] * len(model_parameter_grid(model))
             if model['search']['enabled'] else 1) for model in config['models'])
        final_fits = seeds * len(config['models']) if joint else 0
        # Reject the full workload before materializing any subset/configuration.
        if runs > config['resources']['max_runs']:
            raise ValueError(f'Exhaustive derived ablations: {len(candidates)} candidates, '
                             f'{count} valid feature subsets, {runs} seed/candidate runs; '
                             f'{fold_fits} fold fits plus {final_fits} fixed final refits; '
                             'exceeds max_runs before subset expansion')
        if fold_fits + final_fits > config['resources'].get('max_fits', float('inf')):
            raise ValueError(f'Exhaustive derived ablations require {fold_fits} fold fits '
                             '(plus final searches/refits); exceeds max_fits before subset expansion')
        for features in feature_subsets(candidates):
            names = [feature['name'] for feature in features]
            for model, scale, representation in product(
                    config['models'], grid['numeric_scalers'], config['representations']):
                settings = dict(model=deepcopy(model), date_encoding='per_feature',
                    clock_encoding='per_feature', numeric_scaling=scale,
                    representation=deepcopy(representation),
                    max_dense_bytes=config['resources']['max_dense_bytes'],
                    classifier_seed=config['validation'].get('classifier_seed', 42),
                    final_refit_seed=config['validation'].get('final_refit_seed', 42),
                    derived_features=names,
                    configuration=subset_config(feature_config, features))
                settings['name'] = (f"{model['name']}/derived/{scale}/"
                    f"{representation['kind']}-{representation['scope']}-"
                    f"{representation.get('components', 'default')}/features-" + '+'.join(names))
                settings.update(model_metadata(model['name'], model['parameters']))
                yield settings
        return
    if 'source_sets' in grid:
        for sources in grid['source_sets']:
            reduced = deepcopy(config)
            del reduced['features']['source_sets']
            reduced['features']['drop_sources'] = sorted(LEGAL_INPUTS.difference(sources))
            for spec in _configurations(reduced, feature_config):
                spec['name'] += '/sources-' + '+'.join(sorted(sources))
                yield spec
        return
    selection = None
    if config['feature_selection']['enabled']:
        artifact, digest = load_policy_artifact(
            config['feature_selection']['policy_path'],
            expected_sources=sorted(
                {feature['source'] for feature in feature_config['profiles'][
                    feature_config['active_profile']]}),
            expected_classes=feature_config['classes'],
            expected_contract_sha256=fingerprint(feature_config))
        selection = dict(
            policy_path=config['feature_selection']['policy_path'],
            policy_sha256=digest, policy=artifact['policy'],
            provenance=artifact['provenance'])
    for model, date, clock, scale, representation in product(
            config['models'], grid['date_encodings'], grid['clock_encodings'],
            grid['numeric_scalers'], config['representations']):
        settings = dict(model=deepcopy(model), date_encoding=date, clock_encoding=clock,
                        numeric_scaling=scale,
                        representation=deepcopy(representation),
                        max_dense_bytes=config['resources']['max_dense_bytes'])
        settings['classifier_seed'] = config['validation'].get('classifier_seed', 42)
        settings['final_refit_seed'] = config['validation'].get('final_refit_seed', 42)
        settings['name'] = (f"{model['name']}/{date}/{clock}/{scale}/"
                            f"{representation['kind']}-{representation['scope']}-"
                            f"{representation.get('components', 'default')}")
        settings['configuration'] = study_config(feature_config, date, clock,
                                                 drop_sources=grid['drop_sources'])
        settings.update(model_metadata(model['name'], model['parameters']))
        yield settings
        if selection is not None:
            selected = deepcopy(settings)
            selected['name'] += '/source-selection'
            selected['feature_selection'] = deepcopy(selection)
            selected['feature_selection']['enabled'] = True
            yield selected


class ResearchRepresentation(TransformerMixin, BaseEstimator):
    """Project numeric coordinates or the complete encoded matrix within a fold."""
    def __init__(self, kind='none', scope='numeric', components=None,
                 numeric_scaling='standard', max_dense_bytes=268435456):
        self.kind = kind
        self.scope = scope
        self.components = components
        self.numeric_scaling = numeric_scaling
        self.max_dense_bytes = max_dense_bytes

    def fit(self, X, y=None):
        self.__dict__.pop('_training_cache_key', None)
        self.base_ = self._make_base().fit(X, y)
        self.projection_ = None
        if self.kind == 'none':
            return self
        if self.scope == 'numeric':
            self.base_.numeric_ = [name for name in self.base_.numeric_
                                   if np.ptp([row[name] for row in X]) > 0]
            # Refit scaling after dropping constants; otherwise matrix dimensions
            # would no longer match the fitted scaler.
            self.base_ = self._make_base(selected=[*self.base_.numeric_, *self.base_.categorical_]).fit(X, y)
        matrix = self._projection_input(X)
        if not matrix.shape[1]:
            raise ValueError('Projection has no nonconstant numeric inputs')
        if not np.any(np.ptp(matrix, axis=0)):
            raise ValueError('Projection has no varying inputs')
        if self.kind == 'lda' and not any(np.any(np.ptp(matrix[np.asarray(y) == label], axis=0)) for label in np.unique(y)):
            raise ValueError('LDA projection has no within-class variation')
        if self.kind == 'pca':
            count = self.components if self.components is not None else .95
            self.projection_ = PCA(n_components=count, svd_solver='full').fit(matrix)
        elif self.kind == 'lda':
            count = self.components if self.components is not None else 2
            count = min(count, matrix.shape[1], len(np.unique(y)) - 1)
            self.projection_ = LinearDiscriminantAnalysis(n_components=count, solver='svd').fit(matrix, y)
        else:
            raise ValueError('Unknown research projection')
        return self

    def _make_base(self, selected=None):
        return FeatureRepresentation(selected=selected, numeric_scaling=self.numeric_scaling)

    def fit_transform(self, X, y=None, **fit_params):
        cache, context = current_cache(), fit_identity()
        if cache is None or context is None or fit_params:
            return super().fit_transform(X, y, **fit_params)
        key = cache.key('preprocessing', context, type(self).__module__, type(self).__qualname__,
                        self.get_params(deep=False), X,
                        None if y is None else list(y))
        hit, prepared = cache.get('prepared', key)
        if hit:
            state, matrix = prepared
            self.__dict__.clear()
            self.__dict__.update(state)
            return matrix
        self.fit(X, y)
        self._training_cache_key = key
        matrix = self._transform_uncached(X)
        cache.put('prepared', key, (self.__dict__, matrix))
        return matrix

    def _projection_input(self, X):
        matrix = (self.base_.numeric_transform(X) if self.scope == 'numeric'
                  else self.base_.transform(X))
        return dense_matrix(matrix, self.max_dense_bytes, covariance=True)

    def transform(self, X):
        cache, fitted = current_cache(), getattr(self, '_training_cache_key', None)
        if cache is None or fitted is None:
            return self._transform_uncached(X)
        key = cache.key('transform', fitted, cache.fitted_identity(self.__dict__), X)
        hit, matrix = cache.get('transformed', key)
        if hit:
            return matrix
        matrix = self._transform_uncached(X)
        cache.put('transformed', key, matrix)
        return matrix

    def _transform_uncached(self, X):
        if self.projection_ is None:
            return self.base_.transform(X)
        projected = self.projection_.transform(self._projection_input(X))
        if self.scope == 'all' or self.base_.encoder_ is None:
            return projected
        categories = self.base_.encoder_.transform(self.base_._categories(X))
        return sparse.hstack([projected, categories], format='csr')


class NativeFeatureRepresentation(FeatureRepresentation):
    def _fit_categories(self, X):
        return None


class NativeCategoricalRepresentation(ResearchRepresentation):
    """Keep categorical strings while fitting numeric transforms on training rows."""
    def _make_base(self, selected=None):
        return NativeFeatureRepresentation(selected=selected, numeric_scaling=self.numeric_scaling)

    def fit(self, X, y=None):
        if self.scope != 'numeric':
            raise ValueError('Native categorical models support only numeric-scope projections')
        numeric = [name for name, value in X[0].items() if not isinstance(value, str)]
        categorical = [name for name in X[0] if name not in numeric]
        self._check_size(X, categorical, len(X) * len(numeric) * 8)
        return super().fit(X, y)

    def _check_size(self, X, categorical, numeric_bytes):
        size = 132 + numeric_bytes + sum(8 + sys.getsizeof(row[name]) for row in X for name in categorical)
        if size > self.max_dense_bytes:
            raise MemoryError(f'Native categorical input needs approximately {size} bytes, above max_dense_bytes={self.max_dense_bytes}')

    def _transform_uncached(self, X):
        numeric = self.base_.numeric_transform(X)
        names = self.base_.numeric_
        if self.projection_ is not None:
            numeric = self.projection_.transform(self._projection_input(X))
            names = [f'projection_{index}' for index in range(numeric.shape[1])]
        if set(names) & set(self.base_.categorical_):
            raise ValueError('Projected numeric and categorical column names collide')
        self._check_size(X, self.base_.categorical_, numeric.nbytes)
        frame = pd.DataFrame({name: numeric[:, index] for index, name in enumerate(names)})
        for name in self.base_.categorical_:
            frame[name] = [row[name] for row in X]
        return frame


def fit_research(records, labels, settings):
    config = deepcopy(settings['configuration'])
    if not records or len(records) != len(labels) or set(labels) != set(config['classes']):
        raise ValueError('Research fit requires aligned records and all three classes')
    model = settings['model']
    classifier = make_classifier(model['name'], model['parameters'],
                                 classifier_seed=settings.get('classifier_seed'))
    from laia_flights.training.execution import current_execution
    execution = current_execution()
    thread_key = 'thread_count' if 'thread_count' in classifier.get_params() else 'n_jobs'
    if execution is not None and thread_key in classifier.get_params():
        classifier.set_params(**{thread_key: execution['plan']['threads_per_worker']})
    representation = settings['representation']
    capabilities = model_capabilities(model['name'], model['parameters'])
    if capabilities['intrinsic_balancing'] and settings.get('imbalance_policy', 'natural') != 'natural':
        raise ValueError('Internally balanced models require natural external input')
    transformer = NativeCategoricalRepresentation if capabilities['native_categorical'] else ResearchRepresentation
    steps = [transformer(kind=representation['kind'], scope=representation['scope'],
                                    components=representation.get('components'),
                                    numeric_scaling=settings['numeric_scaling'],
                                    max_dense_bytes=settings['max_dense_bytes'])]
    if model['name'] in DENSE_MODELS:
        steps.append(DenseInput(settings['max_dense_bytes'],
                                covariance=model['name'] in COVARIANCE_MODELS))
    steps.append(classifier)
    config['experiment'] = {key: deepcopy(value) for key, value in settings.items()
                            if key not in {'configuration', 'cache_identity'}}
    config['experiment'].update(model_metadata(model['name'], model['parameters']))
    estimator = make_pipeline(*steps)
    cache = current_cache()
    rows = cache.extract(records, config, extract_rows) if cache is not None else extract_rows(records, config)
    with training_fit(records, labels, settings):
        fit_options = {}
        if settings.get('imbalance_policy') == 'class_weighted':
            if not capabilities['sample_weight'] or capabilities['intrinsic_balancing']:
                raise ValueError('Requested class weighting is incompatible with this model')
            from sklearn.utils.class_weight import compute_sample_weight
            fit_options[estimator.steps[-1][0] + '__sample_weight'] = compute_sample_weight('balanced', labels)
        estimator.fit(rows, labels, **fit_options)
    if execution is not None and thread_key in classifier.get_params():
        classifier.set_params(**{thread_key: 1})
    return FlightPredictor(config, estimator)


def gaussian_diagnostics(records, labels, config, max_rows=5000, predictor=None):
    """Marginal normality and within-class correlation; neither proves Gaussianity."""
    features = extract_rows(records, config)
    numeric = [name for name, value in features[0].items() if not isinstance(value, str)]
    categorical = [name for name in features[0] if name not in numeric]
    matrix = np.asarray([[row[name] for name in numeric] for row in features])
    result = _continuous_diagnostics(matrix, numeric, labels, config['classes'], max_rows)
    result.update(scope='training_only_within_class_raw_numeric_features',
                  categorical_not_gaussian=categorical)
    if predictor is not None:
        transform = predictor.estimator.steps[0][1]
        encoded = transform.transform(features)
        native = isinstance(encoded, pd.DataFrame)
        category_count = (len(transform.base_.encoder_.feature_names_)
                          if transform.base_.encoder_ is not None
                          and not (transform.kind != 'none' and transform.scope == 'all') else 0)
        if native:
            continuous = dense_matrix(encoded.drop(columns=transform.base_.categorical_).to_numpy(),
                                      transform.max_dense_bytes, covariance=True)
            continuous_count = continuous.shape[1]
        else:
            continuous_count = encoded.shape[1] - category_count
            continuous = dense_matrix(encoded[:, :continuous_count], transform.max_dense_bytes, covariance=True)
        names = (transform.base_.numeric_ if transform.kind == 'none'
                 else [f'{transform.kind}_component_{i + 1}' for i in range(continuous_count)])
        result['estimator_input'] = _continuous_diagnostics(continuous, names, labels, config['classes'], max_rows)
        result['estimator_input']['excluded_one_hot_columns'] = category_count
        if native:
            result['estimator_input']['excluded_native_categorical_columns'] = len(transform.base_.categorical_)
    return result


def _continuous_diagnostics(values, names, labels, classes, max_rows):
    result = {'normality': [], 'correlations': []}
    y = np.asarray(labels)
    for label in classes:
        indices = np.flatnonzero(y == label)[:max_rows]
        matrix = values[indices]
        variable = []
        for column, name in enumerate(names):
            row = dict(label=label, feature=name, n=len(indices), statistic=None, p_value=None,
                       q_value=None, status='insufficient_support')
            if len(indices) >= 20:
                column_values = matrix[:, column]
                if np.ptp(column_values) == 0:
                    row['status'] = 'constant'
                else:
                    statistic, p = normaltest(column_values)
                    if np.isfinite(statistic) and np.isfinite(p):
                        row.update(status='tested', statistic=float(statistic), p_value=float(p))
                        variable.append(column)
                    else:
                        row['status'] = 'undefined_numerical_normality'
            result['normality'].append(row)
        if len(variable) > 1:
            correlation = np.corrcoef(matrix[:, variable], rowvar=False)
            for left in range(len(variable)):
                for right in range(left + 1, len(variable)):
                    result['correlations'].append(dict(label=label, left=names[variable[left]],
                        right=names[variable[right]], pearson_r=float(correlation[left, right]),
                        n=len(indices)))
    tested = [row for row in result['normality'] if row['p_value'] is not None]
    for row, q in zip(tested, adjusted_p_values([row['p_value'] for row in tested])):
        row['q_value'] = q
    return result
