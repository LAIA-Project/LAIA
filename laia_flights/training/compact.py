"""Fixed information, 48 grouped encodings, fold-local imbalance and small grids."""
from copy import deepcopy
from datetime import date
from itertools import product
import time

from sklearn.model_selection import ParameterGrid

from laia_flights.checkpoint import digest
from laia_flights.features.ablation import candidate_features, subset_config
from laia_flights.models.registry import make_classifier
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
        selected = list(fixed)
        selected.extend(f for f in catalog if f['source'] == 'FL_DATE' and f['encoding'] == calendar)
        for source, style in [('CRS_DEP_TIME', departure), ('CRS_ARR_TIME', arrival)]:
            selected.extend(f for f in catalog if f['source'] == source and
                ((style == 'time_of_day' and f['extract'] == 'minutes_since_midnight') or
                 (style != 'time_of_day' and f['extract'] in {'hour', 'minute'} and f['encoding'] == style)))
        result.append(dict(calendar=calendar, departure=departure, arrival=arrival,
                           features=sorted(selected, key=lambda x: x['name'])))
    return result


def parameters(config, family):
    base = load_baselines()['models'][family]['parameters']
    return [dict(deepcopy(base), **values) for values in ParameterGrid(config['compact_search']['parameter_grids'][family])]


def make_spec(config, features, family, recipe, policy, params):
    spec = dict(model=dict(name=family, parameters=deepcopy(params), search=dict(enabled=False, param_grid={})),
        configuration=subset_config(features, recipe['features']), derived_features=[f['name'] for f in recipe['features']],
        encoding_recipe={key: recipe[key] for key in ('calendar', 'departure', 'arrival')},
        imbalance_policy=policy, representation=dict(kind='none', scope='numeric'),
        numeric_scaling=config['features']['numeric_scalers'][0], max_dense_bytes=config['resources']['max_dense_bytes'],
        classifier_seed=config['compact_search']['search_seed'], final_refit_seed=config['validation']['seeds'][0],
        search_protocol='compact', diagnostics='compact', date_encoding='per_feature', clock_encoding='per_feature')
    spec['name'] = family + '/compact/' + digest([spec['encoding_recipe'], policy, params])
    return spec


def verify_spec(spec, config, features, baselines=None):
    family = spec['model']['name']
    if family not in {m['name'] for m in config['models']} or spec.get('imbalance_policy') not in POLICIES:
        raise ValueError('Invalid compact model/imbalance policy')
    recipe = next((r for r in recipes(config, features) if
        {k: r[k] for k in ('calendar', 'departure', 'arrival')} == spec.get('encoding_recipe')), None)
    base = (baselines or load_baselines())['models'][family]['parameters']
    if recipe is None or spec['model']['parameters'] not in [base, *parameters(config, family)]:
        raise ValueError('Compact winner outside declared encodings/grid')
    expected = make_spec(config, features, family, recipe, spec['imbalance_policy'], spec['model']['parameters'])
    if spec != expected:
        raise ValueError('Compact winner differs from complete frozen recipe')


def validate_policy(config):
    p = config['compact_search']
    temporal = config.get('temporal_study')
    if temporal is not None:
        expected_temporal = dict(learning_curve_sizes=list(LEARNING_CURVE_SIZES),
                                 learning_curve_seeds=list(LEARNING_CURVE_SEEDS),
                                 export_size=200000, validation_sample_size=10000)
        if temporal != expected_temporal:
            raise ValueError('Temporal study sizes, seeds and export cap are fixed by the reviewed protocol')
        if p['windows'] != list(TEMPORAL_WINDOWS):
            raise ValueError('Temporal study requires the four expanding half-open 2022 windows')
        if (p['shortlist'] != 3 or p['window_train_limit'] != 10000 or
                p['window_validation_limit'] != 5000 or p['final_train_limit'] != temporal['export_size'] or
                config['validation']['max_per_split'] != temporal['validation_sample_size'] or
                config['validation']['seeds'] != list(LEARNING_CURVE_SEEDS) or
                config['validation']['folds'] != len(TEMPORAL_WINDOWS)):
            raise ValueError('Temporal study caps, finalists, validation sample and seeds are fixed')
        if {model['name'] for model in config['models']} != {'forest', 'xgboost', 'lightgbm'}:
            raise ValueError('Temporal study requires the forest, XGBoost and LightGBM families')
    elif (p['shortlist'] != 2 or len(p['windows']) != 2 or
          config['validation']['folds'] != 2):
        raise ValueError('Historical compact protocol requires two windows and a two-candidate shortlist')
    if set(p['imbalance_policies']) != set(POLICIES) or len(p['imbalance_policies']) != 3:
        raise ValueError('Compact search requires all three distinct imbalance policies')
    if len(config['validation']['seeds']) != 5 or len(set(config['validation']['seeds'])) != 5:
        raise ValueError('Compact export requires five distinct final seeds')
    if config['representations'] != [dict(kind='none', scope='numeric')]:
        raise ValueError('Compact search excludes PCA/LDA projections')
    if (config['features'].get('source_sets') or config['features'].get('derived_ablation') or
            config['features']['drop_sources'] or len(config['features']['numeric_scalers']) != 1):
        raise ValueError('Compact search keeps fixed predictor information and one numeric scaler')
    styles = {'numeric', 'categorical', 'cyclic'}
    if set(config['features']['date_encodings']) != styles or set(config['features']['clock_encodings']) != styles:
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
    baselines = load_baselines()
    import inspect
    for model in config['models']:
        family = model['name']
        if model['parameters'] or model.get('search', {}).get('enabled') or model.get('search', {}).get('param_grid'):
            raise ValueError('Compact models use catalog baselines and declared compact grids')
        base = baselines['models'][family]['parameters']
        if (base.get('class_weight') is not None or base.get('scale_pos_weight', 1) not in (None, 1) or
                base.get('is_unbalance', False)):
            raise ValueError('Compact baselines cannot hide a second imbalance policy')
        if 'sample_weight' not in inspect.signature(make_classifier(family, baselines['models'][family]['parameters']).fit).parameters:
            raise ValueError('Compact model must support fold-local sample weights')
        if any(k in {'n_jobs', 'random_state', 'device', 'device_type', 'class_weight', 'scale_pos_weight', 'is_unbalance', 'probability'}
               for k in p['parameter_grids'][family]):
            raise ValueError('Compact grid cannot override execution, seeds or imbalance controls')
        if len(ParameterGrid(p['parameter_grids'][family])) > 8:
            raise ValueError('Compact grid is limited to eight settings per model')
        if temporal is not None and len(ParameterGrid(p['parameter_grids'][family])) != 8:
            raise ValueError('Temporal study requires all eight existing parameter settings per family')
        for value in parameters(config, family):
            make_classifier(family, value)


