import json
import hashlib
from pathlib import Path

import pytest

from laia_flights.features import fingerprint, input_fields, load_config
from laia_flights.features.selection import load_policy_configuration, policy_definition
from tests.fixed_config import bounded_config_dict
from laia_flights.training.q4 import ROLE as Q4_ROLE
from scripts.training.delivery import delivery_config, export_winner

ROOT = Path(__file__).resolve().parents[2]


def _artifact(features):
    settings = load_policy_configuration(ROOT / 'configs/feature_selection_policy.json')
    return {
        'artifact_version': 1,
        'policy': policy_definition(settings),
        'compatibility': {
            'sources': sorted(name for name in (
                'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'CRS_ELAPSED_TIME', 'DISTANCE',
                'FL_DATE', 'CRS_DEP_TIME', 'CRS_ARR_TIME')),
            'classes': features['classes'],
            'feature_contract_sha256': fingerprint(features),
        },
        'provenance': {
            'generated_at': '2026-11-08T00:00:00Z',
            'input_scope': 'delivery admission test',
            'sample_limit': 100, 'sampling_seed': 42, 'training_rows': 100,
            'date_start': '2022-01-01', 'date_end': '2022-12-31',
            'feature_contract_sha256': fingerprint(features), 'feature_evidence_sha256': 'b' * 64,
            'policy_configuration_sha256': 'c' * 64,
            'input_sha256': {'input': 'd' * 64}, 'source_sha256': {'source': 'e' * 64},
        },
        'exploratory_results': {
            'analysis': 'training_only_descriptive_source_ranking',
            'training_only': True,
            'encoding_scores': {'numeric/numeric': {}},
            'suggested_subsets': {'numeric/numeric': {'1': ['DISTANCE']}},
        },
    }


def _training_config(tmp_path, policy_path):
    config = bounded_config_dict()
    config['features'].update(
        date_encodings=['numeric'], clock_encodings=['numeric'],
        numeric_scalers=['standard'])
    config['validation'].update(
        period='pooled_development', seeds=[42], inner_folds=2)
    config['validation'].pop('seed_count', None)
    config['validation'].pop('base_seed', None)
    config['resources'].update(max_fits=1000, max_feature_selection_tests=100000)
    config['feature_selection'] = {'enabled': True, 'policy_path': policy_path}
    path = tmp_path / 'configs' / 'training' / 'delivery-selection.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config))
    return path


def test_delivery_requires_and_pins_exact_tracked_policy_path(tmp_path, monkeypatch):
    features = load_config()
    policy_path = 'configs/training/feature-selection-policy.json'
    artifact_path = tmp_path / policy_path
    artifact_path.parent.mkdir(parents=True)
    artifact_path.write_text(json.dumps(_artifact(features)))
    config_path = _training_config(tmp_path, policy_path)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match='explicit --feature-selection-policy'):
        delivery_config(config_path, features)
    with pytest.raises(ValueError, match='match feature_selection.policy_path exactly'):
        delivery_config(
            config_path, features,
            feature_selection_policy='configs/training/another-policy.json')
    admitted = delivery_config(
        config_path, features, feature_selection_policy=policy_path)
    assert admitted['feature_selection']['policy_path'] == policy_path


def test_baseline_training_consumes_the_pinned_notebook_export():
    from laia_flights.training.configuration import configurations, load_experiment_config

    features = load_config()
    path = 'configs/training/policies/feature-selection-policy.json'
    config = load_experiment_config('configs/training/delivery.json')
    assert config['feature_selection']['policy_path'] == path
    artifact = json.loads((ROOT / path).read_text())
    assert artifact['compatibility']['feature_contract_sha256'] == fingerprint(features)
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    selectors = [spec for spec in configurations(config, features) if 'feature_selection' in spec]
    assert len(selectors) == 240
    for spec in selectors:
        assert spec['feature_selection']['policy'] == artifact['policy']
        assert spec['feature_selection']['policy_sha256'] == digest
        assert spec['feature_selection']['provenance'] == artifact['provenance']


def test_training_rejects_policy_exported_for_a_different_feature_contract(tmp_path):
    from copy import deepcopy
    from laia_flights.training.configuration import configurations, load_experiment_config

    features = load_config()
    config = load_experiment_config('configs/training/delivery.json')
    stale = _artifact(features)
    stale['compatibility']['feature_contract_sha256'] = 'f' * 64
    path = tmp_path / 'stale-policy.json'
    path.write_text(json.dumps(stale))
    config = deepcopy(config)
    config['feature_selection']['policy_path'] = str(path)
    with pytest.raises(ValueError, match='different feature contract'):
        next(configurations(config, features))


