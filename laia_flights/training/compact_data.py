"""Deterministic window reservoirs drawn before encoding, without future labels."""
from collections import Counter
from datetime import date
import random

from laia_flights.data import canonical_row, csv_record, iter_csv, severity
from laia_flights.features import InputError
from laia_flights.checkpoint import digest


class Reservoir:
    def __init__(self, limit, seed):
        self.limit, self.seen, self.items = limit, 0, []
        self.rng = random.Random(seed)

    def add(self, item):
        self.seen += 1
        if len(self.items) < self.limit:
            self.items.append(item)
        else:
            index = self.rng.randrange(self.seen)
            if index < self.limit:
                self.items[index] = item


def training_reservoir(limit, seed, classes):
    # Each class has enough capacity for exact equal counts; no duplication.
    return dict(natural=Reservoir(limit, digest([seed, 'natural'])),
                balanced={c: Reservoir(limit // len(classes), digest([seed, c])) for c in classes})


def add_training(reservoir, item):
    reservoir['natural'].add(item)
    reservoir['balanced'][item['label']].add(item)


def finish_training(reservoir, seed):
    count = min(r.seen for r in reservoir['balanced'].values())
    quota = min(count, next(iter(reservoir['balanced'].values())).limit)
    if quota < 1:
        raise ValueError('Every compact training period requires all classes')
    if {x['label'] for x in reservoir['natural'].items} != set(reservoir['balanced']):
        raise ValueError('Natural compact training sample must contain all classes; increase its limit')
    rng = random.Random(seed)
    # A reservoir's prefix is not a uniform smaller reservoir: initial slot
    # positions retain their own early rows. Subsample slots uniformly instead.
    balanced = [item for r in reservoir['balanced'].values() for item in rng.sample(r.items, quota)]
    rng.shuffle(balanced)
    return dict(natural=reservoir['natural'].items, balanced=balanced,
                class_quota=quota, eligible=reservoir['natural'].seen)


def sample_training(paths, features, policy, *, learning_curve_sizes=None):
    """One archive pass; validation dates counted before outcome inspection."""
    classes = features['classes']
    seed = policy['sampling_seed']
    windows = [dict(training=training_reservoir(policy['window_train_limit'], [seed, i], classes),
                    holdout=Reservoir(policy['window_validation_limit'], digest([seed, i, 'holdout'])))
               for i in range(len(policy['windows']))]
    final = training_reservoir(policy['final_train_limit'], [seed, 'final'], classes)
    counts = Counter()
    for raw in iter_csv(paths):
        counts['raw'] += 1
        row = canonical_row(raw, features)
        try:
            day = row['FL_DATE']
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError('Noncanonical date')
        except (KeyError, TypeError, ValueError):
            counts['invalid_date'] += 1
            continue
        if day >= features['splits']['test']['start']:
            raise ValueError('Compact development inputs must exclude Q4/test dates')
        if features['splits']['validation']['start'] <= day < features['splits']['validation']['end']:
            counts['withheld_validation_rows'] += 1
            continue
        if not features['splits']['train']['start'] <= day < features['splits']['train']['end']:
            counts['out_of_scope'] += 1
            continue
        label, reason = severity(row)
        if reason:
            counts[reason] += 1
            continue
        try:
            record = csv_record(row, features)
        except InputError:
            counts['invalid_predictor'] += 1
            continue
        item = dict(record=record, label=label)
        counts['eligible_training_rows'] += 1
        add_training(final, item)
        for window, limits in zip(windows, policy['windows']):
            if limits['train_start'] <= day < limits['train_end']:
                add_training(window['training'], item)
            if limits['validation_start'] <= day < limits['validation_end']:
                window['holdout'].add(item)
    if not counts['withheld_validation_rows']:
        raise ValueError('Compact export requires validation-period input dates; outcomes remain withheld')
    result = []
    for i, window in enumerate(windows):
        train = finish_training(window['training'], digest([seed, i]))
        valid = window['holdout'].items
        if {x['label'] for x in valid} != set(classes):
            raise ValueError('Every compact chronological holdout requires all classes')
        result.append(dict(**train, holdout=valid))
    populations = dict(windows=result, final=finish_training(final, digest([seed, 'final'])),
                       counts=dict(counts))
    if learning_curve_sizes is not None:
        populations['learning_curve'] = nested_learning_curve(
            populations['final'], learning_curve_sizes, seed, classes)
    return populations


def nested_learning_curve(final, sizes, seed, classes):
    """Make deterministic, nested unique samples from the largest reservoirs."""
    sizes = list(sizes)
    if (not sizes or any(type(size) is not int or size < 3 for size in sizes) or
            sizes != sorted(set(sizes))):
        raise ValueError('Learning-curve sizes must be unique, increasing positive class-capable integers')
    natural = list(final['natural'])
    random.Random(digest([seed, 'learning-curve', 'natural'])).shuffle(natural)
    per_class = {label: [item for item in final['balanced'] if item['label'] == label]
                 for label in classes}
    for label, values in per_class.items():
        random.Random(digest([seed, 'learning-curve', label])).shuffle(values)
        if not values:
            raise ValueError('Learning curve requires every class in the balanced reservoir')
    balanced = []
    for index in range(max(map(len, per_class.values()))):
        balanced.extend(per_class[label][index] for label in classes if index < len(per_class[label]))
    result = {}
    for size in sizes:
        natural_rows = natural[:size]
        quota = min(size // len(classes), *(len(values) for values in per_class.values()))
        balanced_rows = balanced[:quota * len(classes)]
        if {item['label'] for item in natural_rows} != set(classes) or len(balanced_rows) != quota * len(classes):
            raise ValueError('Learning curve sample is too small to represent all classes')
        counts = Counter(item['label'] for item in balanced_rows)
        if len(set(counts.values())) != 1:
            raise ValueError('Balanced learning-curve sample must have equal class quotas')
        result[str(size)] = dict(
            requested_size=size,
            natural=natural_rows,
            balanced=balanced_rows,
            natural_evidence=evidence(natural_rows),
            balanced_evidence=evidence(balanced_rows),
            balanced_class_quota=quota)
    return result


def evidence(items):
    return dict(n=len(items), class_counts=dict(Counter(x['label'] for x in items)),
                start=min(x['record']['FL_DATE'] for x in items),
                end=max(x['record']['FL_DATE'] for x in items), sha256=digest(items))


def window_dataset(populations, policy):
    rows, labels, folds = [], [], []
    for window in populations['windows']:
        train = window['balanced' if policy == 'class_balanced' else 'natural']
        start = len(rows)
        for item in [*train, *window['holdout']]:
            rows.append(item['record'])
            labels.append(item['label'])
        folds.append((list(range(start, start + len(train))), list(range(start + len(train), len(rows)))))
    return rows, labels, folds
