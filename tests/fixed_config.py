import json
from pathlib import Path

from laia_flights.training.configuration import validate_experiment_config

ROOT = Path(__file__).resolve().parents[1]


def fixed_config_dict(path):
    """Raw shipped config with the notebook export turned off, for fixed-feature behavior tests."""
    config = json.loads((ROOT / path).read_text())
    config['feature_selection'] = {'enabled': False}
    return config


def load_fixed_experiment_config(path):
    return validate_experiment_config(fixed_config_dict(path))


def bounded_config_dict():
    """Small fixed logistic recipe used as a fast template, independent of the shipped sweep."""
    config = fixed_config_dict('configs/training/baseline_delivery.json')
    config['features'].update(date_encodings=['categorical'], clock_encodings=['categorical'],
                              numeric_scalers=['robust'], drop_sources=[])
    config['representations'] = [{'kind': 'none', 'scope': 'numeric'}]
    config['validation'].update(seed_count=5, base_seed=42)
    config['resources'].update(max_runs=100, max_fits=1000)
    return config


def load_bounded_experiment_config():
    return validate_experiment_config(bounded_config_dict())
