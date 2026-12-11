"""Deterministic window reservoirs drawn before encoding, without future labels."""
from collections import Counter
from contextlib import ExitStack, closing, nullcontext
from copy import deepcopy
from datetime import date, datetime, time, timedelta, timezone
import random
import re
import math
import sqlite3

from laia_flights.data import canonical_row, csv_record, iter_csv, severity
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.data.historical_rates import (
    UnverifiableHistorySchedule, prepare_history_row, prepare_scheduled_history_flight,
)
from laia_flights.features.historical_rates import NaturalHistoryStore, Flight, UnverifiableArrivalTime
from laia_flights.monitoring.identity import IneligibleFlight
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


def _raw_day(row):
    fields = [name for name in ('FL_DATE', 'FlightDate') if name in row]
    if len(fields) != 1:
        raise ValueError('Expected exactly one flight-date field')
    raw_day = row[fields[0]]
    day = date.fromisoformat(raw_day)
    if day.isoformat() != raw_day:
        raise ValueError('Noncanonical date')
    return day


def _history_fit_boundaries(paths, features, policy, timezones):
    """Find earliest holdout schedules before reading any holdout outcomes."""
    intervals = [(date.fromisoformat(w['validation_start']), date.fromisoformat(w['validation_end']))
                 for w in policy['windows']]
    intervals.append((date.fromisoformat(features['splits']['validation']['start']),
                      date.fromisoformat(features['splits']['validation']['end'])))
    earliest = [None] * len(intervals)
    history_start = date.fromisoformat(features['splits']['train']['start'])
    history_end = date.fromisoformat(features['splits']['test']['start'])
    for row in iter_csv(paths):
        try:
            day = _raw_day(row)
        except (KeyError, TypeError, ValueError):
            continue
        if day >= history_end:
            raise ValueError('Compact development inputs must exclude Q4/test dates')
        # A Python timezone offset is strictly less than 24 hours. If even
        # this lower bound cannot precede a known cutoff, no schedule on the
        # local day can change it.
        lower_bound = datetime.combine(day, time.min, timezone.utc) - timedelta(days=1)
        needed = [i for i, (start, end) in enumerate(intervals)
                  if start <= day < end and (earliest[i] is None or lower_bound < earliest[i])]
        if not needed:
            continue
        flight = prepare_scheduled_history_flight(
            row, config=features, origin_timezones=timezones.zones,
            history_start=history_start, history_end=history_end,
        )
        scheduled = flight.scheduled_at.astimezone(timezone.utc)
        for i in needed:
            if earliest[i] is None or scheduled < earliest[i]:
                earliest[i] = scheduled
    if any(value is None for value in earliest):
        raise ValueError('Every holdout requires at least one valid scheduled flight')
    return earliest


def _populate_natural_history_store(paths, features, history_timezones, store, *, history_end=None,
                                    on_unverifiable=None):
    counts = Counter()
    for _, item in _natural_history_rows(paths, features, history_timezones, counts, history_end=history_end,
                                         on_unverifiable=on_unverifiable):
        store.add(item)
    return dict(counts)


def _natural_history_rows(paths, features, history_timezones, counts, *, history_end=None, on_unverifiable=None):
    train_start = date.fromisoformat(features['splits']['train']['start'])
    protected_start = date.fromisoformat(features['splits']['test']['start'])
    if history_end is None:
        history_end = min(protected_start, date(2023, 1, 1))
    if type(history_end) is not date or not train_start < history_end <= protected_start:
        raise ValueError('History end must remain within development dates')
    for raw in iter_csv(paths):
        try:
            raw_day = _raw_day(raw)
        except (KeyError, TypeError, ValueError):
            counts['invalid_date'] += 1
            continue
        if raw_day >= protected_start:
            raise ValueError('Compact development inputs must exclude Q4/test dates')
        if raw_day >= history_end:
            counts['outside_history'] += 1
            continue
        if not train_start <= raw_day:
            counts['outside_history'] += 1
            continue
        _, reason = severity(canonical_row(raw, features))
        if reason is not None:
            counts[reason] += 1
            continue
        try:
            item = prepare_history_row(
                raw, config=features, origin_timezones=history_timezones.zones,
                history_start=train_start, history_end=history_end,
            )
        except IneligibleFlight:
            counts['ineligible'] += 1
            continue
        except UnverifiableArrivalTime:
            counts['unverifiable_arrival_time'] += 1
            if on_unverifiable is not None:
                on_unverifiable(raw)
            continue
        except UnverifiableHistorySchedule:
            counts['invalid_scheduled_duration'] += 1
            continue
        yield raw, item


