"""Fixed information, optional fixed encoding, fold-local imbalance and bounded grids."""
from copy import deepcopy
from datetime import date
from itertools import product
import time

from sklearn.model_selection import ParameterGrid

from laia_flights.checkpoint import digest
from laia_flights.features.ablation import candidate_features, subset_config
from laia_flights.models.registry import make_classifier, model_capabilities
from laia_flights.training.baselines import load_baselines
from laia_flights.training.execution import fallback_multiplier
from laia_flights.training.compact_data import evidence, window_dataset

POLICIES = ('natural', 'class_weighted', 'class_balanced')
TEMPORAL_WINDOWS = (
    dict(train_start='2022-01-01', train_end='2022-04-16', validation_start='2022-04-16', validation_end='2022-05-01'),
    dict(train_start='2022-01-01', train_end='2022-07-16', validation_start='2022-07-16', validation_end='2022-08-01'),
    dict(train_start='2022-01-01', train_end='2022-10-16', validation_start='2022-10-16', validation_end='2022-11-01'),
    dict(train_start='2022-01-01', train_end='2022-12-16', validation_start='2022-12-16', validation_end='2023-01-01'),
)
LEARNING_CURVE_SIZES = (50000, 100000, 200000)
LEARNING_CURVE_SEEDS = (42, 43, 44, 45, 46)


def recipes(config, features):
    grid = dict(date_encodings=['numeric', 'categorical', 'cyclic'],
                clock_encodings=['numeric', 'categorical', 'cyclic'], derived_ablation=dict(enabled=True))
    catalog = candidate_features(grid, features)
    fixed = [f for f in catalog if f['extract'] == 'identity']
    result = []
    for calendar, departure, arrival in product(('numeric', 'categorical', 'cyclic'),
            ('numeric', 'categorical', 'cyclic', 'time_of_day'), ('numeric', 'categorical', 'cyclic', 'time_of_day')):
        encoding = dict(calendar=calendar, departure=departure, arrival=arrival)
        if config['compact_search'].get('fixed_encoding', encoding) != encoding:
            continue
        selected = list(fixed)
        selected.extend(f for f in catalog if f['source'] == 'FL_DATE' and f['encoding'] == calendar)
        for source, style in [('CRS_DEP_TIME', departure), ('CRS_ARR_TIME', arrival)]:
            selected.extend(f for f in catalog if f['source'] == source and
                ((style == 'time_of_day' and f['extract'] == 'minutes_since_midnight') or
                 (style != 'time_of_day' and f['extract'] in {'hour', 'minute'} and f['encoding'] == style)))
        result.append(dict(calendar=calendar, departure=departure, arrival=arrival,
                           features=sorted(selected, key=lambda x: x['name'])))
    return result


def parameters(config, family, baselines=None):
    base = (baselines or load_baselines(config))['models'][family]['parameters']
    declared = config['compact_search']['parameter_grids'][family]
    branches = [declared] if isinstance(declared, dict) else declared
    complete = [{**{key: [value] for key, value in base.items()}, **branch} for branch in branches]
    for index, left in enumerate(complete):
        for right in complete[index + 1:]:
            if set(left) == set(right) and all(any(value in right[key] for value in values)
                                             for key, values in left.items()):
                raise ValueError('Conditional compact grids must not contain duplicate parameter settings')
    return ParameterGrid(complete)


def policies_for_model(config, family):
    policy = config['compact_search']
    return policy.get('model_imbalance_policies', {}).get(family, policy['imbalance_policies'])


def allowed_parameters(config, family, params, base):
    if params == base:
        return True
    declared = config['compact_search']['parameter_grids'][family]
    branches = [declared] if isinstance(declared, dict) else declared
    return any(set(params) == set(base) | set(branch) and
               all(params[key] in values for key, values in branch.items()) and
               all(params[key] == value for key, value in base.items() if key not in branch)
               for branch in branches)


