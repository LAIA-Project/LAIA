"""Versioned baselines and finite, conditional search spaces for all families."""
from copy import deepcopy
import json
from pathlib import Path

from sklearn.model_selection import ParameterGrid
from laia_flights.models.registry import MODEL_NAMES, make_classifier

CATALOG = Path(__file__).resolve().parents[2] / 'configs/training/policies/model-baselines.json'


def load_baselines():
    value = json.loads(CATALOG.read_text())
    if value.get('version') != 1 or set(value['models']) != MODEL_NAMES:
        raise ValueError('Baseline catalog must cover every selectable model exactly once')
    for name, entry in value['models'].items():
        if not entry.get('sources') or not entry.get('provenance'):
            raise ValueError('Baseline entries require sources and setting provenance')
        controls = entry['parameters']
        if (controls.get('n_jobs', 1) != 1 or controls.get('probability', False) or
                controls.get('device', 'cpu') != 'cpu' or controls.get('device_type', 'cpu') != 'cpu'):
            raise ValueError('Baselines require bounded CPU recipes without hidden probability calibration')
        make_classifier(name, controls, classifier_seed=42)
        for branch in entry['search_spaces']:
            for key, values in branch.items():
                if key in {'n_jobs', 'random_state', 'device', 'device_type', 'probability'}:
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
