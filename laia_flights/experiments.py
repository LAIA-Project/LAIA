"""Train-only L03-style screening, numeric projections and model comparisons.

All inputs first pass through the shared leakage-safe configuration. Categorical
identities stay categorical: neither H-tests nor PCA/LDA operate on airport IDs
invented by assigning arbitrary numbers to their names.
"""
from copy import deepcopy
import time

import numpy as np
from scipy import sparse
from scipy.stats import chi2_contingency, kruskal
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .evaluation import evaluate
from .features import feature_rows, split_for_date, with_profile
from .model import FlightPredictor


def extract_rows(records, config):
    """Use the serving extractor in bounded batches, retaining record order."""
    result = []
    size = config['max_batch_size']
    for start in range(0, len(records), size):
        result.extend(feature_rows(records[start:start + size], config))
    return result


def adjusted_p_values(values):
    """Benjamini–Hochberg FDR adjustment for the finite tests in one family."""
    values = np.asarray(values, dtype=float)
    if not len(values):
        return []
    order = np.argsort(values)
    scaled = values[order] * len(values) / np.arange(1, len(values) + 1)
    adjusted = np.minimum.accumulate(scaled[::-1])[::-1].clip(0, 1)
    result = np.empty(len(values))
    result[order] = adjusted
    return result.tolist()


def training_associations(features, labels):
    """Compare every extracted feature across the training classes.

    Numeric features use Kruskal–Wallis H and H-based eta-squared effect size;
    categories use chi-square and Cramer's V. Constant/undefined tests remain
    explicitly unavailable. All valid p-values share one FDR correction family.
    Flights are dependent within days, so these remain exploratory statistics.
    """
    if not features or len(features) != len(labels):
        raise ValueError('Aligned nonempty training features/labels required')
    y = np.asarray(labels)
    classes = np.unique(y)
    if len(classes) < 2:
        raise ValueError('Association analysis requires at least two classes')
    results = []
    for name in sorted(features[0]):
        values = np.asarray([row[name] for row in features])
        categorical = isinstance(features[0][name], str)
        row = dict(feature=name, kind='categorical' if categorical else 'numeric',
                   n=len(y), unique=int(len(np.unique(values))), statistic=None,
                   p_value=None, q_value=None, effect_size=None,
                   method='chi_square' if categorical else 'kruskal_wallis',
                   effect_measure='cramers_v' if categorical else 'eta_squared_h',
                   status='constant')
        if row['unique'] > 1:
            if categorical:
                categories, index = np.unique(values, return_inverse=True)
                table = np.zeros((len(categories), len(classes)), dtype=int)
                for j, label in enumerate(classes):
                    table[:, j] = np.bincount(index[y == label], minlength=len(categories))
                statistic, p, _, expected = chi2_contingency(table, correction=False)
                effect = np.sqrt(statistic / (len(y) * min(table.shape[0]-1, table.shape[1]-1)))
                row['expected_cells_below_5_fraction'] = float(np.mean(expected < 5))
            else:
                statistic, p = kruskal(*[values[y == label].astype(float) for label in classes])
                effect = max(0, (statistic - len(classes) + 1) / (len(y) - len(classes))) if len(y) > len(classes) else 0
            row.update(statistic=float(statistic), p_value=float(p),
                       effect_size=float(effect), status='tested')
        results.append(row)
    valid = [r for r in results if r['p_value'] is not None]
    for row, q in zip(valid, adjusted_p_values([r['p_value'] for r in valid])):
        row['q_value'] = q
    return results


def retain_cyclic_pairs(names, available):
    """Retain both coordinates when a screen selects either half of a cycle."""
    names = set(names)
    for name in list(names):
        if name.endswith(('_sin', '_cos')):
            names.update(n for n in available if n in {name[:-4]+'_sin', name[:-4]+'_cos'})
    return sorted(names)