def make_spec(config, features, family, recipe, policy, params):
    from laia_flights.training.configuration import model_metadata
    recipe_features = deepcopy(recipe['features'])
    selected_features = recipe_features
    experiment_features = features
    natural = config['compact_search'].get('natural_history_features')
    if natural is not None:
        from laia_flights.training.compact_data import _history_feature_config
        experiment_features = _history_feature_config(features)
        historical_names = {
            'historical_p_on_time', 'historical_p_moderate_delay', 'historical_p_severe_delay',
        }
        selected_features = [
            *recipe_features,
            *[item for item in experiment_features['profiles'][experiment_features['active_profile']]
              if item['name'] in historical_names],
        ]
    spec = dict(model=dict(name=family, parameters=deepcopy(params), search=dict(enabled=False, param_grid={})),
        configuration=subset_config(experiment_features, selected_features),
        derived_features=[f['name'] for f in selected_features],
        encoding_recipe={key: recipe[key] for key in ('calendar', 'departure', 'arrival')},
        imbalance_policy=policy, representation=dict(kind='none', scope='numeric'),
        numeric_scaling=config['features']['numeric_scalers'][0], max_dense_bytes=config['resources']['max_dense_bytes'],
        classifier_seed=config['compact_search']['search_seed'], final_refit_seed=config['validation']['seeds'][0],
        search_protocol='compact', diagnostics='compact', date_encoding='per_feature', clock_encoding='per_feature')
    spec.update(model_metadata(family, params))
    identity = [spec['encoding_recipe'], policy, params]
    if natural is not None:
        spec['history_model_policy'] = 'matched_base_model'
        spec['natural_history_features'] = deepcopy(natural)
        identity.append(natural)
    spec['name'] = family + '/compact/' + digest(identity)
    return spec


def verify_spec(spec, config, features, baselines=None):
    family = spec['model']['name']
    if family not in {m['name'] for m in config['models']} or spec.get('imbalance_policy') not in policies_for_model(config, family):
        raise ValueError('Invalid compact model/imbalance policy')
    recipe = next((r for r in recipes(config, features) if
        {k: r[k] for k in ('calendar', 'departure', 'arrival')} == spec.get('encoding_recipe')), None)
    base = (baselines or load_baselines(config))['models'][family]['parameters']
    if recipe is None or not allowed_parameters(config, family, spec['model']['parameters'], base):
        raise ValueError('Compact winner outside declared encodings/grid')
    expected = make_spec(config, features, family, recipe, spec['imbalance_policy'], spec['model']['parameters'])
    if spec != expected:
        raise ValueError('Compact winner differs from complete frozen recipe')


