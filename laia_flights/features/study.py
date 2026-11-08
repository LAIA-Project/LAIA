"""Train-only descriptive feature evidence and deterministic encoding recipes.

No classifiers, projections, model ranking or validation labels are used here.
Associations are exploratory, not automatic feature-selection decisions.
"""
from collections import Counter
from copy import deepcopy

import numpy as np
from scipy.stats import chi2_contingency, kruskal

from laia_flights.features import extract_rows, input_fields, split_for_date, validate_config


def study_config(config, date_encoding='categorical', clock_encoding='categorical',
                 drop_sources=()):
    """Explicit date/clock factors shared by configurable training and diagnostics."""
    result = deepcopy(config)
    base = [deepcopy(f) for f in config['profiles']['numeric']
            if f['source'] not in {'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME'}]
    if date_encoding not in {'numeric', 'categorical', 'cyclic', 'cyclic_trend'}:
        raise ValueError('Unknown date encoding')
    if clock_encoding not in {'numeric', 'categorical', 'cyclic'}:
        raise ValueError('Unknown clock encoding')
    for name, part, period in [('month', 'month', 12), ('day_of_month', 'day', 'days_in_month'),
                               ('day_of_week', 'weekday', 7)]:
        cyclic = date_encoding.startswith('cyclic')
        spec = dict(name=name, source='FL_DATE', extract=part,
                    encoding='cyclic' if cyclic else date_encoding)
        if cyclic:
            spec.update(period=period, offset=1)
        base.append(spec)
    # A constant 2022 year cannot estimate a temporal trend.
    if date_encoding == 'cyclic_trend':
        base.append(dict(name='ordinal_day', source='FL_DATE', extract='ordinal_day', encoding='numeric'))
    for source, prefix in [('CRS_DEP_TIME', 'departure'), ('CRS_ARR_TIME', 'arrival')]:
        if clock_encoding == 'cyclic':
            base.append(dict(name=prefix+'_time', source=source, extract='minutes_since_midnight',
                             encoding='cyclic', period=1440, offset=0))
        else:
            for part in ('hour', 'minute'):
                base.append(dict(name=prefix+'_'+part, source=source, extract=part, encoding=clock_encoding))
    result['profiles']['baseline_study'] = [f for f in base if f['source'] not in drop_sources]
    result['active_profile'] = 'baseline_study'
    validate_config(result)
    return result


def adjusted_p_values(values):
    """Benjamini–Hochberg adjustment for finite p-values in one test family."""
    values = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(values)) or np.any((values < 0) | (values > 1)):
        raise ValueError('P-values must be finite and between zero and one')
    if not len(values):
        return []
    order = np.argsort(values)
    scaled = values[order] * len(values) / np.arange(1, len(values) + 1)
    adjusted = np.minimum.accumulate(scaled[::-1])[::-1].clip(0, 1)
    result = np.empty(len(values))
    result[order] = adjusted
    return result.tolist()


def training_associations(features, labels):
    """Exploratory H/chi-square tests and effect sizes; no learned estimator.

    Nominal identities are never assigned artificial numeric distances. Constant
    tests remain unavailable. Flights share days/routes, so independence-based
    p-values and their FDR adjustment do not establish generalization or causality.
    """
    if not features or len(features) != len(labels):
        raise ValueError('Aligned nonempty training features/labels required')
    if any(set(row) != set(features[0]) for row in features):
        raise ValueError('Every feature row must have identical keys')
    y = np.asarray(labels)
    classes = np.unique(y)
    if len(classes) < 2:
        raise ValueError('Association analysis requires at least two classes')
    results = []
    for name in sorted(features[0]):
        values = np.asarray([row[name] for row in features])
        categorical = isinstance(features[0][name], str)
        if not categorical and not np.all(np.isfinite(values.astype(float))):
            raise ValueError('Numeric associations require finite values')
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
    """Retain both coordinates when explicitly selecting either half of a cycle."""
    names = set(names)
    for name in list(names):
        if name.endswith(('_sin', '_cos')):
            names.update(n for n in available if n in {name[:-4]+'_sin', name[:-4]+'_cos'})
    return sorted(names)


def feature_evidence(records, labels, config):
    """Describe a bounded training sample without fitting or selecting a model."""
    validate_config(config)
    if not records or len(records) != len(labels):
        raise ValueError('Aligned nonempty training records/labels required')
    if any(split_for_date(row['FL_DATE'], config) != 'train' for row in records):
        raise ValueError('Feature evidence accepts training-period records only')
    if not set(labels) <= set(config['classes']):
        raise ValueError('Labels must belong to the configured severity classes')
    features = extract_rows(records, config)
    groups = {}
    for field in ('FL_DATE', 'OP_UNIQUE_CARRIER', 'ORIGIN'):
        counters = {}
        for record, label in zip(records, labels):
            key = record[field][:7] if field == 'FL_DATE' else record[field]
            counters.setdefault(key, Counter())[label] += 1
        groups[field] = [
            dict(group=key, n=sum(count.values()),
                 class_counts={label: count[label] for label in config['classes']},
                 class_proportions={label: count[label]/sum(count.values()) for label in config['classes']})
            for key, count in sorted(counters.items())
        ]
    return dict(
        analysis='training_only_descriptive', model_fitted=False,
        validation_evaluated=False, test_evaluated=False,
        n=len(records), distinct_dates=len({row['FL_DATE'] for row in records}),
        date_start=min(row['FL_DATE'] for row in records),
        date_end=max(row['FL_DATE'] for row in records),
        class_counts={label: labels.count(label) for label in config['classes']},
        raw_sources=input_fields(config),
        availability={name: config['fields'][name] for name in sorted(config['fields'])},
        associations=training_associations(features, labels), subgroups=groups,
        limitations=[
            'Reservoir-sample evidence, not full-population feature importance.',
            'Complete-input sampling can exclude flights with a missing optional arrival clock.',
            'Day/route dependence and sparse categories limit hypothesis-test interpretation.',
            'Calendar/clock linear associations do not capture circular boundaries.',
            'No causal effects, automatic keep/drop rules or best-model claims.',
            'Sampled raw records lack a unique scheduled-flight key; no duplicate-flight conclusion.',
        ])
