"""Leakage-safe, raw-source association scores for descriptive and fold-local use."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import chi2_contingency, kruskal

from laia_flights.features import extract_rows, input_fields
from laia_flights.features.study import study_config

ROOT = Path(__file__).resolve().parents[2]
POLICY_CONFIG_SCHEMA = ROOT / 'configs/feature_selection_policy.schema.json'
POLICY_ARTIFACT_SCHEMA = ROOT / 'configs/feature_selection_artifact.schema.json'
SOURCE_ORDER = (
    'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'CRS_ELAPSED_TIME', 'DISTANCE',
    'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME',
)


class SourceScoringError(ValueError):
    """A mathematically undefined source effect invalidates the score pass."""


def _validate_json(path, schema_path):
    from jsonschema import Draft202012Validator, FormatChecker

    raw = Path(path).read_bytes()
    value = json.loads(raw)
    schema = json.loads(Path(schema_path).read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)
    return value, hashlib.sha256(raw).hexdigest()


def load_policy_configuration(path):
    """Load the small, versioned notebook policy configuration."""
    value, _ = _validate_json(path, POLICY_CONFIG_SCHEMA)
    return value


def policy_definition(settings):
    return dict(
        version=1,
        n_blocks=settings['n_blocks'],
        subsample_seed=settings['subsample_seed'],
        stability_lambda=settings['stability_lambda'],
        numeric_effect='eta_squared_h',
        categorical_effect='bias_corrected_cramers_v',
        component_aggregation='cyclic_pair_then_equal_logical_component_mean',
        family_points='within_family_midrank_percentile',
        valid_zero_points=0,
        block_method='contiguous_count_balanced_whole_dates',
        sample_method='equal_class_without_replacement_per_block',
        sample_sd_ddof=1,
        association_weight=0.5,
        stability_weight=0.5,
        stability_floor=0.0,
        sparse_cell_policy='warning_only',
        category_pooling=False,
        bh_p_value_votes=False,
        minimum_support=None,
    )


def _date_blocks(records, n_blocks):
    if type(n_blocks) is not int or n_blocks < 2:
        raise SourceScoringError('Scoring requires at least two chronological blocks')
    date_counts = Counter(row['FL_DATE'] for row in records)
    dates = sorted(date_counts)
    if len(dates) < n_blocks:
        raise SourceScoringError(
            f'Cannot form {n_blocks} nonempty whole-date blocks from {len(dates)} dates')
    blocks, start = [], 0
    remaining_rows = len(records)
    for block_index in range(n_blocks - 1):
        remaining_blocks = n_blocks - block_index
        last_end = len(dates) - (remaining_blocks - 1)
        target = remaining_rows / remaining_blocks
        cumulative = 0
        choices = []
        for end in range(start + 1, last_end + 1):
            cumulative += date_counts[dates[end - 1]]
            choices.append((abs(cumulative - target), end, cumulative))
        _, end, block_size = min(choices, key=lambda choice: (choice[0], choice[1]))
        blocks.append(dates[start:end])
        start = end
        remaining_rows -= block_size
    blocks.append(dates[start:])
    return blocks


def _balanced_indices(records, labels, dates, classes, seed, block_index, per_class=None):
    date_set = set(dates)
    members = [index for index, row in enumerate(records) if row['FL_DATE'] in date_set]
    class_indices = {
        label: np.asarray([index for index in members if labels[index] == label], dtype=int)
        for label in classes
    }
    if any(not len(indices) for indices in class_indices.values()):
        raise SourceScoringError(
            f'Block {block_index + 1} lacks a configured class; balanced scoring is undefined')
    available_per_class = min(len(indices) for indices in class_indices.values())
    per_class = available_per_class if per_class is None else per_class
    if per_class > available_per_class:
        raise SourceScoringError(
            f'Block {block_index + 1} cannot supply the shared balanced sample size')
    random = np.random.default_rng(np.random.SeedSequence([seed, block_index]))
    selected = np.concatenate([
        random.choice(indices, size=per_class, replace=False)
        for indices in class_indices.values()
    ])
    return np.sort(selected), {label: len(indices) for label, indices in class_indices.items()}


def _numeric_effect(values, labels, classes, source, component):
    try:
        values = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as error:
        raise SourceScoringError(
            f'{source}/{component}: numeric effect has invalid values') from error
    if not np.all(np.isfinite(values)):
        raise SourceScoringError(f'{source}/{component}: numeric effect is non-finite')
    if len(np.unique(values)) == 1:
        return dict(effect_measure='eta_squared_h', statistic=None, effect_size=0.0,
                    status='constant', components=[component])
    groups = [values[np.asarray(labels) == label] for label in classes]
    if any(not len(group) for group in groups) or len(values) <= len(classes):
        raise SourceScoringError(
            f'{source}/{component}: eta_squared_h is undefined for this balanced sample')
    try:
        statistic = float(kruskal(*groups).statistic)
    except (ValueError, FloatingPointError) as error:
        raise SourceScoringError(
            f'{source}/{component}: Kruskal-Wallis statistic is undefined') from error
    if not math.isfinite(statistic):
        raise SourceScoringError(f'{source}/{component}: Kruskal-Wallis statistic is non-finite')
    effect = max(0.0, (statistic - len(classes) + 1) / (len(values) - len(classes)))
    return dict(effect_measure='eta_squared_h', statistic=statistic,
                effect_size=float(effect), status='tested', components=[component])


def _categorical_effect(values, labels, classes, source, component):
    categories, category_index = np.unique(np.asarray(values, dtype=str), return_inverse=True)
    if len(categories) == 1:
        return dict(effect_measure='bias_corrected_cramers_v', statistic=None,
                    cramers_v=0.0, corrected_cramers_v=0.0,
                    effect_size=0.0,
                    expected_cells_below_5_fraction=0.0, sparse_warning=False,
                    status='constant', components=[component])
    n = len(labels)
    if n <= 1 or len(categories) < 2 or len(classes) < 2:
        raise SourceScoringError(f'{source}/{component}: Cramér’s V is undefined')
    table = np.zeros((len(categories), len(classes)), dtype=int)
    label_array = np.asarray(labels)
    for column, label in enumerate(classes):
        table[:, column] = np.bincount(
            category_index[label_array == label], minlength=len(categories))
    try:
        statistic, _, _, expected = chi2_contingency(table, correction=False)
    except (ValueError, ZeroDivisionError) as error:
        raise SourceScoringError(
            f'{source}/{component}: categorical association is undefined') from error
    rows, columns = table.shape
    minimum_dimension = min(rows - 1, columns - 1)
    if minimum_dimension <= 0:
        raise SourceScoringError(f'{source}/{component}: Cramér’s V has no valid dimension')
    phi_squared = float(statistic) / n
    cramers_v = math.sqrt(max(0.0, phi_squared / minimum_dimension))
    if n <= 1:
        raise SourceScoringError(f'{source}/{component}: bias correction is undefined')
    corrected_phi_squared = max(
        0.0, phi_squared - ((rows - 1) * (columns - 1)) / (n - 1))
    corrected_rows = rows - ((rows - 1) ** 2) / (n - 1)
    corrected_columns = columns - ((columns - 1) ** 2) / (n - 1)
    corrected_dimension = min(corrected_rows - 1, corrected_columns - 1)
    if corrected_dimension <= 0:
        raise SourceScoringError(
            f'{source}/{component}: bias-corrected Cramér’s V is mathematically undefined')
    corrected_v = math.sqrt(max(0.0, corrected_phi_squared / corrected_dimension))
    sparse_fraction = float(np.mean(expected < 5))
    return dict(effect_measure='bias_corrected_cramers_v', statistic=float(statistic),
                cramers_v=float(cramers_v), corrected_cramers_v=float(corrected_v),
                effect_size=float(corrected_v),
                expected_cells_below_5_fraction=sparse_fraction,
                sparse_warning=sparse_fraction > 0, status='tested', components=[component])


def _midrank_points(effects):
    if not effects or any(not math.isfinite(value) or value < 0 for value in effects.values()):
        raise SourceScoringError('Every source effect must be finite and nonnegative')
    size = len(effects)
    return {
        name: (0.0 if value == 0 else
               100.0 * (sum(other < value for other in effects.values())
                        + 0.5 * sum(other == value for other in effects.values())) / size)
        for name, value in effects.items()
    }


def _source_components(features, labels, config, classes):
    profile = config['profiles'][config['active_profile']]
    extracted_names = set(features[0])
    grouped = defaultdict(list)
    for spec in profile:
        if spec['encoding'] == 'cyclic':
            names = [spec['name'] + '_sin', spec['name'] + '_cos']
            family = 'numeric'
        else:
            names = [spec['name']]
            family = 'categorical' if spec['encoding'] == 'categorical' else 'numeric'
        if not set(names) <= extracted_names:
            raise SourceScoringError(f"Missing extracted component for source {spec['source']}")
        grouped[spec['source']].append((spec['name'], names, family))
    source_results = {}
    for source, components in grouped.items():
        families = {family for _, _, family in components}
        if len(families) != 1:
            raise SourceScoringError(f'{source} mixes incompatible association families')
        logical_results = []
        for component, names, family in components:
            coordinate_results = [
                (_categorical_effect if family == 'categorical' else _numeric_effect)(
                    [row[name] for row in features], labels, classes, source, name)
                for name in names
            ]
            effect = float(np.mean([item['effect_size'] for item in coordinate_results]))
            logical_results.append(dict(component=component, coordinates=coordinate_results,
                                        effect_size=effect))
        source_results[source] = dict(
            source=source, statistic_family=next(iter(families)),
            effect_size=float(np.mean([item['effect_size'] for item in logical_results])),
            logical_components=logical_results,
            sparse_warning=any(
                coordinate.get('sparse_warning', False)
                for logical in logical_results for coordinate in logical['coordinates']),
        )
    return source_results


def score_sources(records, labels, config, policy):
    """Score all unexcluded raw sources using only this supplied training split."""
    if not records or len(records) != len(labels):
        raise SourceScoringError('Aligned nonempty training records and labels are required')
    classes = list(config['classes'])
    if set(labels) != set(classes):
        raise SourceScoringError('Source scoring requires every configured severity class')
    n_blocks = policy['n_blocks']
    dates_by_block = _date_blocks(records, n_blocks)
    date_count = Counter(row['FL_DATE'] for row in records)
    class_counts_by_block = []
    for block_index, dates in enumerate(dates_by_block):
        date_set = set(dates)
        counts = {
            label: sum(row['FL_DATE'] in date_set and target == label
                       for row, target in zip(records, labels))
            for label in classes
        }
        if any(count == 0 for count in counts.values()):
            raise SourceScoringError(
                f'Block {block_index + 1} lacks a configured class; balanced scoring is undefined')
        class_counts_by_block.append(counts)
    shared_per_class = min(
        count for counts in class_counts_by_block for count in counts.values())
    block_results = []
    for block_index, dates in enumerate(dates_by_block):
        selected, class_counts = _balanced_indices(
            records, labels, dates, classes, policy['subsample_seed'], block_index,
            per_class=shared_per_class)
        sample_records = [records[index] for index in selected]
        sample_labels = [labels[index] for index in selected]
        try:
            extracted = extract_rows(sample_records, config)
            source_results = _source_components(extracted, sample_labels, config, classes)
        except SourceScoringError as error:
            raise SourceScoringError(f'Block {block_index + 1}: {error}') from error
        by_family = defaultdict(dict)
        for source, result in source_results.items():
            by_family[result['statistic_family']][source] = result['effect_size']
        points = {}
        for effects in by_family.values():
            points.update(_midrank_points(effects))
        for source, result in source_results.items():
            result['points'] = points[source]
        block_results.append(dict(
            block=block_index + 1, date_start=dates[0], date_end=dates[-1],
            dates=dates, date_count=len(dates),
            rows=sum(date_count[day] for day in dates),
            class_counts=class_counts,
            balanced_per_class=shared_per_class,
            sampled_rows=len(selected),
            sampled_row_sha256=hashlib.sha256(
                np.asarray(selected, dtype='<i8').tobytes()).hexdigest(),
            sampled_date_start=min(row['FL_DATE'] for row in sample_records),
            sampled_date_end=max(row['FL_DATE'] for row in sample_records),
            sources=source_results,
        ))

    source_names = sorted(block_results[0]['sources'])
    if any(sorted(block['sources']) != source_names for block in block_results):
        raise SourceScoringError('Source availability changed between time blocks')
    aggregate = []
    for source in source_names:
        block_sources = [block['sources'][source] for block in block_results]
        effects = [item['effect_size'] for item in block_sources]
        points = [item['points'] for item in block_sources]
        mean_points = float(np.mean(points))
        sample_sd = float(np.std(points, ddof=1))
        stability = max(0.0, mean_points - policy['stability_lambda'] * sample_sd)
        aggregate.append(dict(
            source=source, statistic_family=block_sources[0]['statistic_family'],
            block_effects=effects, block_points=points, mean_points=mean_points,
            sample_sd_points=sample_sd, stability_points=stability,
            total_score=0.5 * mean_points + 0.5 * stability,
            sparse_warning=any(item['sparse_warning'] for item in block_sources),
        ))
    aggregate.sort(key=lambda result: (-result['total_score'], result['source']))
    for rank, result in enumerate(aggregate, 1):
        result['rank'] = rank
    return dict(
        policy_version=policy['version'], policy=dict(policy),
        blocks=block_results, sources=aggregate,
        ranked_sources=[item['source'] for item in aggregate],
        all_effects_zero=all(item['effect_size'] == 0
                             for block in block_results
                             for item in block['sources'].values()),
    )


def component_test_count(config):
    """Count univariate tests actually required by this encoded source recipe."""
    return sum(2 if feature['encoding'] == 'cyclic' else 1
               for feature in config['profiles'][config['active_profile']])


def load_policy_artifact(path, expected_sources=SOURCE_ORDER, expected_classes=None,
                         expected_contract_sha256=None):
    """Validate a pinned notebook artifact and bind it to this source contract."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Feature-selection policy artifact is missing or not a regular file: {path}')
    artifact, digest = _validate_json(path, POLICY_ARTIFACT_SCHEMA)
    if tuple(artifact['compatibility']['sources']) != tuple(sorted(expected_sources)):
        raise ValueError('Feature-selection policy source set is incompatible with configured predictors')
    if expected_classes is not None and artifact['compatibility']['classes'] != list(expected_classes):
        raise ValueError('Feature-selection policy classes are incompatible with flight labels')
    if (expected_contract_sha256 is not None
            and artifact['compatibility']['feature_contract_sha256'] != expected_contract_sha256):
        raise ValueError(
            'Feature-selection policy was exported for a different feature contract; '
            'rerun the notebook and pin the new artifact')
    if artifact['policy']['version'] != 1:
        raise ValueError('Unsupported feature-selection policy version')
    return artifact, digest


