"""Explicit post-development finalist selection on shared, streamed Q4 flights."""
from collections import Counter
from datetime import date
import json
import random

import numpy as np

from laia_flights.data import canonical_row, csv_record, iter_csv, severity
from laia_flights.features import InputError
from laia_flights.training.evaluation import metric_scores

ROLE = 'selection_validation_not_independent_test'


def prepare_population(paths, config, destination, comparison, check):
    """Read Q4 labels only after finalists are frozen; optional reservoir cap."""
    if config['splits']['test'] != {'start': '2023-10-01', 'end': '2024-01-01'}:
        raise ValueError('Q4 comparison requires the October–December 2023 test partition')
    counts = Counter()
    months = Counter()
    cap = comparison.get('max_rows')
    rng = random.Random(comparison['seed'])
    reservoir = []
    with destination.open('x') as stream:
        for raw in iter_csv(paths):
            check()
            counts['raw'] += 1
            row = canonical_row(raw, config)
            raw_date = row.get('FL_DATE')
            try:
                parsed = date.fromisoformat(raw_date)
                if parsed.isoformat() != raw_date:
                    raise ValueError('Noncanonical date')
            except (TypeError, ValueError):
                counts['invalid_date'] += 1
                continue
            if not '2023-10-01' <= raw_date < '2024-01-01':
                counts['outside_q4'] += 1
                continue
            counts['q4_raw'] += 1
            months[raw_date[:7]] += 1
            label, reason = severity(row)
            if reason:
                counts[reason] += 1
                continue
            try:
                record = csv_record(row, config)
            except InputError:
                counts['invalid_predictor'] += 1
                continue
            counts['eligible'] += 1
            item = dict(record=record, label=label)
            if cap is None:
                stream.write(json.dumps(item) + '\n')
            elif len(reservoir) < cap:
                reservoir.append(item)
            else:
                index = rng.randrange(counts['eligible'])
                if index < cap:
                    reservoir[index] = item
        if cap is not None:
            for item in reservoir:
                stream.write(json.dumps(item) + '\n')
    retained = counts['eligible'] if cap is None else len(reservoir)
    if not retained:
        raise ValueError('Q4 comparison has no eligible flights')
    if set(months) != {'2023-10', '2023-11', '2023-12'}:
        raise ValueError('Q4 comparison inputs must cover October, November and December 2023')
    return dict(role=ROLE, start='2023-10-01', end='2024-01-01',
                population='full' if cap is None else 'reservoir_sample',
                max_rows=cap, seed=comparison['seed'], rows=retained, counts=dict(counts),
                raw_month_counts=dict(months))


def metrics_from_matrix(matrix, classes):
    """Exact classification metrics from additive counts, not batch averages."""
    total = int(matrix.sum())
    if not total:
        raise ValueError('Q4 evaluation requires nonempty predictions')
    support = matrix.sum(axis=1)
    predicted = matrix.sum(axis=0)
    report = {}
    for i, label in enumerate(classes):
        precision = float(matrix[i, i] / predicted[i]) if predicted[i] else 0.0
        recall = float(matrix[i, i] / support[i]) if support[i] else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        report[label] = dict(precision=precision, recall=recall, **{'f1-score': f1},
                             support=int(support[i]))
    report['accuracy'] = float(np.trace(matrix) / total)
    for name, weights in [('macro avg', np.ones(len(classes)) / len(classes)),
                          ('weighted avg', support / total)]:
        report[name] = {key: float(sum(weights[i] * report[label][key]
                                      for i, label in enumerate(classes)))
                        for key in ('precision', 'recall', 'f1-score')}
        report[name]['support'] = total
    return dict(class_order=classes, support=dict(zip(classes, map(int, support))),
                classification_report=report, confusion_matrix=matrix.tolist())


def evaluate_population(predictor, population, check, minimum_support=30):
    """Bounded-memory inference; no fitting or Q4-based threshold tuning."""
    from sklearn.metrics import confusion_matrix, log_loss

    classes = predictor.config['classes']
    matrix = np.zeros((len(classes), len(classes)), dtype=np.int64)
    subgroups = {field: {} for field in ('OP_UNIQUE_CARRIER', 'ORIGIN')}
    rows, labels = [], []
    loss_sum = 0.0

    def consume():
        nonlocal loss_sum
        check()
        predictions = predictor.predict(rows)
        matrix[:] += confusion_matrix(labels, predictions, labels=classes)
        if predictor.supports_probabilities:
            probabilities = predictor.predict_proba(rows)
            ordered = probabilities[:, [classes.index(c) for c in sorted(classes)]]
            loss_sum += log_loss(labels, ordered, labels=sorted(classes)) * len(rows)
        for field, groups in subgroups.items():
            for row, actual, prediction in zip(rows, labels, predictions):
                group = groups.setdefault(row[field], np.zeros_like(matrix))
                group[classes.index(actual), classes.index(prediction)] += 1
        check()

    with population.open() as stream:
        for line in stream:
            item = json.loads(line)
            rows.append(item['record'])
            labels.append(item['label'])
            if len(rows) == predictor.config['max_batch_size']:
                consume()
                rows, labels = [], []
    if rows:
        consume()
    metrics = metrics_from_matrix(matrix, classes)
    if any(not metrics['support'][label] for label in classes):
        raise ValueError('Q4 comparison population must contain all three classes')
    metrics.update(probability_metrics_status=(
        'log_loss_only_auc_ap_unavailable_streaming' if predictor.supports_probabilities
        else 'unavailable_no_predict_proba'),
        log_loss=loss_sum / int(matrix.sum()) if predictor.supports_probabilities else None,
        macro_ovr_auc=None, severe_ap=None)
    return dict(metrics=metrics, scores=metric_scores(metrics),
                subgroups={field: {
                    group: dict(n=int(counts.sum()), status='insufficient_support')
                    if counts.sum() < minimum_support else
                    dict(n=int(counts.sum()), status='evaluated',
                         metrics=metrics_from_matrix(counts, classes))
                    for group, counts in groups.items()} for field, groups in subgroups.items()})
