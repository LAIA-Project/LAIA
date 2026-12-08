"""Budgeted feature screening, finite parameter batches and chronological confirmation."""
from copy import deepcopy
import random
import time

from sklearn.model_selection import ParameterGrid
from laia_flights.checkpoint import digest
from laia_flights.features.ablation import candidate_features, conflict, sample_feature_pairs, subset_config
from laia_flights.training.baselines import load_baselines, parameter_candidates, allowed_parameters
from laia_flights.training.execution import fallback_multiplier


def plan(config, features):
    policy = config['staged_search']
    catalog = load_baselines(config)
    stages = dict(screen=0, promote=0, tune=0, recheck=0, confirm=0, final=0)
    runs = 0
    retries = 0
    for model in config['models']:
        entry = catalog['models'][model['name']]
        trials = min(policy['parameter_trials'], len(ParameterGrid(entry['search_spaces']))) if entry['search_spaces'] else 0
        evaluations = dict(screen=policy['screen_candidates'], promote=policy['promote_candidates'],
            tune=policy['shortlist'] * trials, recheck=policy['shortlist'] * policy['feature_neighbors'],
            confirm=policy['confirm_candidates'] * len(policy['confirmation_seeds']), final=len(config['validation']['seeds']))
        folds = dict(screen=1, promote=policy['search_folds'], tune=policy['search_folds'],
                     recheck=policy['search_folds'], confirm=config['validation']['folds'], final=1)
        cost = sum(evaluations[key] * folds[key] for key in stages)
        retries += cost * (fallback_multiplier(config['resources'], model['name']) - 1)
        for key in stages:
            stages[key] += evaluations[key] * folds[key]
        runs += sum(evaluations.values())
    total = sum(stages.values())
    if runs > config['resources']['max_runs'] or total + retries > config['resources']['max_fits']:
        raise ValueError(f'Staged plan requires up to {runs} runs and {total + retries} fits including retry allowance')
    estimate = config['resources'].get('estimated_seconds_per_fit')
    if estimate is not None and (total + retries) * estimate > config['resources'].get('max_seconds', float('inf')):
        raise ValueError('Estimated staged workload exceeds max_seconds')
    # Validate/count the catalog only; never materialize exhaustive candidates.
    candidates = candidate_features(config['features'], features)
    from laia_flights.features.ablation import count_subsets
    if policy['screen_candidates'] > count_subsets(candidates) * len(config['representations']):
        raise ValueError('Screening budget exceeds available unique candidates')
    return dict(search_protocol='staged', stages=stages, seed_candidate_runs=runs,
        total_fits_upper_bound=total + retries, base_fits_upper_bound=total,
        accelerator_retry_fits_upper_bound=retries, max_fits=config['resources']['max_fits'],
        finalists_upper_bound=len(config['models']), final_validation_evaluations=len(config['models']) * len(config['validation']['seeds']),
        final_seeds=config['validation']['seeds'], exhaustive=False, valid_feature_subsets=count_subsets(candidates),
        vm_candidate_artifacts=len(config['models']) * (1 if config['selection'].get('seed_policy') == 'best_validation' else len(config['validation']['seeds'])),
        stage_sample_limits=policy['sample_limits'], final_sample_limit=config['validation']['max_per_split'],
        test_evaluated=False, feature_selection_enabled=False)


def make_spec(config, features, family, selected, representation, parameters):
    from laia_flights.training.configuration import model_metadata
    selected = sorted(deepcopy(selected), key=lambda value: value['name'])
    settings = dict(model=dict(name=family, parameters=deepcopy(parameters), search=dict(enabled=False, param_grid={})),
        date_encoding='per_feature', clock_encoding='per_feature', numeric_scaling=config['features']['numeric_scalers'][0],
        representation=deepcopy(representation), max_dense_bytes=config['resources']['max_dense_bytes'],
        classifier_seed=config['staged_search']['screen_seed'], final_refit_seed=config['validation']['seeds'][0],
        derived_features=[value['name'] for value in selected], configuration=subset_config(features, selected),
        search_protocol='staged', diagnostics='compact')
    settings.update(model_metadata(family, parameters))
    settings['name'] = family + '/staged/' + digest([settings['derived_features'], representation, parameters])
    return settings