def build_policy_artifact(records, labels, config, policy_settings, provenance):
    """Export the versioned policy, provenance and descriptive encoding scores."""
    sources = input_fields(config)
    if sources != sorted(SOURCE_ORDER):
        raise ValueError('Notebook policy export requires all eight legal raw sources')
    policy = policy_definition(policy_settings)
    scores, subsets = {}, {}
    for date_encoding in ('numeric', 'categorical', 'cyclic', 'cyclic_trend'):
        for clock_encoding in ('numeric', 'categorical', 'cyclic'):
            key = f'{date_encoding}/{clock_encoding}'
            recipe = study_config(config, date_encoding, clock_encoding)
            result = score_sources(records, labels, recipe, policy)
            scores[key] = result
            subsets[key] = {
                str(k): result['ranked_sources'][:k]
                for k in range(1, len(result['ranked_sources']) + 1)
            }
    artifact = dict(
        artifact_version=1,
        policy=policy,
        compatibility=dict(sources=sources, classes=list(config['classes']),
                           feature_contract_sha256=provenance['feature_contract_sha256']),
        provenance=dict(provenance),
        exploratory_results=dict(
            analysis='training_only_descriptive_source_ranking',
            training_only=True, encoding_scores=scores, suggested_subsets=subsets,
        ),
    )
    from jsonschema import Draft202012Validator, FormatChecker
    schema = json.loads(POLICY_ARTIFACT_SCHEMA.read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(artifact)
    return artifact