def validate_policy(config):
    p = config['compact_search']
    natural = p.get('natural_history_features')
    if p.get('rolling_holdout_history', False) and natural is None:
        raise ValueError('Rolling holdout history requires natural_history_features')
    if natural is not None:
        expected = {'sigma_time', 'sigma_duration', 'm', 'airport_source_sha256'}
        if set(natural) != expected:
            raise ValueError('Kernel history requires bandwidths, smoothing and airport source SHA-256')
        import math
        if any(type(natural[key]) not in (int, float) or not math.isfinite(natural[key])
               or natural[key] <= 0 for key in ('sigma_time', 'sigma_duration', 'm')):
            raise ValueError('Kernel-history settings must be positive and finite')
        import re
        if not re.fullmatch(r'[a-f0-9]{64}', natural['airport_source_sha256']):
            raise ValueError('Natural-history airport source requires a lowercase SHA-256')
    fixed = p.get('fixed_encoding')
    temporal = config.get('temporal_study')
    if temporal is not None:
        sizes = temporal['learning_curve_sizes']
        if sizes != sorted(set(sizes)) or temporal['export_size'] not in sizes:
            raise ValueError('Temporal sizes must be increasing and include the predesignated export size')
        if (p['final_train_limit'] < max(sizes) or
                config['validation']['max_per_split'] != temporal['validation_sample_size'] or
                config['validation']['seeds'] != temporal['learning_curve_seeds']):
            raise ValueError('Temporal reservoir, validation cap and final seeds must match the learning curve')
    if config['validation']['folds'] != len(p['windows']):
        raise ValueError('Compact fold count must match its chronological windows')
    if len(config['validation']['seeds']) < 2 or len(set(config['validation']['seeds'])) != len(config['validation']['seeds']):
        raise ValueError('Compact export requires at least two distinct final seeds for its sample SD')
    if config['representations'] != [dict(kind='none', scope='numeric')]:
        raise ValueError('Compact search excludes PCA/LDA projections')
    if (config['features'].get('source_sets') or config['features'].get('derived_ablation') or
            config['features']['drop_sources'] or len(config['features']['numeric_scalers']) != 1):
        raise ValueError('Compact search keeps fixed predictor information and one numeric scaler')
    styles = {'numeric', 'categorical', 'cyclic'}
    if fixed:
        expected_clocks = {'cyclic' if fixed[key] == 'time_of_day' else fixed[key]
                           for key in ('departure', 'arrival')}
        if (set(config['features']['date_encodings']) != {fixed['calendar']} or
                set(config['features']['clock_encodings']) != expected_clocks or p['shortlist'] != 1):
            raise ValueError('Fixed encoding requires matching declared styles and shortlist=1 (no shortlisting)')
    elif set(config['features']['date_encodings']) != styles or set(config['features']['clock_encodings']) != styles:
        raise ValueError('Compact search requires the declared three encoding styles')
    if p['final_train_limit'] < p['window_train_limit'] or config['validation']['max_per_split'] < 3:
        raise ValueError('Compact final population cannot be smaller than search; validation needs all classes')
    if p['window_train_limit'] < 3 or p['final_train_limit'] < 3:
        raise ValueError('Compact training limits must allow all classes')
    for window in p['windows']:
        for value in window.values():
            if date.fromisoformat(value).isoformat() != value:
                raise ValueError('Compact windows require canonical ISO dates')
        if not ('2022-01-01' <= window['train_start'] < window['train_end'] <= window['validation_start'] <
                window['validation_end'] <= '2023-01-01'):
            raise ValueError('Compact windows must train strictly before holdout within 2022')
    if len({digest(w) for w in p['windows']}) != len(p['windows']):
        raise ValueError('Duplicate compact windows')
    if set(p['parameter_grids']) != {m['name'] for m in config['models']}:
        raise ValueError('Compact grids must match selected models')
    if not set(p.get('model_imbalance_policies', {})) <= {m['name'] for m in config['models']}:
        raise ValueError('Per-model imbalance policies must refer to selected models')
    baselines = load_baselines(config)
    for model in config['models']:
        family = model['name']
        if model['parameters'] or model.get('search', {}).get('enabled') or model.get('search', {}).get('param_grid'):
            raise ValueError('Compact models use catalog baselines and declared compact grids')
        base = baselines['models'][family]['parameters']
        if (base.get('class_weight') is not None or base.get('scale_pos_weight', 1) not in (None, 1) or
                base.get('is_unbalance', False) or base.get('class_weights') is not None or
                base.get('auto_class_weights') not in (None, 'None')):
            raise ValueError('Compact baselines cannot hide a second imbalance policy')
        capabilities = model_capabilities(family, base)
        requested = policies_for_model(config, family)
        if 'class_weighted' in requested and not capabilities['sample_weight']:
            raise ValueError(f'{family} does not support class_weighted; declare compatible per-model policies')
        if capabilities['intrinsic_balancing'] and requested != ['natural']:
            raise ValueError(f'{family} balances internally; declare only the natural external policy')
        if not fixed and p['shortlist'] > (48 if temporal is not None else 48 * len(requested)):
            raise ValueError(f'{family} shortlist exceeds available compatible screening candidates')
        declared = p['parameter_grids'][family]
        branches = [declared] if isinstance(declared, dict) else declared
        controls = {'n_jobs', 'thread_count', 'random_state', 'random_seed', 'device', 'device_type', 'task_type',
                    'allow_writing_files', 'cat_features', 'class_weight', 'class_weights', 'auto_class_weights',
                    'scale_pos_weight', 'is_unbalance', 'probability'}
        if capabilities['intrinsic_balancing']:
            controls |= {'sampling_strategy', 'replacement', 'bootstrap'}
        if any(k in controls for branch in branches for k in branch):
            raise ValueError('Compact grid cannot override execution, seeds or imbalance controls')
        trials = len(parameters(config, family, baselines))
        parents = len(requested) if fixed else p['shortlist']
        multiplier = 2 if p.get('natural_history_features') is not None else 1
        if trials * parents * len(p['windows']) * multiplier > config['resources']['max_fits']:
            raise ValueError(f'{family} grid exceeds the explicit fit budget')
        for branch in branches:
            for key, values in branch.items():
                for value in values:
                    make_classifier(family, dict(base, **{key: value}))


