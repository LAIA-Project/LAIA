"""Serialized numeric/categorical representation and frozen Delivery reference.

Configurable model/feature/projection comparisons use the shared training engine,
not a second hardcoded tournament or significance-based selection workflow.
"""
from copy import deepcopy

import numpy as np
from scipy import sparse
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, RobustScaler, MaxAbsScaler

from laia_flights.features import extract_rows
from laia_flights.models.predictor import FlightPredictor
from laia_flights.cache import current_cache, fit_identity


class FeatureRepresentation(BaseEstimator, TransformerMixin):
    """Fit numeric scaling/projection and a separate categorical vocabulary.

    The fitted transformer is part of the serialized FlightPredictor. It never
    rebuilds a category vocabulary or projection from an inference batch.
    """
    def __init__(self, mode='all', selected=None, pca_variance=.95, pca_components=None, numeric_scaling='standard'):
        self.mode = mode
        self.selected = selected
        self.pca_variance = pca_variance
        self.pca_components = pca_components
        self.numeric_scaling = numeric_scaling

    def fit(self, X, y=None):
        """Learn vocabulary, scale and projection exclusively from supplied train X."""
        self.__dict__.pop('_training_base_cache_key', None)
        cache, context = current_cache(), fit_identity()
        key = None
        if cache is not None and context is not None:
            key = cache.key('base', context, type(self).__module__, type(self).__qualname__,
                            self.get_params(deep=False), X,
                            None if y is None else list(y))
            hit, state = cache.get('base', key)
            if hit:
                self.__dict__.clear()
                self.__dict__.update(state)
                return self
        self._fit_uncached(X, y)
        if key is not None:
            self._training_base_cache_key = key
            cache.put('base', key, self.__dict__)
        return self

    def _fit_uncached(self, X, y=None):
        if self.mode not in {'all', 'pca', 'lda'}:
            raise ValueError('Unknown representation mode')
        self.names_ = sorted(X[0]) if self.selected is None else list(self.selected)
        if not self.names_ or not set(self.names_) <= set(X[0]):
            raise ValueError('Selected features must be a nonempty subset of extracted inputs')
        self.numeric_ = [n for n in self.names_ if not isinstance(X[0][n], str)]
        self.categorical_ = [n for n in self.names_ if isinstance(X[0][n], str)]
        # Constant calendar components cannot inform a projection and can make
        # covariance estimates rank-deficient.
        if self.mode != 'all':
            self.numeric_ = [n for n in self.numeric_ if np.ptp([row[n] for row in X]) > 0]
        self.scaler_ = None
        self.projection_ = None
        self.dimensions_ = len(self.numeric_)
        scalers = {'standard': StandardScaler, 'robust': RobustScaler, 'maxabs': MaxAbsScaler}
        if self.numeric_scaling not in {*scalers, 'none'}:
            raise ValueError('Unknown numeric scaling')
        if self.mode != 'all' and self.numeric_scaling != 'standard':
            raise ValueError('Projection experiments require standard scaling')
        if self.numeric_:
            self.scaler_ = (scalers[self.numeric_scaling]().fit(self._numeric(X))
                            if self.numeric_scaling != 'none' else None)
            numeric = (self.scaler_.transform(self._numeric(X)) if self.scaler_ is not None
                       else self._numeric(X))
            if self.mode == 'pca':
                self.projection_ = PCA(svd_solver='full').fit(numeric)
                self.dimensions_ = (min(self.pca_components, len(self.projection_.components_))
                    if self.pca_components is not None else
                    int(np.searchsorted(np.cumsum(self.projection_.explained_variance_ratio_), self.pca_variance)+1))
            elif self.mode == 'lda':
                components = min(2, len(self.numeric_), len(np.unique(y))-1)
                self.projection_ = LinearDiscriminantAnalysis(n_components=components, solver='svd').fit(numeric, y)
                self.dimensions_ = self.projection_.transform(numeric).shape[1]
        self.encoder_ = None
        if self.categorical_:
            self.encoder_ = self._fit_categories(X)
        return self

    def _fit_categories(self, X):
        return DictVectorizer(sparse=True).fit(self._categories(X))

    def _numeric(self, X):
        return np.asarray([[row[n] for n in self.numeric_] for row in X], dtype=float)

    def _categories(self, X):
        return [{n: row[n] for n in self.categorical_} for row in X]

    def numeric_transform(self, X):
        """Transform with fitted numeric state."""
        if not self.numeric_:
            return np.empty((len(X), 0))
        values = self.scaler_.transform(self._numeric(X)) if self.scaler_ is not None else self._numeric(X)
        if self.projection_ is not None:
            values = self.projection_.transform(values)[:, :self.dimensions_]
        return values

    def transform(self, X):
        cache, fitted = current_cache(), getattr(self, '_training_base_cache_key', None)
        if cache is None or fitted is None:
            return self._transform_uncached(X)
        key = cache.key('base_matrix', fitted, cache.fitted_identity(self.__dict__), X)
        hit, matrix = cache.get('base_matrix', key)
        if hit:
            return matrix
        matrix = self._transform_uncached(X)
        cache.put('base_matrix', key, matrix)
        return matrix

    def _transform_uncached(self, X):
        numeric = sparse.csr_matrix(self.numeric_transform(X))
        if self.encoder_ is None:
            return numeric
        categorical = self.encoder_.transform(self._categories(X))
        return sparse.hstack([numeric, categorical], format='csr')


def fit_frozen_baseline(records, labels, config):
    """Fit the explicit categorical/robust reference config, including its chosen sources."""
    if set(labels) != set(config['classes']):
        raise ValueError('All three training classes are required')
    run_config = deepcopy(config)
    run_config['experiment'] = dict(model='logistic', mode='all', selected=None,
                                    pca_components=None, pca_variance=.95, numeric_scaling='robust')
    estimator = make_pipeline(
        FeatureRepresentation(numeric_scaling='robust'),
        LogisticRegression(max_iter=1500, random_state=42))
    estimator.fit(extract_rows(records, config), labels)
    return FlightPredictor(run_config, estimator)