def test_delivery_rejects_policy_path_when_selection_is_disabled(tmp_path):
    config_path = tmp_path / 'fixed.json'
    config_path.write_text(json.dumps(bounded_config_dict()))
    with pytest.raises(ValueError, match='training config disables feature selection'):
        delivery_config(
            config_path, load_config(),
            feature_selection_policy='configs/training/feature-selection-policy.json')


def test_export_use_must_be_declared_explicitly_in_every_configuration():
    from jsonschema import ValidationError
    from laia_flights.training.configuration import validate_experiment_config

    raw = json.loads((ROOT / 'configs/training/delivery.json').read_text())
    for name in ('delivery', 'unified_training', 'all_models', 'logistic_feature_grid'):
        shipped = json.loads((ROOT / f'configs/training/{name}.json').read_text())
        assert shipped['feature_selection']['enabled'] is True
        assert shipped['feature_selection']['policy_path'] == (
            'configs/training/policies/feature-selection-policy.json')
    # The projection/encoding lane deliberately defers the export to a later phase.
    lane = json.loads((ROOT / 'configs/training/baseline_delivery.json').read_text())
    assert lane['feature_selection'] == {'enabled': False}
    missing = {key: value for key, value in raw.items() if key != 'feature_selection'}
    with pytest.raises(ValidationError, match='feature_selection'):
        validate_experiment_config(missing)
    with pytest.raises(ValidationError):
        validate_experiment_config({**raw, 'feature_selection': {'enabled': True}})
    with pytest.raises(ValidationError):
        validate_experiment_config({**raw, 'feature_selection': {
            'enabled': False, 'policy_path': raw['feature_selection']['policy_path']}})
    disabled = validate_experiment_config({**raw, 'feature_selection': {'enabled': False}})
    assert disabled['feature_selection'] == {'enabled': False}


def test_export_winner_verifies_selected_feature_contract_and_policy_checksum(tmp_path):
    features = load_config()
    features['experiment'] = {'name': 'selector'}
    selected = tmp_path / 'selected'
    selected.mkdir()
    (selected / 'predictor.joblib').write_bytes(b'test model bytes')
    (selected / 'feature_config.json').write_text(json.dumps(features))
    digest = hashlib.sha256((selected / 'predictor.joblib').read_bytes()).hexdigest()
    scores = {'macro_f1': 0.5}
    policy_sha256 = 'a' * 64
    feature_selection = {
        'policy_sha256': policy_sha256,
        'selected_sources': input_fields(features),
        'selected_config_sha256': fingerprint({
            key: value for key, value in features.items() if key != 'experiment'}),
    }
    report = {
        'status': 'refitted', 'name': 'logistic/source-selection',
        'configuration': features, 'config_sha256': fingerprint(features),
        'predictor_sha256': digest, 'test_evaluated': False,
        'q4_selection': {
            'scores': scores, 'eligible': True, 'role': Q4_ROLE,
            'population': {'sha256': 'b' * 64},
        },
        'feature_selection': feature_selection,
        'settings': {
            'model': {'name': 'logistic'},
            'feature_selection': {'policy_sha256': policy_sha256},
        },
    }
    (selected / 'report.json').write_text(json.dumps(report))
    summary = {
        'status': 'completed', 'models_published': True, 'refit': {'predictor_sha256': digest},
        'mlflow': {'run_id': 'c' * 32}, 'selection': {'metric': 'macro_f1'},
        'selected': {
            'name': report['name'], 'scores': scores, 'eligible': True,
            'predictor_sha256': digest, 'config_sha256': fingerprint(features),
        },
        'q4_comparison': {
            'selected': {
                'name': report['name'], 'scores': scores, 'eligible': True,
                'predictor_sha256': digest, 'config_sha256': fingerprint(features),
            },
            'population': {'sha256': 'b' * 64},
        },
        'feature_selection': {'policy': {'policy_sha256': policy_sha256}},
    }

    exported = export_winner(tmp_path, summary)
    assert exported['feature_selection']['selected_config_sha256'] == (
        feature_selection['selected_config_sha256'])
    assert (tmp_path / 'predictor.joblib').read_bytes() == b'test model bytes'
