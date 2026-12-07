"""Explicit class/probability order and subgroup support for development results."""
from collections import Counter


def chronological_folds(rows, labels, classes, n_splits=5, *, allow_single=False):
    """Expanding windows over whole dates, never splitting a day across sides."""
    if type(n_splits) is not int or n_splits < (1 if allow_single else 2):
        raise ValueError('At least two chronological folds are required')
    if not rows or len(rows) != len(labels):
        raise ValueError('Aligned nonempty records and labels are required')
    days = sorted({row['FL_DATE'] for row in rows})
    if len(days) < n_splits + 1:
        if n_splits == 5:
            raise ValueError('At least six distinct development dates are required for five folds')
        raise ValueError(f'At least {n_splits + 1} distinct development dates are required for {n_splits} folds')
    boundaries = [len(days) * i // (n_splits + 1) for i in range(n_splits + 2)]
    folds = []
    for fold in range(n_splits):
        start, end = boundaries[fold + 1], boundaries[fold + 2]
        train = [i for i, row in enumerate(rows) if row['FL_DATE'] < days[start]]
        validation = [i for i, row in enumerate(rows) if days[start] <= row['FL_DATE'] <= days[end - 1]]
        if any({labels[i] for i in indices} != set(classes) for indices in (train, validation)):
            raise ValueError('Each chronological fold must contain all classes on both sides')
        folds.append((train, validation))
    return folds


def metric_scores(metrics):
    """Macro-F1 plus collapsed delay warnings and separate severity metrics."""
    report, matrix, order = (metrics[key] for key in ('classification_report', 'confusion_matrix', 'class_order'))
    delayed = [i for i, label in enumerate(order) if label != 'on_time']
    true_positive = sum(matrix[i][j] for i in delayed for j in delayed)
    predicted = sum(matrix[i][j] for i in range(len(order)) for j in delayed)
    actual = sum(matrix[i][j] for i in delayed for j in range(len(order)))
    precision = true_positive / predicted if predicted else 0.0
    recall = true_positive / actual if actual else 0.0
    f_half = 1.25 * precision * recall / (.25 * precision + recall) if precision + recall else 0.0
    return {'macro_f1': report['macro avg']['f1-score'],
            'delay_precision': precision, 'delay_recall': recall, 'delay_f0_5': f_half,
            'severe_precision': report['severe_delay']['precision'],
            'severe_recall': report['severe_delay']['recall'], 'accuracy': report['accuracy']}


def evaluate(predictor, records, labels):
    """Measure a fixed predictor without fitting or changing its decision policy."""
    from sklearn.metrics import (average_precision_score, classification_report,
                                 confusion_matrix, log_loss, roc_auc_score)
    classes = predictor.config['classes']
    predicted, probabilities = [], []
    size = predictor.config['max_batch_size']
    if not records or len(records) != len(labels):
        raise ValueError('Aligned nonempty records and labels are required')
    for start in range(0, len(records), size):
        batch = records[start:start + size]
        predicted.extend(predictor.predict(batch))
        if predictor.supports_probabilities:
            probabilities.extend(predictor.predict_proba(batch))
    ordered = [[row[classes.index(c)] for c in sorted(classes)] for row in probabilities]
    # sklearn's multiclass metrics expect sorted class columns. Reorder only
    # for those metrics; the predictor's public probability order stays fixed.
    severe = [y == 'severe_delay' for y in labels]
    # AUC/AP require suitable positive/negative support. None means undefined;
    # zero would misleadingly claim that discrimination had been measured.
    return dict(class_order=classes, support=dict(Counter(labels)),
                classification_report=classification_report(labels, predicted, labels=classes,
                                                            zero_division=0, output_dict=True),
                confusion_matrix=confusion_matrix(labels, predicted, labels=classes).tolist(),
                probability_metrics_status='evaluated' if probabilities else 'unavailable_no_predict_proba',
                log_loss=log_loss(labels, ordered, labels=sorted(classes)) if probabilities else None,
                macro_ovr_auc=roc_auc_score(labels, ordered, labels=sorted(classes),
                    multi_class='ovr', average='macro') if probabilities and set(labels)==set(classes) else None,
                severe_ap=average_precision_score(severe,
                    [row[classes.index('severe_delay')] for row in probabilities])
                    if probabilities and any(severe) and not all(severe) else None)


def subgroup_reports(predictor, records, labels, field, minimum_support=30):
    """Report group support and metrics, explicitly flagging sparse groups.

    Callers supply aligned records/labels and a normalized grouping field such
    as operating carrier or origin. These are diagnostics, not target encodings.
    """
    groups = {}
    for row, label in zip(records, labels):
        groups.setdefault(row[field], []).append((row, label))
    return {group: (dict(n=len(values), status='insufficient_support')
                    if len(values) < minimum_support else
                    dict(n=len(values), status='evaluated', metrics=evaluate(predictor,
                        [v[0] for v in values], [v[1] for v in values])))
            for group, values in groups.items()}
