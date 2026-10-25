"""Explicit class/probability order and subgroup support for development results."""
from collections import Counter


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
                log_loss=log_loss(labels, ordered, labels=sorted(classes)),
                macro_ovr_auc=roc_auc_score(labels, ordered, labels=sorted(classes),
                    multi_class='ovr', average='macro') if set(labels)==set(classes) else None,
                severe_ap=average_precision_score(severe,
                    [row[classes.index('severe_delay')] for row in probabilities])
                    if any(severe) and not all(severe) else None)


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