def verify_spec(spec, config, features, baselines=None):
    baselines = baselines or load_baselines(config)
    family = spec['model']['name']
    if family not in {model['name'] for model in config['models']}:
        raise ValueError('Staged model was not selected')
    catalog = {item['name']: item for item in candidate_features(config['features'], features)}
    names = spec['derived_features']
    if not names or len(set(names)) != len(names) or any(name not in catalog for name in names):
        raise ValueError('Invalid staged features')
    selected = [catalog[name] for name in names]
    if any(conflict(left, right) for i, left in enumerate(selected) for right in selected[i+1:]):
        raise ValueError('Conflicting staged feature representations')
    if spec['representation'] not in config['representations'] or not allowed_parameters(baselines['models'][family], spec['model']['parameters']):
        raise ValueError('Staged parameters/projection outside declared search space')
    if spec != make_spec(config, features, family, selected, spec['representation'], spec['model']['parameters']):
        raise ValueError('Staged recipe differs from its canonical configuration')


def ranking(result):
    scores = result['scores']
    return (-scores['macro_f1'], -scores['delay_precision'], -scores['severe_recall'], result['spec']['name'])


def best_unique(results, count):
    unique = {result['spec']['name']: result for result in results if result.get('status') == 'evaluated'}
    return sorted(unique.values(), key=ranking)[:count]


def neighbors(spec, config, features, catalog, count, rng):
    selected = {name: next(value for value in catalog if value['name'] == name) for name in spec['derived_features']}
    proposals = {}
    def add(values, representation):
        if values:
            candidate = make_spec(config, features, spec['model']['name'], values, representation, spec['model']['parameters'])
            if candidate['name'] != spec['name']:
                proposals[candidate['name']] = candidate
    for value in catalog:
        if value['name'] in selected:
            add([item for name, item in selected.items() if name != value['name']], spec['representation'])
        else:
            add([item for item in selected.values() if not conflict(item, value)] + [value], spec['representation'])
    for representation in config['representations']:
        add(list(selected.values()), representation)
    return rng.sample(list(proposals.values()), min(count, len(proposals)))


