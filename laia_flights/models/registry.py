"""Explicit research classifiers and memory-bounded dense conversion."""
import inspect
import numpy as np
from scipy import sparse
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.covariance import LedoitWolf
from sklearn.utils.validation import check_is_fitted


def dense_matrix(X, max_dense_bytes, *, covariance=False):
    rows, columns = X.shape
    required = rows * columns * 8
    if covariance:
        required += columns * columns * 8
    if required > max_dense_bytes:
        raise ValueError(f'Dense matrix/covariance requires at least {required} bytes; '
                         f'configured limit is {max_dense_bytes}')
    return X.toarray() if sparse.issparse(X) else np.asarray(X, dtype=float)


class DenseInput(TransformerMixin, BaseEstimator):
    def __init__(self, max_dense_bytes=268435456, covariance=False):
        self.max_dense_bytes = max_dense_bytes
        self.covariance = covariance

    def fit(self, X, y=None):
        dense_matrix(X, self.max_dense_bytes, covariance=self.covariance)
        return self

    def transform(self, X):
        return dense_matrix(X, self.max_dense_bytes, covariance=self.covariance)


class MinimumDistanceCentroid(ClassifierMixin, BaseEstimator):
    """Euclidean nearest class mean with equal class treatment; no probabilities."""
    def fit(self, X, y):
        if sparse.issparse(X):
            self.classes_ = np.unique(y)
            self.centroids_ = np.asarray([np.asarray(X[np.asarray(y) == label].mean(axis=0)).ravel()
                                         for label in self.classes_])
        else:
            X, y = np.asarray(X, dtype=float), np.asarray(y)
            self.classes_ = np.unique(y)
            self.centroids_ = np.asarray([X[y == label].mean(axis=0) for label in self.classes_])
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        from sklearn.metrics import pairwise_distances_argmin
        check_is_fitted(self)
        return self.classes_[pairwise_distances_argmin(X, self.centroids_, metric='euclidean')]


class MahalanobisCentroid(MinimumDistanceCentroid):
    """Nearest centroid with a pooled, shrinkage within-class covariance.

    Equal class treatment; distances are not calibrated class probabilities.
    """
    def fit(self, X, y):
        X, y = np.asarray(X, dtype=float), np.asarray(y)
        self.classes_ = np.unique(y)
        self.centroids_ = np.asarray([X[y == label].mean(axis=0) for label in self.classes_])
        residuals = X.copy()
        for label, centroid in zip(self.classes_, self.centroids_):
            residuals[y == label] -= centroid
        self.precision_ = LedoitWolf(assume_centered=True).fit(residuals).precision_
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        check_is_fitted(self)
        distances = [np.einsum('ij,jk,ik->i', X - center, self.precision_, X - center)
                     for center in self.centroids_]
        return self.classes_[np.argmin(distances, axis=0)]


class FisherLDA(ClassifierMixin, BaseEstimator):
    """Fisher discriminant projection followed by equal-prior nearest centroid."""
    def __init__(self, n_components=2, tol=1e-4):
        self.n_components = n_components
        self.tol = tol

    def fit(self, X, y):
        from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
        self.classes_ = np.unique(y)
        if type(self.n_components) is not int or not 1 <= self.n_components <= 2:
            raise ValueError('Fisher LDA requires one or two components')
        if not any(np.any(np.ptp(X[np.asarray(y) == label], axis=0)) for label in self.classes_):
            raise ValueError('Fisher LDA has no within-class variation')
        self.projection_ = LinearDiscriminantAnalysis(
            solver='svd', n_components=min(self.n_components, X.shape[1], len(self.classes_) - 1),
            priors=np.full(len(self.classes_), 1 / len(self.classes_)), tol=self.tol)
        projected = self.projection_.fit_transform(X, y)
        if not projected.shape[1]:
            raise ValueError('Fisher LDA has no discriminant directions')
        self.classifier_ = MinimumDistanceCentroid().fit(projected, y)
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        check_is_fitted(self)
        return self.classifier_.predict(self.projection_.transform(X))


