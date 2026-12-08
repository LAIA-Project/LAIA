"""Bounded CatBoost adapter for native pandas categorical columns."""
import inspect

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.utils.validation import check_is_fitted


def _validated_parameters(parameters, classifier_seed):
    from catboost import CatBoostClassifier

    supported = set(inspect.signature(CatBoostClassifier.__init__).parameters) - {'self'}
    unknown = set(parameters) - supported
    if unknown:
        raise ValueError(f'Unknown catboost parameters: {sorted(unknown)}')

    settings = {
        'iterations': 100,
        'depth': 6,
        'learning_rate': 0.1,
        'l2_leaf_reg': 3.0,
        'loss_function': 'MultiClass',
        'random_seed': 42,
        'thread_count': 1,
        'task_type': 'CPU',
        'allow_writing_files': False,
        'save_snapshot': False,
        'verbose': False,
    }
    settings.update(parameters)
    if classifier_seed is not None:
        settings['random_seed'] = classifier_seed

    if str(settings['task_type']).upper() != 'CPU':
        raise ValueError('Supported CatBoost runtime requires CPU training')
    if settings['thread_count'] != 1:
        raise ValueError('CatBoost thread_count is controlled by the execution context')
    if settings['allow_writing_files'] is not False or settings['save_snapshot'] is not False:
        raise ValueError('CatBoost file writing and snapshots are disabled')
    file_paths = ('train_dir', 'snapshot_file', 'output_borders')
    if any(settings.get(key) not in (None, '') for key in file_paths):
        raise ValueError('CatBoost file paths are not supported')
    if settings.get('snapshot_interval') is not None:
        raise ValueError('CatBoost snapshot settings are not supported')
    if settings.get('cat_features') is not None:
        raise ValueError('CatBoost categorical features are inferred from the input DataFrame')
    if settings.get('text_features') is not None:
        raise ValueError('CatBoost text features are not supported')

    gpu_only = ('devices', 'device_config', 'gpu_ram_part',
                'gpu_cat_features_storage', 'data_partition')
    if any(settings.get(key) is not None for key in gpu_only):
        raise ValueError('Supported CatBoost runtime does not accept GPU settings')
    if 'random_state' in parameters:
        raise ValueError('Use classifier_seed or random_seed for CatBoost')
    return settings


def make_catboost_classifier(parameters, classifier_seed=None):
    """Create the native-categorical adapter after validating CatBoost's API."""
    settings = _validated_parameters(dict(parameters), classifier_seed)
    return CatBoostClassifierAdapter(settings)


class CatBoostClassifierAdapter(ClassifierMixin, BaseEstimator):
    """Keep project labels while fitting CatBoost on named native categories."""

    def __init__(self, parameters=None):
        self.parameters = parameters

    @staticmethod
    def _frame(X, expected_columns=None):
        import pandas as pd

        if not isinstance(X, pd.DataFrame):
            raise ValueError('catboost requires a pandas DataFrame with native columns')
        columns = list(X.columns)
        if not columns or any(not isinstance(column, str) for column in columns):
            raise ValueError('catboost requires non-empty string feature names')
        if len(set(columns)) != len(columns):
            raise ValueError('catboost requires unique feature names')
        if expected_columns is not None and columns != list(expected_columns):
            raise ValueError('catboost input columns differ from the fitted feature contract')
        return X.copy()

    @staticmethod
    def _categorical_columns(X):
        import pandas as pd

        return [
            column for column in X.columns
            if (
                pd.api.types.is_object_dtype(X[column].dtype)
                or pd.api.types.is_string_dtype(X[column].dtype)
                or isinstance(X[column].dtype, pd.CategoricalDtype)
                or pd.api.types.is_bool_dtype(X[column].dtype)
            )
        ]

    @staticmethod
    def _normalize_categories(X, categorical_columns):
        for column in categorical_columns:
            if X[column].isna().any():
                raise ValueError('CatBoost categorical inputs must not contain missing values')
            X[column] = X[column].astype(str)
        return X

    def fit(self, X, y, sample_weight=None):
        from catboost import CatBoostClassifier
        from laia_flights.training.execution import fit_booster

        frame = self._frame(X)
        labels = np.asarray(y)
        if labels.ndim != 1 or len(labels) != len(frame):
            raise ValueError('catboost labels must be one-dimensional and match the input rows')

        self.classes_, encoded = np.unique(labels, return_inverse=True)
        self.feature_names_in_ = np.asarray(frame.columns, dtype=object)
        self.n_features_in_ = frame.shape[1]
        self.categorical_features_ = self._categorical_columns(frame)
        frame = self._normalize_categories(frame, self.categorical_features_)

        self.estimator_, self.execution_ = fit_booster(
            'catboost', CatBoostClassifier, self.parameters or {}, frame, encoded,
            sample_weight=sample_weight,
            fit_options={'cat_features': self.categorical_features_},
        )
        return self

    def _inference_frame(self, X):
        check_is_fitted(self)
        frame = self._frame(X, self.feature_names_in_)
        return self._normalize_categories(frame, self.categorical_features_)

    def predict_proba(self, X):
        frame = self._inference_frame(X)
        probabilities = np.asarray(
            self.estimator_.predict_proba(frame, thread_count=1, task_type='CPU'), dtype=np.float64,
        )
        estimator_classes = np.asarray(self.estimator_.classes_)
        order = [int(np.flatnonzero(estimator_classes == index)[0])
                 for index in range(len(self.classes_))]
        probabilities = probabilities[:, order]
        return probabilities / probabilities.sum(axis=1, keepdims=True)

    def predict(self, X):
        probabilities = self.predict_proba(X)
        return self.classes_[np.argmax(probabilities, axis=1)]