def plan(config, features):
    p = config['compact_search']
    windows = len(p['windows'])
    temporal = config.get('temporal_study') is not None
    final_runs_per_family = ((len(LEARNING_CURVE_SIZES) * len(LEARNING_CURVE_SEEDS)) if temporal else 5)
    policies = len(POLICIES)
    screen = len(recipes(config, features)) * policies
    stages = dict(screen=0, tune=0, final=0)
    runs = 0
    for model in config['models']:
        family = model['name']
        tuned = p['shortlist'] * len(parameters(config, family))
        mult = fallback_multiplier(config['resources'], family)
        stages['screen'] += screen * windows * mult
        stages['tune'] += tuned * windows * mult
        stages['final'] += final_runs_per_family * mult
        runs += screen + tuned + final_runs_per_family
    fits = sum(stages.values())
    if fits > config['resources']['max_fits'] or runs > config['resources']['max_runs']:
        raise ValueError(f'Compact plan requires {fits} fits / {runs} runs; increase explicit resource caps')
    seconds = config['resources'].get('estimated_seconds_per_fit')
    if seconds is not None and fits * seconds > config['resources'].get('max_seconds', float('inf')):
        raise ValueError('Compact plan exceeds estimated time budget')
    result = dict(search_protocol='compact', stages=stages, total_fits_upper_bound=fits,
                  seed_candidate_runs=runs, encoding_recipes=48, imbalance_policies=list(POLICIES),
                  final_seeds=config['validation']['seeds'],
                  final_validation_evaluations=final_runs_per_family * len(config['models']))
    if temporal:
        result.update(promoted_encoding_diverse_finalists=p['shortlist'] * len(config['models']),
                      learning_curve_sizes=list(LEARNING_CURVE_SIZES),
                      learning_curve_seed_fits=len(LEARNING_CURVE_SIZES) * len(LEARNING_CURVE_SEEDS) * len(config['models']),
                      full_export_models=len(LEARNING_CURVE_SEEDS) * len(config['models']),
                      vm_candidate_models=len(config['models']))
    return result


def select(populations, config, features, journal, budget, execution, devices):
    from laia_flights import training
    from laia_flights.training.staged import best_unique
    from laia_flights.training.parallel import evaluate_seed
    p = config['compact_search']
    catalog = recipes(config, features)
    baselines = load_baselines()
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
               for m in config['models'] for r in catalog for policy in POLICIES]
    screened = evaluate(initial, 'screen')
    tuning, retained = [], []
    screened_by_family, promoted_by_family = {}, {}
    for model in config['models']:
        family = model['name']
        family_screened = [v for v in screened if v['spec']['model']['name'] == family]
        survivors = (best_encoding_unique(family_screened, p['shortlist'])
                     if config.get('temporal_study') is not None else best_unique(family_screened, p['shortlist']))
        if not survivors:
            raise ValueError(f'{family} has no valid compact screening recipe')
        if config.get('temporal_study') is not None and len(survivors) != p['shortlist']:
            raise ValueError(f'{family} did not yield three encoding-diverse temporal finalists')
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
        traces[family] = dict(screen=compact(screened_by_family[family]),
                              retained_baselines=compact([v for v in retained if v['spec']['model']['name'] == family]),
                              tuning=compact([v for v in tuned if v['spec']['model']['name'] == family]),
                              selected=best['spec']['name'])
        if config.get('temporal_study') is not None:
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