def rolling_validation_history(
    paths, targets, features, history_timezones, *, sigma_time=60.0, sigma_duration=20.0, m=10.0,
):
    """Compute research-only rolling validation features after model selection.

    Validation outcomes are read to build natural history, so callers must not
    use this helper during search or before the model-selection boundary.
    """
    if not isinstance(history_timezones, AirportTimezones):
        raise ValueError('Rolling validation requires an AirportTimezones mapping')
    if not isinstance(targets, list):
        raise ValueError('Validation targets must be a list')
    start = date.fromisoformat(features['splits']['validation']['start'])
    end = date.fromisoformat(features['splits']['validation']['end'])
    flights = [
        prepare_scheduled_history_flight(
            row, config=features, origin_timezones=history_timezones.zones,
            history_start=start, history_end=end,
        )
        for row in targets
    ]
    if len({flight.identity for flight in flights}) != len(flights):
        raise ValueError('Duplicate validation flight identity')
    targets_by_identity = {flight.identity: flight for flight in flights}
    excluded_targets = {}

    def record_excluded_target(raw):
        flight = prepare_scheduled_history_flight(
            raw, config=features, origin_timezones=history_timezones.zones,
            history_start=date.fromisoformat(features['splits']['train']['start']), history_end=end,
        )
        if flight.identity in targets_by_identity:
            if flight.identity in excluded_targets:
                raise ValueError('Duplicate validation flight identity in natural history')
            excluded_targets[flight.identity] = flight

    with NaturalHistoryStore(availability_source='simulated actual arrival') as store:
        counts = _populate_natural_history_store(
            paths, features, history_timezones, store, history_end=end,
            on_unverifiable=record_excluded_target)
        for flight in flights:
            row = store._db.execute(
                'SELECT scheduled_us, origin, destination, weekday, month, time_bucket '
                'FROM history WHERE identity = ?', (flight.identity,),
            ).fetchone()
            expected = (store._us(flight.scheduled_at), flight.origin, flight.destination,
                        flight.day.isoweekday(), flight.day.month, flight.time_bucket)
            if row is None:
                if excluded_targets.get(flight.identity) != flight:
                    raise ValueError('Validation flight is missing from eligible natural history')
                continue
            if flight.identity in excluded_targets:
                raise ValueError('Duplicate validation flight identity in natural history')
            if row != expected:
                raise ValueError('Validation flight identity has conflicting scheduled context')
        estimates = store.batch_probabilities(
            [(flight, flight.scheduled_at) for flight in flights],
            sigma_time=sigma_time, sigma_duration=sigma_duration, m=m,
        )
        metadata = dict(availability_source=store.availability_source,
                        history_end=end.isoformat(), store_count=store.count,
                        source_counts=counts, airport_source_sha256=history_timezones.sha256,
                        sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
    return [_history_probability_features(values) for values in estimates], metadata


def validation_population_evidence(items):
    """Fingerprint ordered physical flights, predictors and labels independently of history."""
    from laia_flights.monitoring.identity import extract_flight_identity, flight_key

    identities = [extract_flight_identity(item.get('flight_identity'), required=True) for item in items]
    for identity, item in zip(identities, items, strict=True):
        if any(field in item['record'] and item['record'][field] != value for field, value in identity.items()):
            raise ValueError('Validation flight identity conflicts with predictors')
    keys = [flight_key(identity) for identity in identities]
    if len(set(keys)) != len(keys):
        raise ValueError('Duplicate validation flight identity')
    population = [
        dict(identity=identity,
             record={key: value for key, value in item['record'].items() if not key.startswith('HISTORY_')},
             label=item['label'])
        for identity, item in zip(identities, items, strict=True)
    ]
    return dict(n=len(items), identities_sha256=digest(keys), population_sha256=digest(population),
                class_counts=dict(Counter(item['label'] for item in items)))


def paired_protocol(experiment):
    protocol = deepcopy(experiment)
    protocol['compact_search'].pop('natural_history_features', None)
    protocol['compact_search'].pop('rolling_holdout_history', None)
    return protocol


def paired_provenance(run_provenance):
    if not isinstance(run_provenance.get('history'), dict) or 'identity' not in run_provenance['history']:
        raise ValueError('Pairing requires pinned history-source provenance in both arms')
    provenance = {key: value for key, value in run_provenance.items()
                  if key not in {'experiment', 'history', 'paired_baseline'}}
    provenance['history_source'] = run_provenance['history']['identity']
    return provenance


def paired_model_recipes(selected_specs):
    if not selected_specs:
        raise ValueError('Pairing requires selected model recipes')
    return [
        {key: deepcopy(spec[key]) for key in (
            'model', 'encoding_recipe', 'imbalance_policy', 'representation',
            'numeric_scaling', 'classifier_seed', 'final_refit_seed')}
        for spec in sorted(selected_specs, key=lambda spec: spec['model']['name'])
    ]


def paired_population_evidence(populations, validation, experiment, *, run_provenance, selected_specs):
    """Describe comparable sampled populations without added historical predictors."""
    if 'historical_sampling' not in populations:
        raise ValueError('Pairing requires time-aware supervision in both arms')
    protocol = paired_protocol(experiment)
    sampling = protocol['compact_search']
    natural = experiment['compact_search'].get('natural_history_features')
    provenance = paired_provenance(run_provenance)

    def population(items):
        if not items or any('historical' not in item for item in items):
            raise ValueError('Pairing requires nonempty populations with historical identity')
        identities = [item['historical']['identity'] for item in items]
        if len(set(identities)) != len(identities):
            raise ValueError('Duplicate paired flight identity')
        base = [
            dict(historical=item['historical'], label=item['label'],
                 record={key: value for key, value in item['record'].items() if not key.startswith('HISTORY_')})
            for item in items
        ]
        return dict(n=len(items), identities_sha256=digest(identities), population_sha256=digest(base),
                    class_counts=dict(Counter(item['label'] for item in items)))

    def training(group):
        return dict(natural=population(group['natural']), balanced=population(group['balanced']),
                    eligible=group['eligible'], class_quota=group['class_quota'])

    if not populations['windows'] or len(populations['windows']) != len(sampling['windows']):
        raise ValueError('Pairing requires chronological windows')
    windows = [
        dict(**training(window), holdout=population(window['holdout']))
        for window in populations['windows']
    ]
    curve = {
        size: dict(natural=population(group['natural']), balanced=population(group['balanced']))
        for size, group in populations.get('learning_curve', {}).items()
    }
    return dict(version=1, arm='history' if natural is not None else 'baseline',
                protocol_sha256=digest(protocol), provenance_sha256=digest(provenance),
                selected_models=paired_model_recipes(selected_specs),
                supervision=deepcopy(populations['historical_sampling']),
                counts=dict(populations['counts']), windows=windows,
                final=training(populations['final']), learning_curve=curve,
                validation=validation_population_evidence(validation))


def verify_paired_populations(baseline, enhanced):
    """Fail closed on mismatched generated evidence; never infer pairing from metrics."""
    fields = {'protocol_sha256', 'provenance_sha256', 'supervision', 'counts', 'windows',
              'final', 'learning_curve', 'validation', 'selected_models'}
    required = fields | {'version', 'arm'}

    def population(value):
        if (not isinstance(value, dict)
                or set(value) != {'n', 'identities_sha256', 'population_sha256', 'class_counts'}
                or type(value['n']) is not int or value['n'] < 1
                or not isinstance(value['class_counts'], dict)
                or not set(value['class_counts']) <= {'on_time', 'moderate_delay', 'severe_delay'}
                or any(type(count) is not int or count < 1 for count in value['class_counts'].values())):
            return False
        return (sum(value['class_counts'].values()) == value['n']
                and all(isinstance(value[key], str) and re.fullmatch(r'[a-f0-9]{64}', value[key])
                        for key in ('identities_sha256', 'population_sha256')))

    def training(value):
        return (isinstance(value, dict) and 'natural' in value and 'balanced' in value
                and population(value['natural']) and population(value['balanced']))

    for evidence, arm in ((baseline, 'baseline'), (enhanced, 'history')):
        if (not isinstance(evidence, dict) or set(evidence) != required
                or type(evidence['version']) is not int or evidence['version'] != 1 or evidence['arm'] != arm
                or not isinstance(evidence['windows'], list) or not evidence['windows']
                or any(not training(window) or not population(window.get('holdout')) for window in evidence['windows'])
                or not training(evidence['final']) or not population(evidence['validation'])
                or not isinstance(evidence['learning_curve'], dict)
                or any(not training(group) for group in evidence['learning_curve'].values())
                or not isinstance(evidence['selected_models'], list) or not evidence['selected_models']):
            raise ValueError('Invalid paired population evidence or arm')
    for field in sorted(fields):
        if baseline[field] != enhanced[field]:
            raise ValueError(f'Paired population mismatch: {field}')
    return dict(version=1, status='verified', baseline_sha256=digest(baseline),
                history_sha256=digest(enhanced),
                shared_population_sha256=digest({field: baseline[field] for field in sorted(fields)}))


def attach_validation_history(
    items, paths, features, history_timezones, *, sigma_time=60.0, sigma_duration=20.0, m=10.0,
):
    """Attach rolling features after selection without mutating sampled baseline records."""
    population = validation_population_evidence(items)
    targets = [dict(item['record'], **item['flight_identity']) for item in items]
    values, metadata = rolling_validation_history(
        paths, targets, features, history_timezones,
        sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
    enhanced = [
        dict(item, record=dict(item['record'], **history))
        for item, history in zip(items, values, strict=True)
    ]
    metadata.update(population=population,
                    feature_config_sha256=digest(_history_feature_config(features)),
                    cutoff='scheduled_departure')
    return enhanced, metadata


def _history_probability_features(probabilities):
    if probabilities is None:
        return {}
    return dict(zip(
        ("HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY"),
        probabilities, strict=True))


def _attach_natural_history_values(
    item,
    store,
    target,
    cutoff,
    *,
    sigma_time,
    sigma_duration,
    m,
):
    probabilities = store.batch_probabilities(
        [(target, cutoff)], sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)[0]
    values = _history_probability_features(probabilities)
    item["record"].update(values)
    item["historical_features"] = values or None


def _attach_natural_history_batch(
    populations,
    boundaries,
    store,
    *,
    sigma_time,
    sigma_duration,
    m,
    rolling_holdout_history=False,
):
    requests = []
    items = []

    def collect(population, boundary=None):
        for index, original in enumerate(population):
            item = dict(original, record=dict(original["record"]))
            population[index] = item
            historical = item.get("historical")
            if historical is None:
                continue
            scheduled = datetime.fromisoformat(historical["scheduled_at"])
            target = Flight(
                historical["identity"], item["record"]["ORIGIN"], item["record"]["DEST"], scheduled,
                item["record"]["CRS_ELAPSED_TIME"],
            )
            requests.append((target, boundary if boundary is not None else scheduled))
            items.append(item)

    for index, window in enumerate(populations["windows"]):
        collect(window["natural"])
        collect(window["balanced"])
        collect(window["holdout"], None if rolling_holdout_history else boundaries[index])
    collect(populations["final"]["natural"])
    collect(populations["final"]["balanced"])
    estimates = store.batch_probabilities(
        requests, sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)
    for item, probabilities in zip(items, estimates, strict=True):
        values = _history_probability_features(probabilities)
        item["record"].update(values)
        item["historical_features"] = values or None


def sample_training(
    paths,
    features,
    policy,
    *,
    learning_curve_sizes=None,
    history_timezones=None,
    natural_history_features=None,
    history_store_path=None,
    rolling_holdout_history=False,
):
    with ExitStack() as stack:
        return _sample_training(
            paths, features, policy, learning_curve_sizes=learning_curve_sizes,
            history_timezones=history_timezones, natural_history_features=natural_history_features,
            history_store_path=history_store_path, rolling_holdout_history=rolling_holdout_history,
            stack=stack,
        )


def _sample_training(
    paths,
    features,
    policy,
    *,
    learning_curve_sizes,
    history_timezones,
    natural_history_features,
    history_store_path,
    rolling_holdout_history,
    stack,
):
    """Draw deterministic samples; optional historical timing uses two archive passes."""
    if history_timezones is not None and not isinstance(history_timezones, AirportTimezones):
        raise ValueError('Historical sampling requires an AirportTimezones mapping')
    if type(rolling_holdout_history) is not bool:
        raise ValueError('Rolling holdout history must be a boolean')
    if rolling_holdout_history and natural_history_features is None:
        raise ValueError('Rolling holdout history requires natural history features')
    if history_store_path is not None and natural_history_features is None:
        raise ValueError('A history store requires natural history features')
    if natural_history_features is not None:
        if history_timezones is None:
            raise ValueError('Natural history features require history_timezones')
        if not isinstance(natural_history_features, dict):
            raise ValueError('Natural history options must be a dictionary')
        if set(natural_history_features) != {'sigma_time', 'sigma_duration', 'm'}:
            raise ValueError('Kernel history requires sigma_time, sigma_duration and m')
        for name, value in natural_history_features.items():
            if (type(value) not in (int, float) or not math.isfinite(value) or value <= 0):
                raise ValueError(f'Kernel history {name} must be positive and finite')
    if history_timezones is not None or natural_history_features is not None:
        paths = tuple(paths)
    boundaries = (_history_fit_boundaries(paths, features, policy, history_timezones)
                  if history_timezones is not None else None)
    natural_store = None
    natural_counts = None
    feature_config = features
    store_metadata = None
    if natural_history_features is not None:
        if history_store_path is None:
            natural_store = stack.enter_context(NaturalHistoryStore(availability_source='simulated actual arrival'))
            natural_counts = _populate_natural_history_store(
                paths, features, history_timezones, natural_store)
        else:
            from laia_flights.training.history_store import open_history_store
            natural_store, store_metadata = open_history_store(paths, history_store_path, features, history_timezones)
            stack.enter_context(natural_store)
            natural_counts = store_metadata['source_counts']
        feature_config = _history_feature_config(features)
    classes = features['classes']
    seed = policy['sampling_seed']
    windows = [dict(training=training_reservoir(policy['window_train_limit'], [seed, i], classes),
                    holdout=Reservoir(policy['window_validation_limit'], digest([seed, i, 'holdout'])))
               for i in range(len(policy['windows']))]
    final = training_reservoir(policy['final_train_limit'], [seed, 'final'], classes)
    counts = Counter()
    history_counts = Counter()
    history_identity = closing(sqlite3.connect('')) if boundaries is not None else nullcontext()
    with history_identity as identity_db:
        if identity_db is not None:
            identity_db.execute('CREATE TABLE flights (identity TEXT PRIMARY KEY) WITHOUT ROWID')
        for raw in iter_csv(paths):
            if boundaries is not None:
                try:
                    raw_day = _raw_day(raw)
                except (KeyError, TypeError, ValueError):
                    counts['raw'] += 1
                    counts['invalid_date'] += 1
                    continue
                if raw_day >= date.fromisoformat(features['splits']['test']['start']):
                    raise ValueError('Compact development inputs must exclude Q4/test dates')
                if (date.fromisoformat(features['splits']['validation']['start']) <= raw_day
                        < date.fromisoformat(features['splits']['validation']['end'])):
                    counts['raw'] += 1
                    counts['withheld_validation_rows'] += 1
                    continue
            _sample_training_row(raw, features, policy, windows, final, counts, boundaries,
                                 history_timezones, history_counts, identity_db,
                                 natural_store, natural_history_features)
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
    if natural_store is not None:
        _attach_natural_history_batch(
            populations,
            boundaries[:-1],
            natural_store,
            sigma_time=natural_history_features['sigma_time'],
            sigma_duration=natural_history_features['sigma_duration'],
            m=natural_history_features['m'],
            rolling_holdout_history=rolling_holdout_history,
        )
        natural_store_count = natural_store.count
        populations['natural_history_features'] = dict(
            availability_source='simulated actual arrival',
            sigma_time=natural_history_features['sigma_time'],
            sigma_duration=natural_history_features['sigma_duration'],
            m=natural_history_features['m'],
            store_count=natural_store_count,
            source_counts=dict(natural_counts),
            feature_config_sha256=digest(feature_config),
        )
        if store_metadata is not None:
            populations['natural_history_features']['store_content_sha256'] = store_metadata['content_sha256']
        if rolling_holdout_history:
            populations['natural_history_features']['holdout_cutoff'] = 'scheduled_departure'
        populations['feature_config'] = feature_config
    if boundaries is not None:
        populations['historical_sampling'] = dict(
            airport_source_sha256=history_timezones.sha256,
            fit_at=[value.isoformat() for value in boundaries[:-1]],
            final_fit_at=boundaries[-1].isoformat(), counts=dict(history_counts))
    if learning_curve_sizes is not None:
        populations['learning_curve'] = nested_learning_curve(
            populations['final'], learning_curve_sizes, seed, classes)
    return populations


def _sample_training_row(raw, features, policy, windows, final, counts, boundaries,
                         history_timezones, history_counts, identity_db,
                         natural_store=None, natural_history_features=None):
    counts['raw'] += 1
    row = canonical_row(raw, features)
    try:
        day = row['FL_DATE']
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError('Noncanonical date')
    except (KeyError, TypeError, ValueError):
        counts['invalid_date'] += 1
        return
    if day >= features['splits']['test']['start']:
        raise ValueError('Compact development inputs must exclude Q4/test dates')
    if features['splits']['validation']['start'] <= day < features['splits']['validation']['end']:
        counts['withheld_validation_rows'] += 1
        return
    if not features['splits']['train']['start'] <= day < features['splits']['train']['end']:
        counts['out_of_scope'] += 1
        return
    label, reason = severity(row)
    if reason:
        counts[reason] += 1
        return
    try:
        record = csv_record(row, features)
    except InputError:
        counts['invalid_predictor'] += 1
        return
    item = dict(record=record, label=label)
    available = scheduled = None
    valid_timing = True
    if boundaries is not None:
        timing_options = dict(config=features, origin_timezones=history_timezones.zones,
                              history_start=date.fromisoformat(features['splits']['train']['start']),
                              history_end=date.fromisoformat(features['splits']['validation']['start']))
        try:
            historical = prepare_history_row(row, **timing_options)
        except UnverifiableArrivalTime:
            valid_timing = False
            counts['unverifiable_arrival_time'] += 1
            flight = prepare_scheduled_history_flight(row, **timing_options)
        else:
            flight = historical.flight
            available = historical.available_at.astimezone(timezone.utc)
        try:
            identity_db.execute('INSERT INTO flights (identity) VALUES (?)', (flight.identity,))
        except sqlite3.IntegrityError as exc:
            raise ValueError('Duplicate historical flight identity') from exc
        scheduled = flight.scheduled_at.astimezone(timezone.utc)
        if valid_timing:
            item['historical'] = dict(identity=flight.identity,
                                      scheduled_at=flight.scheduled_at.isoformat(),
                                      available_at=available.isoformat())
    if valid_timing:
        counts['eligible_training_rows'] += 1
    if valid_timing and (boundaries is None or (scheduled < boundaries[-1] and available < boundaries[-1])):
        add_training(final, item)
    elif valid_timing and scheduled >= boundaries[-1]:
        history_counts['final_departure_at_or_after_fit'] += 1
    elif valid_timing:
        history_counts['final_label_unavailable_at_fit'] += 1
    for i, (window, limits) in enumerate(zip(windows, policy['windows'])):
        if valid_timing and limits['train_start'] <= day < limits['train_end']:
            if boundaries is None or (scheduled < boundaries[i] and available < boundaries[i]):
                add_training(window['training'], item)
            elif scheduled >= boundaries[i]:
                history_counts[f'window_{i}_departure_at_or_after_fit'] += 1
            else:
                history_counts[f'window_{i}_label_unavailable_at_fit'] += 1
        if limits['validation_start'] <= day < limits['validation_end']:
            if boundaries is not None:
                holdout_flight = prepare_scheduled_history_flight(
                    raw, config=features, origin_timezones=history_timezones.zones,
                    history_start=date.fromisoformat(features['splits']['train']['start']),
                    history_end=date.fromisoformat(features['splits']['validation']['start']),
                )
                holdout = dict(
                    item, historical=dict(identity=holdout_flight.identity,
                                          scheduled_at=holdout_flight.scheduled_at.isoformat()),
                )
            else:
                holdout = item
            window['holdout'].add(holdout)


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


def _history_feature_config(features):
    result = deepcopy(features)
    result.setdefault("fields", {})
    for name in ("HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY"):
        result["fields"][name] = {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
            "availability": "before_scheduled_departure",
            "reason": "Point-in-time kernel-weighted historical class probability.",
        }
    definitions = [
        dict(name="historical_p_on_time", source="HISTORY_P_ON_TIME",
             extract="identity", encoding="numeric"),
        dict(name="historical_p_moderate_delay", source="HISTORY_P_MODERATE_DELAY",
             extract="identity", encoding="numeric"),
        dict(name="historical_p_severe_delay", source="HISTORY_P_SEVERE_DELAY",
             extract="identity", encoding="numeric"),
    ]
    profile = result["active_profile"]
    existing = {(item["name"], item["source"]) for item in result["profiles"][profile]}
    result["profiles"][profile].extend(item for item in definitions
                                       if (item["name"], item["source"]) not in existing)
    from laia_flights.features import validate_config
    validate_config(result)
    return result


def _base_history_feature_config(features):
    result = deepcopy(features)
    for name, profile in result["profiles"].items():
        result["profiles"][name] = [
            item for item in profile if not item["source"].startswith("HISTORY_")]
    for field in tuple(result.get("fields", {})):
        if field.startswith("HISTORY_"):
            del result["fields"][field]
    from laia_flights.features import validate_config
    validate_config(result)
    return result


def attach_natural_history_features(
    populations,
    paths,
    features,
    policy,
    history_timezones,
    *,
    sigma_time=60.0,
    sigma_duration=20.0,
    m=10.0,
    rolling_holdout_history=False,
):
    """Attach natural rates with frozen or explicitly rolling holdout history."""
    if not isinstance(history_timezones, AirportTimezones):
        raise ValueError("Natural history requires an AirportTimezones mapping")
    for name, value in (("sigma_time", sigma_time), ("sigma_duration", sigma_duration), ("m", m)):
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")
    if type(rolling_holdout_history) is not bool:
        raise ValueError("Rolling holdout history must be a boolean")
    with NaturalHistoryStore(availability_source="simulated actual arrival") as store:
        counts = _populate_natural_history_store(paths, features, history_timezones, store)

        feature_config = _history_feature_config(features)

        def target_from_item(item):
            identity = item.get("historical", {}).get("identity")
            if identity is None:
                raise ValueError("Training item lacks historical identity")
            scheduled = datetime.fromisoformat(item["historical"]["scheduled_at"])
            return Flight(identity, item["record"]["ORIGIN"], item["record"]["DEST"], scheduled,
                          item["record"]["CRS_ELAPSED_TIME"])

        def attach(items, cutoff=None, *, skip_missing=False):
            for index, original in enumerate(items):
                if skip_missing and "historical" not in original:
                    continue
                item = dict(original, record=dict(original["record"]))
                items[index] = item
                target = target_from_item(item)
                _attach_natural_history_values(
                    item, store, target, cutoff if cutoff is not None else target.scheduled_at,
                    sigma_time=sigma_time, sigma_duration=sigma_duration, m=m)

        for index, window in enumerate(populations["windows"]):
            boundary = datetime.fromisoformat(populations["historical_sampling"]["fit_at"][index])
            attach(window["natural"], skip_missing=True)
            attach(window["balanced"], skip_missing=True)
            attach(window["holdout"], None if rolling_holdout_history else boundary)
        attach(populations["final"]["natural"], skip_missing=True)
        attach(populations["final"]["balanced"], skip_missing=True)
    populations["historical_features"] = dict(
        availability_source="simulated actual arrival",
        sigma_time=sigma_time,
        sigma_duration=sigma_duration,
        m=m,
        store_count=store.count,
        natural_history_counts=dict(counts),
        feature_config_sha256=digest(feature_config),
    )
    if rolling_holdout_history:
        populations["historical_features"]["holdout_cutoff"] = "scheduled_departure"
    populations["feature_config"] = feature_config
    return populations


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