def plan(config, features):
    p = config['compact_search']
    windows = len(p['windows'])
    study = config.get('temporal_study')
    fixed = p.get('fixed_encoding')
    encoding_count = len(recipes(config, features))
    final_runs_per_family = ((len(study['learning_curve_sizes']) * len(study['learning_curve_seeds']))
                            if study else len(config['validation']['seeds']))
    history_fit_multiplier = 2 if p.get('natural_history_features') is not None else 1
    stages = dict(screen=0, tune=0, final=0)
    if fixed:
        stages['baseline'] = 0
    runs = 0
    for model in config['models']:
        family = model['name']
        candidates = encoding_count * len(policies_for_model(config, family))
        screen = 0 if fixed else candidates
        baseline = candidates if fixed else 0
        tuned = (candidates if fixed else p['shortlist']) * len(ParameterGrid(p['parameter_grids'][family]))
        mult = fallback_multiplier(config['resources'], family)
        stages['screen'] += screen * windows * mult * history_fit_multiplier
        if fixed:
            stages['baseline'] += baseline * windows * mult * history_fit_multiplier
        stages['tune'] += tuned * windows * mult * history_fit_multiplier
        stages['final'] += final_runs_per_family * mult * history_fit_multiplier
        runs += screen + baseline + tuned + final_runs_per_family
    fits = sum(stages.values())
    if fits > config['resources']['max_fits'] or runs > config['resources']['max_runs']:
        raise ValueError(f'Compact plan requires {fits} fits / {runs} runs; increase explicit resource caps')
    seconds = config['resources'].get('estimated_seconds_per_fit')
    if seconds is not None and fits * seconds > config['resources'].get('max_seconds', float('inf')):
        raise ValueError('Compact plan exceeds estimated time budget')
    result = dict(search_protocol='compact', stages=stages, total_fits_upper_bound=fits,
                  seed_candidate_runs=runs, encoding_recipes=encoding_count, imbalance_policies=p['imbalance_policies'],
                  history_predictor_fit_multiplier=history_fit_multiplier,
                  model_imbalance_policies={m['name']: policies_for_model(config, m['name']) for m in config['models']},
                  final_seeds=config['validation']['seeds'],
                  final_validation_evaluations=final_runs_per_family * len(config['models']))
    if study:
        result.update(learning_curve_sizes=study['learning_curve_sizes'],
                      learning_curve_seed_fits=final_runs_per_family * len(config['models']),
                      full_export_models=len(study['learning_curve_seeds']) * len(config['models']),
                      vm_candidate_models=len(config['models']))
        if not fixed:
            result['promoted_encoding_diverse_finalists'] = p['shortlist'] * len(config['models'])
    if fixed:
        result['fixed_encoding'] = fixed
    if p.get('natural_history_features') is not None:
        result.update(history_mode='offline_research', vm_candidate_models=0)
    return result


