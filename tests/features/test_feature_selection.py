import json
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from laia_flights.features import load_config
from laia_flights.features.selection import (
    SourceScoringError,
    _categorical_effect,
    _midrank_points,
    _numeric_effect,
    build_policy_artifact,
    load_policy_artifact,
    load_policy_configuration,
    policy_definition,
    score_sources,
)
from laia_flights.features.study import study_config

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def selection_rows():
    config = load_config()
    rows, labels = [], []
    for day in range(1, 17):
        for repeat in range(4):
            for class_index, label in enumerate(config['classes']):
                rows.append(dict(
                    FL_DATE=f'2022-01-{day:02d}',
                    OP_UNIQUE_CARRIER=['AA', 'BB', 'CC'][class_index],
                    ORIGIN='JFK',
                    DEST=('RAR' if repeat == 0 and class_index == 0 else
                          ['LAX', 'SFO', 'SEA'][class_index]),
                    CRS_DEP_TIME=800 + class_index * 400 + repeat,
                    CRS_ARR_TIME=900 + class_index * 400 + repeat,
                    CRS_ELAPSED_TIME=100 + class_index * 70,
                    DISTANCE=500 + class_index * 700 + repeat,
                ))
                labels.append(label)
    return config, rows, labels


def _policy():
    settings = load_policy_configuration(ROOT / 'configs/feature_selection_policy.json')
    return policy_definition(settings)


def test_midrank_points_include_self_in_ties_and_force_valid_zero_to_zero():
    assert _midrank_points({'zero': 0.0, 'low': 0.1, 'high': 0.2}) == {
        'zero': 0.0, 'low': pytest.approx(50), 'high': pytest.approx(250 / 3)}
    assert _midrank_points({'tie-a': 0.5, 'tie-b': 0.5, 'zero': 0.0}) == {
        'tie-a': pytest.approx(200 / 3), 'tie-b': pytest.approx(200 / 3), 'zero': 0.0}


def test_hand_calculated_eta_squared_h_and_bias_corrected_cramers_v():
    classes = ['on_time', 'moderate_delay', 'severe_delay']
    numeric = _numeric_effect(
        [1, 2, 3, 4, 5, 6],
        ['on_time', 'on_time', 'moderate_delay', 'moderate_delay',
         'severe_delay', 'severe_delay'],
        classes, 'DISTANCE', 'distance')
    assert numeric['statistic'] == pytest.approx(32 / 7)
    assert numeric['effect_size'] == pytest.approx(6 / 7)

    categorical = _categorical_effect(
        ['a', 'a', 'b', 'a', 'b', 'c', 'b', 'c', 'c'],
        ['on_time'] * 3 + ['moderate_delay'] * 3 + ['severe_delay'] * 3,
        classes, 'DEST', 'destination')
    assert categorical['statistic'] == pytest.approx(4)
    assert categorical['cramers_v'] == pytest.approx(np.sqrt(2 / 9))
    assert categorical['corrected_cramers_v'] == 0
    assert categorical['effect_size'] == 0
    assert categorical['sparse_warning']


def test_whole_date_blocks_balanced_shared_sampling_and_cyclic_aggregation(selection_rows):
    config, rows, labels = selection_rows
    numeric = study_config(config, 'numeric', 'numeric')
    cyclic = study_config(config, 'cyclic', 'cyclic')
    numeric_result = score_sources(rows, labels, numeric, _policy())
    cyclic_result = score_sources(rows, labels, cyclic, _policy())

    assert len(cyclic_result['blocks']) == 4
    assert all(block['rows'] == 48 for block in cyclic_result['blocks'])
    assert all(block['date_count'] == 4 for block in cyclic_result['blocks'])
    for block in cyclic_result['blocks']:
        assert block['sampled_rows'] == 3 * block['balanced_per_class']
        assert set(block['class_counts']) == set(config['classes'])
        assert block['sampled_row_sha256'] == next(
            other['sampled_row_sha256'] for other in numeric_result['blocks']
            if other['block'] == block['block'])
        assert block['dates'] == sorted(block['dates'])
    unbalanced = []
    for row, label in zip(rows, labels):
        if row['FL_DATE'] == '2022-01-01':
            unbalanced.extend([(row, label)] * 5)
        elif row['CRS_DEP_TIME'] % 400 < 2:
            unbalanced.append((row, label))
    unbalanced_result = score_sources(
        [row for row, _ in unbalanced], [label for _, label in unbalanced],
        numeric, _policy())
    block_minima = [
        min(block['class_counts'].values()) for block in unbalanced_result['blocks']]
    shared_minimum = min(block_minima)
    assert any(value > shared_minimum for value in block_minima)
    assert all(block['balanced_per_class'] == shared_minimum
               for block in unbalanced_result['blocks'])
    for source in ('FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME'):
        for block in cyclic_result['blocks']:
            source_result = block['sources'][source]
            component = source_result['logical_components'][0]
            assert len(component['coordinates']) == 2
            assert component['effect_size'] == pytest.approx(np.mean([
                coordinate['effect_size'] for coordinate in component['coordinates']]))
    destination = cyclic_result['blocks'][0]['sources']['DEST']
    assert destination['sparse_warning']
    assert any(item['expected_cells_below_5_fraction'] > 0
               for component in destination['logical_components']
               for item in component['coordinates'])

    for source in cyclic_result['ranked_sources']:
        item = next(result for result in cyclic_result['sources']
                    if result['source'] == source)
        assert item['sample_sd_points'] == pytest.approx(np.std(item['block_points'], ddof=1))
        assert item['stability_points'] == pytest.approx(
            max(0, item['mean_points'] - item['sample_sd_points']))
        assert item['total_score'] == pytest.approx(
            0.5 * (item['mean_points'] + item['stability_points']))


