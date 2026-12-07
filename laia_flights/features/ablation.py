"""Exhaustive subsets of derived features, with semantic encoding exclusions.

A feature definition is an atomic unit: cyclic coordinates and a categorical
vocabulary are never split. No labels or learned rankings enter this search.
"""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path

from laia_flights.features import validate_config
from laia_flights.features.study import study_config


def quantities(feature):
    """Identify the underlying quantities independently of names/encodings."""
    part = feature['extract']
    part = {'month_name': 'month', 'weekday_name': 'weekday'}.get(part, part)
    parts = ('hour', 'minute') if part == 'minutes_since_midnight' else (part,)
    return frozenset((feature['source'], item) for item in parts)


def output_names(feature):
    name = feature['name']
    return {name + '_sin', name + '_cos'} if feature['encoding'] == 'cyclic' else {name}


def conflict(left, right):
    return bool(quantities(left) & quantities(right) or output_names(left) & output_names(right))


def candidate_features(grid, feature_config):
    """Build the declared catalog; validate custom features with serving rules."""
    explicit = grid['derived_ablation'].get('candidates')
    if explicit is not None:
        candidates = deepcopy(explicit)
    else:
        unique = {}
        for date, clock in product(grid['date_encodings'], grid['clock_encodings']):
            recipe = study_config(feature_config, date, clock)
            for feature in recipe['profiles'][recipe['active_profile']]:
                feature = deepcopy(feature)
                # Identity features retain their names; derived representations
                # get stable distinct names, e.g. cyclic_day_of_week.
                if feature['extract'] != 'identity':
                    feature['name'] = feature['encoding'] + '_' + feature['name']
                unique[json.dumps(feature, sort_keys=True)] = feature
        # Legacy study recipes encode cyclic clocks as whole time-of-day only.
        # Exhaustive feature search also compares each component's own cycle.
        if 'cyclic' in grid['clock_encodings']:
            for source, prefix in [('CRS_DEP_TIME', 'departure'), ('CRS_ARR_TIME', 'arrival')]:
                for part, period in [('hour', 24), ('minute', 60)]:
                    feature = dict(name=f'cyclic_{prefix}_{part}', source=source,
                                   extract=part, encoding='cyclic', period=period, offset=0)
                    unique[json.dumps(feature, sort_keys=True)] = feature
        candidates = sorted(unique.values(), key=lambda feature: feature['name'])
    names, definitions = set(), set()
    schema = json.loads((Path(__file__).resolve().parents[2] /
                         'configs/flight_features.schema.json').read_text())['$defs']['feature']
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema)
    for feature in candidates:
        validator.validate(feature)
        definition = {key: value for key, value in feature.items() if key != 'name'}
        # Text/numeric aliases for a calendar quantity are the same transform.
        if definition['encoding'] == 'categorical':
            definition['extract'] = {'month_name': 'month', 'weekday_name': 'weekday'}.get(
                definition['extract'], definition['extract'])
        signature = json.dumps(definition, sort_keys=True)
        if feature['name'] in names or signature in definitions:
            raise ValueError('Duplicate derived feature name or equivalent definition')
        names.add(feature['name'])
        definitions.add(signature)
        single = deepcopy(feature_config)
        single['profiles']['derived_ablation'] = [feature]
        single['active_profile'] = 'derived_ablation'
        validate_config(single)
    return candidates


def _components(candidates):
    remaining = set(range(len(candidates)))
    while remaining:
        pending = [min(remaining)]
        remaining.remove(pending[0])
        component = []
        while pending:
            index = pending.pop()
            component.append(index)
            neighbors = {other for other in remaining if conflict(candidates[index], candidates[other])}
            remaining.difference_update(neighbors)
            pending.extend(sorted(neighbors, reverse=True))
        yield sorted(component)


def _choices(candidates, component, position=0, selected=()):
    if position == len(component):
        yield selected
        return
    yield from _choices(candidates, component, position + 1, selected)
    index = component[position]
    if all(not conflict(candidates[index], candidates[other]) for other in selected):
        yield from _choices(candidates, component, position + 1, (*selected, index))


def count_subsets(candidates):
    """Count independent subsets component-wise, before Cartesian expansion."""
    count = 1
    for component in _components(candidates):
        count *= sum(1 for _ in _choices(candidates, component))
    return count - 1  # Empty predictors are not experiments.


def feature_subsets(candidates):
    """Yield every valid nonempty subset exactly once, in deterministic order."""
    choices = [tuple(_choices(candidates, component)) for component in _components(candidates)]
    for groups in product(*choices):
        indices = sorted(index for group in groups for index in group)
        if indices:
            yield [deepcopy(candidates[index]) for index in indices]


def subset_config(feature_config, features):
    result = deepcopy(feature_config)
    result['active_profile'] = 'derived_ablation'
    result['profiles']['derived_ablation'] = deepcopy(features)
    validate_config(result)
    return result


def sample_feature_pairs(candidates, representations, count, rng):
    """Balanced arms and uniform valid subsets without enumerating the powerset."""
    choices = [tuple(_choices(candidates, component)) for component in _components(candidates)]
    total = count_subsets(candidates)
    if count > total * len(representations):
        raise ValueError('Screening budget exceeds unique subset/projection pairs')
    result = []
    for number, representation in enumerate(representations):
        amount = count // len(representations) + int(number < count % len(representations))
        for rank in rng.sample(range(1, total + 1), amount):
            selected = []
            for options in reversed(choices):
                rank, index = divmod(rank, len(options))
                selected.extend(options[index])
            result.append(([deepcopy(candidates[index]) for index in sorted(selected)], deepcopy(representation)))
    rng.shuffle(result)
    return result