def select(populations, config, features, journal, budget, execution, devices):
    from laia_flights import training
    from laia_flights.training.staged import best_unique
    from laia_flights.training.parallel import evaluate_seed
    p = config['compact_search']
    fixed = p.get('fixed_encoding')
    catalog = recipes(config, features)
    baselines = load_baselines(config)
    execution_reports, timings = [], []
    recipe_by_id = {digest({k: r[k] for k in ('calendar', 'departure', 'arrival')}): r for r in catalog}

    def evaluate(specs, stage):
        results = []
        for policy in POLICIES:
            active = list({s['name']: s for s in specs if s['imbalance_policy'] == policy}.values())
            if not active:
                continue
            rows, labels, folds = window_dataset(populations, policy)
            journal.population(p['search_seed'], rows, labels, [], {}, scope=f'compact:{stage}:{policy}')
            started, fits_before = time.perf_counter(), budget.fits
            if execution is not None:
                computed, diagnostic = evaluate_seed(rows, labels, active, p['search_seed'], config['validation'],
                    config['resources'], execution, devices, journal, budget, folds_override=folds)
                execution_reports.append(dict(stage=stage, policy=policy, **diagnostic))
            else:
                computed = {s['name']: training.evaluate_procedure(rows, labels, s, config['validation'], budget,
                                                                  folds_override=folds) for s in active}
            results.extend(dict(spec=s, **computed[s['name']]) for s in active)
            timings.append(dict(stage=stage, policy=policy, candidates=len(active),
                elapsed_seconds=time.perf_counter() - started, fit_attempts=budget.fits - fits_before))
        return results

    def compact(values):
        return [dict(name=v['spec']['name'], encoding_recipe=v['spec']['encoding_recipe'],
                     imbalance_policy=v['spec']['imbalance_policy'], parameters=v['spec']['model']['parameters'], status=v['status'],
                     **({'scores': v['scores']} if 'scores' in v else {'reason': v.get('reason')})) for v in values]

    initial = [make_spec(config, features, m['name'], r, policy, baselines['models'][m['name']]['parameters'])
               for m in config['models'] for r in catalog for policy in policies_for_model(config, m['name'])]
    screened = evaluate(initial, 'baseline' if fixed else 'screen')
    tuning, retained = [], []
    screened_by_family, promoted_by_family = {}, {}
    for model in config['models']:
        family = model['name']
        family_screened = [v for v in screened if v['spec']['model']['name'] == family]
        survivors = (family_screened if fixed else
                     best_encoding_unique(family_screened, p['shortlist'])
                     if config.get('temporal_study') is not None else best_unique(family_screened, p['shortlist']))
        if not survivors:
            raise ValueError(f'{family} has no valid compact screening recipe')
        if not fixed and config.get('temporal_study') is not None and len(survivors) != p['shortlist']:
            raise ValueError(f'{family} did not yield {p["shortlist"]} encoding-diverse temporal finalists')
        screened_by_family[family] = family_screened
        promoted_by_family[family] = survivors
        retained.extend(survivors)
        for survivor in survivors:
            spec = survivor['spec']
            r = recipe_by_id[digest(spec['encoding_recipe'])]
            tuning.extend(make_spec(config, features, family, r, spec['imbalance_policy'], params)
                          for params in parameters(config, family))
    tuned = evaluate(tuning, 'tune')
    winners, reports, traces = [], {}, {}
    for model in config['models']:
        family = model['name']
        values = [v for v in [*retained, *tuned] if v['spec']['model']['name'] == family]
        eligible = best_unique(values, 1)
        if not eligible:
            raise ValueError(f'{family} has no valid compact grid recipe')
        best = eligible[0]
        winners.append(best['spec'])
        reports[best['spec']['name']] = [dict(seed=p['search_seed'], **{k: v for k, v in best.items() if k != 'spec'})]
        traces[family] = dict(screen=compact([] if fixed else screened_by_family[family]),
                              retained_baselines=compact([v for v in retained if v['spec']['model']['name'] == family]),
                              tuning=compact([v for v in tuned if v['spec']['model']['name'] == family]),
                              selected=best['spec']['name'])
        if config.get('temporal_study') is not None and not fixed:
            traces[family]['promoted'] = compact(promoted_by_family[family])
    populations_evidence = [dict(natural=evidence(w['natural']), balanced=evidence(w['balanced']),
                                holdout=evidence(w['holdout']), balanced_class_quota=w['class_quota'])
                            for w in populations['windows']]
    selection = dict(version=1, protocol='compact', policy=p, baseline_catalog_sha256=digest(baselines),
        selection_period='2022_only', held_out_validation_used=False, winners=winners, stages=traces,
        windows=populations_evidence, timings=timings, execution=execution_reports,
        counts=populations['counts'], final_populations={key: evidence(populations['final'][key]) for key in ('natural', 'balanced')})
    return winners, reports, selection


def best_encoding_unique(results, count):
    """Rank candidates as usual, then retain at most one policy per encoding."""
    unique = {result['spec']['name']: result for result in results if result.get('status') == 'evaluated'}
    ranked = sorted(unique.values(), key=lambda value: (
        -value['scores']['macro_f1'], -value['scores']['delay_precision'],
        -value['scores']['severe_recall'], value['spec']['name']))
    selected, seen = [], set()
    for result in ranked:
        recipe = result['spec']['encoding_recipe']
        identity = digest(recipe)
        if identity in seen:
            continue
        seen.add(identity)
        selected.append(result)
        if len(selected) == count:
            break
    return selected