class XGBoostClassifier(ClassifierMixin, BaseEstimator):
    """Encode project string labels for CPU-portable optional booster training."""
    def __init__(self, parameters=None):
        self.parameters = parameters

    def fit(self, X, y, sample_weight=None):
        from xgboost import XGBClassifier
        self.classes_, encoded = np.unique(y, return_inverse=True)
        from laia_flights.training.execution import fit_booster
        self.estimator_, self.execution_ = fit_booster('xgboost', XGBClassifier, self.parameters or {}, X, encoded, sample_weight=sample_weight)
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        check_is_fitted(self)
        return self.classes_[self.estimator_.predict(X).astype(int)]

    def predict_proba(self, X):
        check_is_fitted(self)
        probabilities = np.asarray(self.estimator_.predict_proba(X), dtype=float)
        # XGBoost's float32 output can exceed sklearn's float64 sum tolerance.
        return probabilities / probabilities.sum(axis=1, keepdims=True)


class LightGBMClassifier(XGBoostClassifier):
    """Label adapter using the fitted booster for unnamed encoded matrices."""
    def fit(self, X, y, sample_weight=None):
        from lightgbm import LGBMClassifier
        self.classes_, encoded = np.unique(y, return_inverse=True)
        from laia_flights.training.execution import fit_booster
        self.estimator_, self.execution_ = fit_booster('lightgbm', LGBMClassifier, self.parameters or {}, X, encoded, sample_weight=sample_weight)
        self.n_features_in_ = X.shape[1]
        return self

    def predict_proba(self, X):
        check_is_fitted(self)
        # Encoded matrices have no names; the booster avoids sklearn's warning
        # about LightGBM's automatically generated training column names.
        booster = self.estimator_.booster_
        probabilities = np.asarray(booster.predict(X, num_threads=booster.params['num_threads']),
                                   dtype=np.float64)
        if probabilities.ndim == 1:
            probabilities = np.column_stack([1 - probabilities, probabilities])
        return probabilities / probabilities.sum(axis=1, keepdims=True)

    def predict(self, X):
        probabilities = self.predict_proba(X)
        return self.classes_[np.argmax(probabilities, axis=1)]


LEGACY_MODEL_NAMES = {
    'logistic', 'mdc', 'mahalanobis', 'lda', 'fisher_lda', 'gaussian_nb', 'qda',
    'knn', 'svm', 'tree', 'forest', 'adaboost', 'xgboost', 'lightgbm',
}
MODEL_NAMES = LEGACY_MODEL_NAMES | {'catboost', 'extra_trees', 'balanced_forest'}
DENSE_MODELS = {'mahalanobis', 'lda', 'fisher_lda', 'gaussian_nb', 'qda'}
COVARIANCE_MODELS = {'mahalanobis', 'lda', 'fisher_lda', 'qda'}


