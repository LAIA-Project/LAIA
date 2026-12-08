"""Versioned baselines and finite, conditional search spaces for all families."""
from copy import deepcopy
import json
from pathlib import Path

from sklearn.model_selection import ParameterGrid
from laia_flights.models.registry import LEGACY_MODEL_NAMES, MODEL_NAMES, make_classifier

CATALOG = Path(__file__).resolve().parents[2] / 'configs/training/policies/model-baselines.json'


def catalog_path(config=None):
    version = (config or {}).get('baseline_catalog_version', 1)
    if version not in {1, 2}:
        raise ValueError('Unsupported baseline catalog version')
    return CATALOG if version == 1 else CATALOG.with_name(f'model-baselines-v{version}.json')


def load_baselines(config=None):
    version = (config or {}).get('baseline_catalog_version', 1)
    path = catalog_path(config)
    value = json.loads(path.read_text())
    expected = LEGACY_MODEL_NAMES if version == 1 else MODEL_NAMES
    if value.get('version') != version or set(value['models']) != expected:
        raise ValueError('Baseline catalog must cover every selectable model exactly once')
    selected = {model['name'] for model in (config or {}).get('models', [])}
    if not selected <= set(value['models']):
        raise ValueError('Selected models require baseline_catalog_version: 2')
    for name, entry in value['models'].items():
        if not entry.get('sources') or not entry.get('provenance'):
            raise ValueError('Baseline entries require sources and setting provenance')
        controls = entry['parameters']
        if (controls.get('n_jobs', 1) != 1 or controls.get('thread_count', 1) != 1 or controls.get('probability', False) or
                controls.get('device', 'cpu') != 'cpu' or controls.get('device_type', 'cpu') != 'cpu' or
                controls.get('task_type', 'CPU') != 'CPU' or controls.get('allow_writing_files', False)):
            raise ValueError('Baselines require bounded CPU recipes without hidden probability calibration')
        make_classifier(name, controls, classifier_seed=42)
        for branch in entry['search_spaces']:
            for key, values in branch.items():
                if key in {'n_jobs', 'thread_count', 'random_state', 'random_seed', 'device', 'device_type',
                           'task_type', 'allow_writing_files', 'probability', 'cat_features'}:
                    raise ValueError('Operational/seed/calibration controls cannot be searched')
                for item in values:
                    make_classifier(name, dict(entry['parameters'], **{key: item}), classifier_seed=42)
    return value


def parameter_candidates(entry, limit, rng):
    """Sample unique complete parameter dictionaries; never repeat the baseline."""
    if not entry['search_spaces']:
        return []
    grid = ParameterGrid(entry['search_spaces'])
    indices = rng.sample(range(len(grid)), len(grid)) if len(grid) <= limit + 1 else rng.sample(range(len(grid)), min(len(grid), limit * 3 + 1))
    baseline = entry['parameters']
    seen = {json.dumps(baseline, sort_keys=True)}
    result = []
    for index in indices:
        parameters = dict(deepcopy(baseline), **grid[index])
        key = json.dumps(parameters, sort_keys=True)
        if key not in seen:
            seen.add(key)
            result.append(parameters)
        if len(result) == limit:
            break
    return result


def allowed_parameters(entry, parameters):
    if parameters == entry['parameters']:
        return True
    for branch in entry['search_spaces']:
        if set(parameters) != set(entry['parameters']) | set(branch):
            continue
        if all(parameters[key] in values for key, values in branch.items()) and all(
                parameters[key] == value for key, value in entry['parameters'].items() if key not in branch):
            return True
    return False