def select(rows, labels, config, features, journal, budget, execution, devices):
    from laia_flights.training import evaluate_procedure, mean_scores
    from laia_flights.training.parallel import evaluate_seed
    policy = config['staged_search']
    baselines = load_baselines(config)
    catalog = candidate_features(config['features'], features)
    pairs = sample_feature_pairs(catalog, config['representations'], policy['screen_candidates'], random.Random(policy['sampling_seed']))
    order = random.Random(policy['sampling_seed']).sample(range(len(rows)), len(rows))
    traces, winners, confirmed_reports, executions, timings = {}, [], {}, [], []

    def evaluate(specs, stage, seeds, folds):
        specs = list({spec['name']: spec for spec in specs}.values())
        if not specs:
            return []
        started, fit_start = time.perf_counter(), budget.fits
        limit = min(len(rows), policy['sample_limits']['screen' if stage == 'screen' else 'search'])
        indices = order[:limit]
        stage_rows, stage_labels = [rows[i] for i in indices], [labels[i] for i in indices]
        reports = {spec['name']: [] for spec in specs}
        validation = dict(config['validation'], folds=folds)
        for seed in seeds:
            journal.population(seed, stage_rows, stage_labels, [], {}, scope=f'staged:{stage}')
            if execution is not None:
                computed, diagnostics = evaluate_seed(stage_rows, stage_labels, specs, seed, validation,
                    config['resources'], execution, devices, journal, budget)
                executions.append(dict(stage=stage, seed=seed, **diagnostics))
            else:
                computed = {spec['name']: evaluate_procedure(stage_rows, stage_labels, dict(spec, classifier_seed=seed), validation, budget) for spec in specs}
            for name, value in computed.items():
                reports[name].append(dict(seed=seed, **value))
        results = []
        for spec in specs:
            values = reports[spec['name']]
            result = dict(spec=spec, status='evaluated' if all(v['status'] == 'evaluated' for v in values) else 'failed', reports=values)
            if result['status'] == 'evaluated':
                result['scores'] = mean_scores([value['scores'] for value in values])
            results.append(result)
        timings.append(dict(stage=stage, model=specs[0]['model']['name'], candidates=len(specs),
            folds=folds, seeds=list(seeds), sample_size=len(stage_rows),
            fit_attempts=budget.fits - fit_start, elapsed_seconds=time.perf_counter() - started))
        return results

    def compact(results):
        return [dict(name=value['spec']['name'], status=value['status'], **({'scores': value['scores']} if 'scores' in value else {})) for value in results]

    for model in config['models']:
        family = model['name']
        entry = baselines['models'][family]
        rng = random.Random(digest([policy['sampling_seed'], family]))
        initial = [make_spec(config, features, family, selected, representation, entry['parameters']) for selected, representation in pairs]
        screen = evaluate(initial, 'screen', [policy['screen_seed']], 1)
        promoted = evaluate([r['spec'] for r in best_unique(screen, policy['promote_candidates'])], 'promote', [policy['screen_seed']], policy['search_folds'])
        shortlist = best_unique(promoted, policy['shortlist'])
        if not shortlist:
            raise ValueError(f'{family} has no valid staged screening candidate')
        tuned, tuning_trace = [], []
        for survivor in shortlist:
            spec = survivor['spec']
            trials = parameter_candidates(entry, policy['parameter_trials'], rng)
            best, stale, completed = survivor, 0, 0
            significant_score = best['scores']['macro_f1']
            trial_results = []
            stop = 'space_exhausted' if len(trials) < policy['parameter_trials'] else 'trial_cap'
            for start in range(0, len(trials), policy['batch_size']):
                batch = [make_spec(config, features, family, [next(f for f in catalog if f['name'] == name) for name in spec['derived_features']], spec['representation'], params) for params in trials[start:start+policy['batch_size']]]
                values = evaluate(batch, 'tune', [policy['screen_seed']], policy['search_folds'])
                trial_results.extend(values)
                completed += len(batch)
                candidate = best_unique([best, *values], 1)[0]
                improvement = candidate['scores']['macro_f1'] - significant_score
                if improvement >= policy['minimum_improvement']:
                    stale = 0
                    significant_score = candidate['scores']['macro_f1']
                else:
                    stale += 1
                best = candidate
                if completed >= policy['minimum_trials'] and stale >= policy['patience_batches']:
                    stop = 'plateau'
                    break
            tuned.append(best)
            tuning_trace.append(dict(parent=spec['name'], trials=compact(trial_results), stop=stop, completed_trials=completed))
        alternatives = [candidate for value in tuned for candidate in neighbors(value['spec'], config, features, catalog, policy['feature_neighbors'], rng)]
        rechecked = evaluate(alternatives, 'recheck', [policy['screen_seed']], policy['search_folds'])
        contenders = best_unique([*tuned, *rechecked], policy['confirm_candidates'])
        confirmation = evaluate([value['spec'] for value in contenders], 'confirm', policy['confirmation_seeds'], config['validation']['folds'])
        eligible = best_unique(confirmation, 1)
        if not eligible:
            raise ValueError(f'{family} has no complete confirmation result')
        winner = eligible[0]
        winners.append(winner['spec'])
        confirmed_reports[winner['spec']['name']] = winner['reports']
        traces[family] = dict(screen=compact(screen), promote=compact(promoted), tuning=tuning_trace,
                             recheck=compact(rechecked), confirm=compact(confirmation), selected=winner['spec']['name'])
    return winners, confirmed_reports, dict(version=1, protocol='staged', policy=policy, baseline_catalog_sha256=digest(baselines),
        winners=winners, stages=traces, execution=executions, timings=timings,
        training_population_size=len(rows), training_population_sha256=digest([rows, labels]),
        selection_period='2022_only', held_out_validation_used=False)