class FeatureRepresentation(BaseEstimator, TransformerMixin):
    """Fit numeric scaling/projection and a separate categorical vocabulary.

    The fitted transformer is part of the serialized FlightPredictor. It never
    rebuilds a category vocabulary or projection from an inference batch.
    """
    def __init__(self, mode='all', selected=None, pca_variance=.95, pca_components=None):
        self.mode = mode
        self.selected = selected
        self.pca_variance = pca_variance
        self.pca_components = pca_components

    def fit(self, X, y=None):
        """Learn vocabulary, scale and projection exclusively from supplied train X."""
        if self.mode not in {'all', 'pca', 'lda'}:
            raise ValueError('Unknown representation mode')
        self.names_ = sorted(X[0]) if self.selected is None else list(self.selected)
        if not self.names_ or not set(self.names_) <= set(X[0]):
            raise ValueError('Selected features must be a nonempty subset of extracted inputs')
        self.numeric_ = [n for n in self.names_ if not isinstance(X[0][n], str)]
        self.categorical_ = [n for n in self.names_ if isinstance(X[0][n], str)]
        # Constant calendar components (notably year in 2022) cannot inform a
        # projection and can make covariance estimates rank-deficient.
        if self.mode != 'all':
            self.numeric_ = [n for n in self.numeric_ if np.ptp([row[n] for row in X]) > 0]
        self.scaler_ = None
        self.projection_ = None
        self.dimensions_ = len(self.numeric_)
        if self.numeric_:
            self.scaler_ = StandardScaler().fit(self._numeric(X))
            numeric = self.scaler_.transform(self._numeric(X))
            if self.mode == 'pca':
                # Fit the full training scree spectrum, then retain a fixed count
                # or enough components for the prespecified variance target.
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
            self.encoder_ = DictVectorizer(sparse=True).fit(self._categories(X))
        return self

    def _numeric(self, X):
        return np.asarray([[row[n] for n in self.numeric_] for row in X], dtype=float)

    def _categories(self, X):
        return [{n: row[n] for n in self.categorical_} for row in X]

    def numeric_transform(self, X):
        """Transform with fitted numeric state for both prediction and plots."""
        if not self.numeric_:
            return np.empty((len(X), 0))
        values = self.scaler_.transform(self._numeric(X))
        if self.projection_ is not None:
            values = self.projection_.transform(values)[:, :self.dimensions_]
        return values

    def transform(self, X):
        numeric = sparse.csr_matrix(self.numeric_transform(X))
        if self.encoder_ is None:
            return numeric
        categorical = self.encoder_.transform(self._categories(X))
        return sparse.hstack([numeric, categorical], format='csr')