def test_smallest_mathematically_defined_sample_is_not_gated_by_support_threshold(
        selection_rows):
    config, _, _ = selection_rows
    small_rows, small_labels = [], []
    for day in range(1, 17):
        for class_index, label in enumerate(config['classes']):
            small_rows.append(dict(
                FL_DATE=f'2022-02-{day:02d}',
                OP_UNIQUE_CARRIER=['AA', 'BB'][class_index % 2],
                ORIGIN='JFK', DEST=['LAX', 'SFO'][class_index % 2], CRS_DEP_TIME=600,
                CRS_ARR_TIME=700, CRS_ELAPSED_TIME=100, DISTANCE=100,
            ))
            small_labels.append(label)
    result = score_sources(small_rows, small_labels, study_config(config), _policy())
    assert all(block['balanced_per_class'] == 4 for block in result['blocks'])
    assert all(block['sampled_rows'] == 4 * len(config['classes'])
               for block in result['blocks'])
    assert all(block['sources']['DEST']['sparse_warning'] for block in result['blocks'])


def test_mathematically_undefined_or_missing_class_effects_fail_explicitly(selection_rows):
    config, rows, labels = selection_rows
    invalid_rows = [dict(
        row, ORIGIN=''.join(chr(65 + digit) for digit in
                            ((index // 676) % 26, (index // 26) % 26, index % 26)))
                    for index, row in enumerate(rows)]
    with pytest.raises(SourceScoringError, match='bias-corrected Cramér’s V is mathematically undefined'):
        score_sources(invalid_rows, labels, study_config(config), _policy())

    missing_rows = [row for row in rows if row['FL_DATE'] not in {
        '2022-01-01', '2022-01-02', '2022-01-03', '2022-01-04'}]
    missing_labels = [label for row, label in zip(rows, labels)
                      if row['FL_DATE'] not in {
                          '2022-01-01', '2022-01-02', '2022-01-03', '2022-01-04'}]
    missing_labels = [
        ('on_time' if row['FL_DATE'] in {'2022-01-05', '2022-01-06',
                                        '2022-01-07', '2022-01-08'} else label)
        for row, label in zip(missing_rows, missing_labels)
    ]
    with pytest.raises(SourceScoringError, match='lacks a configured class'):
        score_sources(missing_rows, missing_labels, study_config(config), _policy())


def test_notebook_artifact_is_versioned_and_admission_is_strict(tmp_path, selection_rows):
    config, rows, labels = selection_rows
    policy_path = ROOT / 'configs/feature_selection_policy.json'
    settings = load_policy_configuration(policy_path)
    provenance = dict(
        generated_at='2026-11-08T00:00:00Z', input_scope='test',
        sample_limit=len(rows), sampling_seed=42, training_rows=len(rows),
        date_start='2022-01-01', date_end='2022-01-16',
        feature_contract_sha256='a' * 64, feature_evidence_sha256='b' * 64,
        policy_configuration_sha256='c' * 64,
        input_sha256={'flight-data.csv': 'd' * 64},
        source_sha256={'notebook': 'e' * 64},
    )
    artifact = build_policy_artifact(rows, labels, config, settings, provenance)
    path = tmp_path / 'feature-selection-policy.json'
    path.write_text(json.dumps(artifact))
    admitted, digest = load_policy_artifact(
        path, expected_sources=artifact['compatibility']['sources'],
        expected_classes=config['classes'])
    assert len(digest) == 64
    assert admitted['exploratory_results']['training_only']
    assert len(admitted['exploratory_results']['encoding_scores']) == 12

    with pytest.raises(ValueError, match='missing or not a regular file'):
        load_policy_artifact(tmp_path / 'missing.json')
    incompatible = deepcopy(artifact)
    incompatible['compatibility']['sources'].reverse()
    path.write_text(json.dumps(incompatible))
    with pytest.raises(ValueError, match='source set is incompatible'):
        load_policy_artifact(path)
    incompatible['compatibility']['sources'] = artifact['compatibility']['sources']
    path.write_text(json.dumps(incompatible))
    with pytest.raises(ValueError, match='classes are incompatible'):
        load_policy_artifact(path, expected_classes=['on_time', 'moderate_delay'])
    path.write_text('{}')
    from jsonschema import ValidationError
    with pytest.raises(ValidationError):
        load_policy_artifact(path)