def make_classifier(name, parameters, classifier_seed=None):
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis
    from sklearn.ensemble import AdaBoostClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import GaussianNB
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.svm import SVC
    from sklearn.tree import DecisionTreeClassifier

    factories = {
        'logistic': (LogisticRegression, {'max_iter': 1500, 'random_state': 42}),
        'mdc': (MinimumDistanceCentroid, {}),
        'mahalanobis': (MahalanobisCentroid, {}),
        'lda': (LinearDiscriminantAnalysis, {'solver': 'svd'}),
        'fisher_lda': (FisherLDA, {}),
        'gaussian_nb': (GaussianNB, {}),
        'qda': (QuadraticDiscriminantAnalysis, {}),
        'knn': (KNeighborsClassifier, {'n_neighbors': 5, 'n_jobs': 1}),
        'svm': (SVC, {'kernel': 'rbf', 'probability': False, 'random_state': 42}),
        'tree': (DecisionTreeClassifier, {'max_depth': 6, 'min_samples_leaf': 10, 'random_state': 42}),
        'forest': (RandomForestClassifier, {'n_estimators': 64, 'max_depth': 10,
                                          'min_samples_leaf': 5, 'n_jobs': 1, 'random_state': 42}),
        'adaboost': (AdaBoostClassifier, {'n_estimators': 50, 'random_state': 42}),
    }
    if name == 'xgboost':
        from xgboost import XGBClassifier
        defaults = dict(n_estimators=64, max_depth=6, n_jobs=1, random_state=42,
                        tree_method='hist', device='cpu', eval_metric='mlogloss')
        unknown = set(parameters) - set(XGBClassifier().get_params())
        if unknown:
            raise ValueError(f'Unknown xgboost parameters: {sorted(unknown)}')
        settings = dict(defaults, **parameters)
        if classifier_seed is not None:
            settings['random_state'] = classifier_seed
        if settings['device'] != 'cpu' or settings.get('tree_method') == 'gpu_hist':
            raise ValueError('Supported XGBoost runtime requires CPU training')
        return XGBoostClassifier(settings)
    if name == 'catboost':
        from laia_flights.models.catboost import make_catboost_classifier
        return make_catboost_classifier(parameters, classifier_seed)
    if name == 'balanced_forest':
        from imblearn.ensemble import BalancedRandomForestClassifier

        defaults = dict(n_estimators=100, max_depth=12, min_samples_leaf=2,
                        max_features='sqrt', n_jobs=1, random_state=42,
                        sampling_strategy='all', replacement=True, bootstrap=False)
        classifier = BalancedRandomForestClassifier(**defaults)
        unknown = set(parameters) - set(classifier.get_params())
        if unknown:
            raise ValueError(f'Unknown balanced_forest parameters: {sorted(unknown)}')
        settings = dict(defaults, **parameters)
        required = {'sampling_strategy': 'all', 'replacement': True, 'bootstrap': False}
        if any(settings[key] != value for key, value in required.items()):
            raise ValueError('balanced_forest requires per-tree balanced sampling')
        if classifier_seed is not None:
            settings['random_state'] = classifier_seed
        return BalancedRandomForestClassifier(**settings)
    if name == 'lightgbm':
        from lightgbm import LGBMClassifier
        factories[name] = (LGBMClassifier, dict(n_estimators=64, max_depth=6,
                            n_jobs=1, random_state=42, device_type='cpu',
                            deterministic=True, force_col_wise=True, verbosity=-1))
    if name not in factories:
        if name == 'extra_trees':
            from sklearn.ensemble import ExtraTreesClassifier

            factories[name] = (ExtraTreesClassifier, {
                'n_estimators': 100, 'max_depth': 12, 'min_samples_leaf': 2,
                'max_features': 'sqrt', 'n_jobs': 1, 'random_state': 42,
            })
        else:
            raise ValueError(f'Unsupported research model: {name}')
    factory, defaults = factories[name]
    classifier = factory(**defaults)
    unknown = set(parameters) - set(classifier.get_params())
    if unknown:
        raise ValueError(f'Unknown {name} parameters: {sorted(unknown)}')
    classifier.set_params(**parameters)
    if classifier_seed is not None and 'random_state' in classifier.get_params():
        classifier.set_params(random_state=classifier_seed)
    if name == 'lightgbm' and classifier.get_params()['device_type'] != 'cpu':
        raise ValueError('Supported LightGBM runtime requires CPU training')
    if name == 'lightgbm':
        return LightGBMClassifier(classifier.get_params())
    return classifier


_INTRINSIC_BALANCING = (
    "Per-tree balanced sampling with sampling_strategy='all', replacement=True, "
    "and bootstrap=False; each tree receives internally resampled classes."
)


def model_capabilities(name, parameters=None):
    """Report fit support and preprocessing/balancing requirements for a model."""
    if name not in MODEL_NAMES:
        raise ValueError(f'Unsupported research model: {name}')
    classifier = make_classifier(name, parameters or {})
    return {
        'sample_weight': 'sample_weight' in inspect.signature(classifier.fit).parameters,
        'native_categorical': name == 'catboost',
        'intrinsic_balancing': _INTRINSIC_BALANCING if name == 'balanced_forest' else None,
    }