def fit_experiment(records, labels, config, *, model='logistic', mode='all', selected=None,
                   pca_components=None):
    """Fit a complete shared-contract predictor for one bounded experiment."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.tree import DecisionTreeClassifier
    classifiers = {
        'logistic': LogisticRegression(max_iter=1500, random_state=42),
        'tree': DecisionTreeClassifier(max_depth=6, min_samples_leaf=10, random_state=42),
        'forest': RandomForestClassifier(n_estimators=64, max_depth=10,
                    min_samples_leaf=5, n_jobs=1, random_state=42)}
    if model not in classifiers or set(labels) != set(config['classes']):
        raise ValueError('A supported model and all three training classes are required')
    run_config = deepcopy(config)
    run_config['experiment'] = dict(model=model, mode=mode, selected=selected,
                                    pca_components=pca_components, pca_variance=.95)
    estimator = make_pipeline(FeatureRepresentation(mode=mode, selected=selected,
                              pca_components=pca_components), classifiers[model])
    estimator.fit(extract_rows(records, config), labels)
    return FlightPredictor(run_config, estimator)


def univariate_auc(features, labels, dates, classes):
    """Rank one-feature models on a chronological holdout *inside training*.

    Outer validation remains reserved for comparing configurations. AUC is an
    effect/ranking score, not a hypothesis-test p-value. No random row split or
    score inversion is used, and unsupported inner splits are explicit.
    """
    from sklearn.metrics import roc_auc_score
    days = sorted(set(dates))
    results = []
    cutoff = days[max(1, int(len(days)*.7))] if len(days) > 1 else None
    left = [i for i,d in enumerate(dates) if cutoff is not None and d < cutoff]
    right = [i for i,d in enumerate(dates) if cutoff is not None and d >= cutoff]
    supported = left and right and all(set(labels[i] for i in side)==set(classes) for side in (left,right))
    for name in sorted(features[0]):
        result = dict(feature=name, macro_ovr_auc=None, status='unsupported_inner_split',
                      inner_validation_start=cutoff, inner_train_n=len(left), inner_validation_n=len(right))
        if supported:
            train = [features[i] for i in left]
            validation = [features[i] for i in right]
            if len({row[name] for row in train}) == 1:
                result['status'] = 'constant_inner_training'
            else:
                estimator = make_pipeline(FeatureRepresentation(selected=[name]),
                    LogisticRegression(max_iter=1500, random_state=42))
                estimator.fit(train, [labels[i] for i in left])
                probability = estimator.predict_proba(validation)
                result.update(status='measured', macro_ovr_auc=float(roc_auc_score(
                    [labels[i] for i in right], probability, labels=estimator.classes_,
                    multi_class='ovr', average='macro')))
        results.append(result)
    return results


def run_comparison(train_rows, y_train, validation_rows, y_validation, config,
                   profiles=('numeric','textual','cyclical'),
                   models=('logistic','tree','forest'), alpha=.05, minimum_auc=.52,
                   minimum_eta_squared=.01, minimum_cramers_v=.05):
    """Screen on training and compare six representations on the same validation.

    Returns the fitted candidates, screening evidence and per-run metrics. Empty
    screens explicitly fall back to all features; failed projections are recorded
    rather than silently presented as a successful different representation.
    """
    for name, rows in [('train',train_rows),('validation',validation_rows)]:
        if not rows or any(split_for_date(r['FL_DATE'],config)!=name for r in rows):
            raise ValueError('Train and validation records must match their disjoint configured periods')
    if len(train_rows)!=len(y_train) or len(validation_rows)!=len(y_validation):
        raise ValueError('Aligned rows/labels required')
    evidence, fitted, comparisons = {}, {}, []
    for profile in profiles:
        candidate = with_profile(config, profile)
        features = extract_rows(train_rows, candidate)
        association = training_associations(features, y_train)
        auc = univariate_auc(features, y_train, [r['FL_DATE'] for r in train_rows], config['classes'])
        h_selected = retain_cyclic_pairs([r['feature'] for r in association
            if r['q_value'] is not None and r['q_value']<=alpha and
            r['effect_size'] >= (minimum_cramers_v if r['kind']=='categorical' else minimum_eta_squared)], features[0])
        auc_selected = retain_cyclic_pairs([r['feature'] for r in auc
            if r['macro_ovr_auc'] is not None and r['macro_ovr_auc']>=minimum_auc], features[0])
        evidence[profile] = dict(associations=association, univariate_auc=auc,
            h_selected=h_selected, auc_selected=auc_selected, alpha=alpha, minimum_auc=minimum_auc,
            minimum_eta_squared=minimum_eta_squared, minimum_cramers_v=minimum_cramers_v)
        variants = [('all', 'all', None, None),
                    ('h_selected','all',h_selected or None,None),
                    ('auc_selected','all',auc_selected or None,None),
                    ('pca_95','pca',None,None),('pca_2','pca',None,2),('lda_2','lda',None,None)]
        for variant, mode, selected, pca_count in variants:
            for model in models:
                key = f'{profile}/{variant}/{model}'
                start = time.monotonic()
                info = dict(run=key, profile=profile, variant=variant, model=model,
                    selection_fallback_to_all=variant in {'h_selected','auc_selected'} and selected is None,
                    selected_features=selected or sorted(features[0]))
                try:
                    predictor = fit_experiment(train_rows, y_train, candidate, model=model,
                        mode=mode, selected=selected, pca_components=pca_count)
                    metrics = evaluate(predictor, validation_rows, y_validation)
                    fitted[key] = predictor
                    info.update(status='evaluated', metrics=metrics,
                        numeric_dimensions=predictor.estimator.steps[0][1].dimensions_,
                        macro_f1=metrics['classification_report']['macro avg']['f1-score'],
                        macro_ovr_auc=metrics['macro_ovr_auc'], severe_ap=metrics['severe_ap'],
                        severe_recall=metrics['classification_report']['severe_delay']['recall'])
                except (ValueError, np.linalg.LinAlgError) as exc:
                    info.update(status='failed', reason=str(exc))
                info['elapsed_seconds'] = time.monotonic()-start
                comparisons.append(info)
    return dict(screening=evidence, models=fitted, comparison=comparisons,
                test_evaluated=False)
