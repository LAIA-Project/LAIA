"""Shared, bounded chronological selection; no tracking or serving side effects."""
from collections import defaultdict
from copy import deepcopy
import csv
import hashlib
import json
from math import prod
from pathlib import Path
import sys
import shutil
import time
import warnings

import joblib
import numpy as np

from laia_flights.data import development_sample
from laia_flights.training.evaluation import chronological_folds, evaluate, metric_scores, subgroup_reports
from laia_flights.features import fingerprint, with_profile
from laia_flights.training.configuration import configurations, fit_research, gaussian_diagnostics, model_parameter_grid, validate_experiment_config
from laia_flights.models.registry import make_classifier
from laia_flights.training.q4 import ROLE as Q4_ROLE, evaluate_population, prepare_population


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def experiment_plan(config, feature_config):
    config = validate_experiment_config(config)
    factors = config['features']
    count = prod(len(factors[key]) for key in
                 ('date_encodings', 'clock_encodings', 'numeric_scalers'))
    count *= len(config['models']) * len(config['representations'])
    seeds, outer, inner = (config['validation'][key] for key in ('seeds', 'folds', 'inner_folds'))
    total = count * len(seeds)
    if total > config['resources']['max_runs']:
        raise ValueError(f'Experiment requests {total} seed/candidate runs, above max_runs')
    settings = list(configurations(config, feature_config))
    if len({spec['name'] for spec in settings}) != len(settings):
        raise ValueError('Duplicate effective experiment names')
    search_sizes = [len(model_parameter_grid(spec['model']))
                    if spec['model']['search']['enabled'] else 0 for spec in settings]
    inner_fits = sum(search_sizes) * outer * inner * len(seeds)
    q4 = 'q4_comparison' in config['selection']
    if q4:
        final_search = sum(max(size for spec, size in zip(settings, search_sizes)
                               if spec['model']['name'] == model['name'])
                           for model in config['models']) * inner
    else:
        final_search = max(search_sizes) * inner if config['export_models'] else 0
    refits = len(config['models']) if q4 else int(config['export_models'])
    fits = total * outer + inner_fits + final_search + refits
    cap = config['resources'].get('max_fits', fits)
    if fits > cap:
        raise ValueError(f'Experiment requests up to {fits} fits, above max_fits={cap}')
    estimate = config['resources'].get('estimated_seconds_per_fit')
    seconds = fits * estimate if estimate is not None else None
    if seconds is not None and seconds > config['resources'].get('max_seconds', float('inf')):
        raise ValueError('Estimated workload exceeds configured max_seconds')
    # Key/dependency/CPU validation is bounded by grid dimensions, not its product.
    for model in config['models']:
        make_classifier(model['name'], model['parameters'], config['validation']['classifier_seed'])
        for key, values in model['search']['param_grid'].items():
            for value in values:
                make_classifier(model['name'], dict(model['parameters'], **{key: value}),
                                config['validation']['classifier_seed'])
    return settings, dict(candidates=count, seed_candidate_runs=total, fold_fits=total * outer,
                         inner_fold_fits=inner_fits, final_search_fits_upper_bound=final_search,
                         refits=refits, total_fits_upper_bound=fits, max_fits=cap,
                         estimated_seconds=seconds, search_execution_available=True,
                         period=config['validation']['period'], test_evaluated=False,
                         q4_selection_enabled=q4, finalists_upper_bound=refits if q4 else 0)


class FitBudget:
    """Check between fits; an in-progress native fit is not forcibly interrupted."""
    def __init__(self, plan, resources):
        self.limit = plan['max_fits']
        self.max_seconds = resources.get('max_seconds')
        self.started = time.monotonic()
        self.fits = 0

    def check(self):
        if self.max_seconds is not None and time.monotonic() - self.started >= self.max_seconds:
            raise TimeoutError('Training exceeded configured max_seconds between fits')

    def fit(self, rows, labels, settings):
        self.check()
        if self.fits >= self.limit:
            raise TimeoutError('Training exhausted configured max_fits')
        self.fits += 1
        with warnings.catch_warnings():
            warnings.simplefilter('error', UserWarning)
            predictor = fit_research(rows, labels, settings)
        self.check()
        return predictor


FIT_ERRORS = (ValueError, np.linalg.LinAlgError, UserWarning)


def subset(rows, labels, indices):
    return [rows[i] for i in indices], [labels[i] for i in indices]


def mean_scores(values):
    return {key: float(np.mean([value[key] for value in values])) for key in values[0]}


def tune_parameters(rows, labels, spec, inner_folds, budget):
    """Tune on supplied training population only; retain every unsuccessful grid."""
    if not spec['model']['search']['enabled']:
        return deepcopy(spec['model']['parameters']), dict(enabled=False, candidates=[])
    folds = chronological_folds(rows, labels, spec['configuration']['classes'], inner_folds)
    candidates = []
    for index, parameters in enumerate(model_parameter_grid(spec['model'])):
        trial = dict(index=index, parameters=parameters, folds=[], status='evaluated')
        candidate_spec = deepcopy(spec)
        candidate_spec['model']['parameters'] = parameters
        try:
            for number, (train, valid) in enumerate(folds, 1):
                train_rows, train_labels = subset(rows, labels, train)
                valid_rows, valid_labels = subset(rows, labels, valid)
                predictor = budget.fit(train_rows, train_labels, candidate_spec)
                scores = metric_scores(evaluate(predictor, valid_rows, valid_labels))
                del predictor
                trial['folds'].append(dict(fold=number, train_n=len(train), validation_n=len(valid),
                    train_start=min(row['FL_DATE'] for row in train_rows),
                    train_end=max(row['FL_DATE'] for row in train_rows),
                    validation_start=min(row['FL_DATE'] for row in valid_rows),
                    validation_end=max(row['FL_DATE'] for row in valid_rows), scores=scores))
            trial['scores'] = mean_scores([fold['scores'] for fold in trial['folds']])
        except FIT_ERRORS as error:
            trial.update(status='failed', reason=f'{type(error).__name__}: {error}')
            print(f"FAILED search {spec['name']} grid {index}: {trial['reason']}", file=sys.stderr)
        candidates.append(trial)
    completed = [trial for trial in candidates if trial['status'] == 'evaluated']
    trace = dict(enabled=True, metric='macro_f1', inner_folds=inner_folds, candidates=candidates)
    if not completed:
        return None, dict(trace, status='failed', reason='No complete inner-search candidate')
    best = sorted(completed, key=lambda trial: (-trial['scores']['macro_f1'], trial['index']))[0]
    return deepcopy(best['parameters']), dict(trace, status='selected', selected_index=best['index'],
                                             selected_parameters=best['parameters'])


def evaluate_procedure(rows, labels, spec, validation, budget):
    """One seed's outer evaluation of a fixed or internally tuned procedure."""
    reports = []
    for number, (train, valid) in enumerate(chronological_folds(
            rows, labels, spec['configuration']['classes'], validation['folds']), 1):
        train_rows, train_labels = subset(rows, labels, train)
        valid_rows, valid_labels = subset(rows, labels, valid)
        parameters, search = tune_parameters(train_rows, train_labels, spec, validation['inner_folds'], budget)
        report = dict(fold=number, train_n=len(train), validation_n=len(valid),
            train_start=min(row['FL_DATE'] for row in train_rows),
            train_end=max(row['FL_DATE'] for row in train_rows),
            validation_start=min(row['FL_DATE'] for row in valid_rows),
            validation_end=max(row['FL_DATE'] for row in valid_rows), search=search)
        reports.append(report)
        if parameters is None:
            return dict(status='failed', reason=search['reason'], folds=reports)
        candidate_spec = deepcopy(spec)
        candidate_spec['model']['parameters'] = parameters
        try:
            predictor = budget.fit(train_rows, train_labels, candidate_spec)
            metrics = evaluate(predictor, valid_rows, valid_labels)
            report.update(parameters=parameters, metrics=metrics, scores=metric_scores(metrics),
                subgroups={field: subgroup_reports(predictor, valid_rows, valid_labels, field)
                           for field in ('OP_UNIQUE_CARRIER', 'ORIGIN')},
                gaussian_diagnostics=gaussian_diagnostics(train_rows, train_labels,
                                                         spec['configuration'], predictor=predictor))
            del predictor
        except FIT_ERRORS as error:
            return dict(status='failed', reason=f'{type(error).__name__}: {error}', folds=reports)
    scores = mean_scores([report['scores'] for report in reports])
    return dict(status='evaluated', folds=reports, scores=scores,
                fold_std={key: float(np.std([report['scores'][key] for report in reports])) for key in scores})


def rank_procedures(reports, seeds, selection):
    groups = defaultdict(list)
    for report in reports:
        groups[report['name']].append(report)
    ranking = []
    for name, values in groups.items():
        if (len(values) != len(seeds) or {value['seed'] for value in values} != set(seeds)
                or any(value['status'] != 'evaluated' for value in values)):
            continue
        scores = mean_scores([value['scores'] for value in values])
        violations = [key for key, minimum in selection['minimum'].items() if scores[key] < minimum]
        ranking.append(dict(name=name, mean_macro_f1=scores['macro_f1'], scores=scores,
            seed_std=float(np.std([value['scores']['macro_f1'] for value in values], ddof=1))
                     if len(values) > 1 else None,
            completed_seeds=len(values), eligible=not violations, threshold_violations=violations))
    return sorted(ranking, key=lambda value: (-value['mean_macro_f1'], -value['scores']['delay_precision'],
                                              -value['scores']['severe_recall'], value['name']))


def sampled_population(paths, feature_config, config, seed):
    samples, counts = development_sample(paths, with_profile(feature_config, 'cyclical_with_arrival'),
        max_per_split=config['validation']['max_per_split'], seed=seed)
    items = samples['train']
    if config['validation']['period'] == 'pooled_development':
        items = items + samples['validation']
    return [item['record'] for item in items], [item['label'] for item in items], counts


def refit_procedure(spec, entry, directory, rows, labels, counts, config, lineage, reports, budget):
    """Freeze one development-selected recipe before any finalist comparison."""
    directory.mkdir()
    final_seed = config['validation']['final_refit_seed']
    report = dict(lineage, name=spec['name'], settings=spec, scores=entry['scores'],
        config_sha256=fingerprint(spec['configuration']), configuration=spec['configuration'],
        final_refit_seed=final_seed, aggregate_seed_std=entry['seed_std'],
        candidate_run_ids=[dict(name=value['name'], seed=value['seed'], run_id=value['run_id'])
                           for value in reports if 'run_id' in value],
        selection_score_not_independent_test=True)
    try:
        parameters, search = tune_parameters(rows, labels, spec, config['validation']['inner_folds'], budget)
        report.update(refit_rows=len(rows), counts=counts, final_search=search)
        if parameters is None:
            raise ValueError(search['reason'])
        final_spec = deepcopy(spec)
        final_spec['model']['parameters'] = parameters
        final_spec['classifier_seed'] = final_seed
        predictor = budget.fit(rows, labels, final_spec)
        joblib.dump(predictor, directory / 'predictor.joblib')
        write_json(directory / 'feature_config.json', predictor.config)
        report.update(status='refitted', settings=final_spec, configuration=predictor.config,
            config_sha256=predictor.config_hash,
            hyperparameters=predictor.estimator.steps[-1][1].get_params(deep=False),
            final_parameters=parameters, predictor_sha256=sha256(directory / 'predictor.joblib'))
    except (*FIT_ERRORS, TimeoutError) as error:
        report.update(status='failed', reason=f'{type(error).__name__}: {error}')
        print(f"FAILED final refit: {report['reason']}", file=sys.stderr)
    write_json(directory / 'report.json', report)
    return report


def compare_finalists(paths, output, finalists, config, feature_config, budget):
    """Q4 ranks frozen family winners; chosen bytes are copied, never retrained."""
    comparison = config['selection']['q4_comparison']
    population = output / 'q4-population.jsonl'
    evidence = prepare_population(paths, with_profile(feature_config, 'cyclical_with_arrival'),
                                  population, comparison, budget.check)
    evidence['population_sha256'] = sha256(population)
    write_json(output / 'q4-population.json', evidence)
    ranking = []
    for model, directory in finalists:
        # Only deserialize artifacts just fitted by this invocation.
        predictor = joblib.load(directory / 'predictor.joblib')
        result = evaluate_population(predictor, population, budget.check)
        del predictor
        report = json.loads((directory / 'report.json').read_text())
        violations = [key for key, minimum in config['selection']['minimum'].items()
                      if result['scores'][key] < minimum]
        report['q4_selection'] = dict(result, population=evidence, role=Q4_ROLE,
                                      eligible=not violations, threshold_violations=violations)
        write_json(directory / 'report.json', report)
        ranking.append(dict(name=report['name'], model=model, scores=result['scores'],
                            mean_macro_f1=result['scores']['macro_f1'],
                            eligible=not violations, threshold_violations=violations,
                            development_scores=report['scores'],
                            predictor_sha256=report['predictor_sha256'],
                            config_sha256=report['config_sha256']))
    ranking.sort(key=lambda value: (-value['mean_macro_f1'], -value['scores']['delay_precision'],
                                     -value['scores']['severe_recall'], value['name']))
    result = dict(role=Q4_ROLE, population=evidence, ranking=ranking,
                  selected=next((value for value in ranking if value['eligible']), None))
    write_json(output / 'q4-comparison.json', result)
    if result['selected'] is None:
        raise ValueError('No Q4 finalist meets configured thresholds')
    directory = next(directory for _, directory in finalists
                     if json.loads((directory / 'report.json').read_text())['name']
                     == result['selected']['name'])
    selected = output / 'selected'
    selected.mkdir()
    for name in ('predictor.joblib', 'feature_config.json', 'report.json'):
        shutil.copyfile(directory / name, selected / name)
    return result


def run_training(paths, output, config, feature_config, *, source=None, tracker=None, model_name=None):
    """Evaluate procedures; optionally compare family finalists before registering."""
    config = validate_experiment_config(config)
    settings, plan = experiment_plan(config, feature_config)
    output = Path(output)
    if output.exists():
        raise ValueError('Use a new output directory; existing evidence is never overwritten')
    if tracker is not None and (not model_name or not config['export_models']):
        raise ValueError('Tracking requires a model_name and export_models=true')
    paths = list(paths)
    root = Path(__file__).resolve().parents[2]
    lineage = dict(source or {}, experiment_config=config, experiment_sha256=fingerprint(config),
        base_config_sha256=fingerprint(feature_config), plan=plan, test_evaluated=False,
        input_sha256={str(path): sha256(path) for path in paths},
        dependency_sha256={name: sha256(root / name) for name in
                           ('requirements.txt', 'requirements-experiments.txt', 'requirements-tracking.txt')},
        experiment_schema_sha256=sha256(root / 'configs/training/schema.json'),
        source_file_sha256={str(path.relative_to(root)): sha256(path)
                            for path in sorted((root / 'laia_flights').rglob('*.py'))})
    output.mkdir(parents=True)
    write_json(output / 'experiment.json', lineage)
    budget = FitBudget(plan, config['resources'])
    reports = []
    for seed in config['validation']['seeds']:
        rows, labels, counts = sampled_population(paths, feature_config, config, seed)
        for number, spec in enumerate(settings):
            directory = output / f'seed-{seed}' / f'candidate-{number:04d}'
            directory.mkdir(parents=True)
            started = time.monotonic()
            try:
                result = evaluate_procedure(rows, labels, spec, config['validation'], budget)
            except TimeoutError as error:
                reason = f'{type(error).__name__}: {error}'
                write_json(directory / 'report.json', dict(name=spec['name'], seed=seed,
                    status='budget_exceeded', reason=reason, test_evaluated=False))
                write_json(output / 'summary.json', dict(status='budget_exceeded', reason=reason,
                    plan=plan, fits_executed=budget.fits, selected=None, models_published=False,
                    test_evaluated=False))
                raise
            except FIT_ERRORS as error:
                result = dict(status='failed', reason=f'{type(error).__name__}: {error}', folds=[])
            report = dict(result, name=spec['name'], seed=seed, settings=spec, counts=counts,
                          elapsed_seconds=time.monotonic() - started, test_evaluated=False)
            if report['status'] == 'failed':
                print(f"FAILED seed {seed} {spec['name']}: {report['reason']}", file=sys.stderr)
            write_json(directory / 'report.json', report)
            if tracker is not None:
                write_json(output / 'summary.json', dict(status='tracking_candidate_pending',
                    name=spec['name'], seed=seed, models_published=False, test_evaluated=False))
                report['run_id'] = tracker.candidate(directory / 'report.json', lineage)
                write_json(directory / 'report.json', report)
            reports.append(report)
    ranking = rank_procedures(reports, config['validation']['seeds'], config['selection'])
    eligible = [entry for entry in ranking if entry['eligible']]
    q4 = 'q4_comparison' in config['selection']
    champions = []
    missing = []
    if q4:
        for model in config['models']:
            names = {spec['name'] for spec in settings if spec['model']['name'] == model['name']}
            champion = next((entry for entry in eligible if entry['name'] in names), None)
            if champion is None:
                missing.append(model['name'])
            else:
                champions.append((model['name'], champion))
    failures = [dict(name=r['name'], seed=r['seed'], reason=r['reason']) for r in reports if r['status'] == 'failed']
    summary = dict(plan=plan, ranking=ranking, failures=failures, selection=config['selection'],
                   test_evaluated=False, models_published=False, selected=eligible[0] if eligible else None,
                   status='completed_with_failures' if failures else 'completed')
    if q4:
        summary.update(selected=None, family_champions=[dict(entry, model=model) for model, entry in champions],
                       q4_selection_enabled=True, q4_role=Q4_ROLE)
    if missing:
        summary.update(status='no_eligible_candidate',
                       selection_error='No complete eligible development recipe for families: ' + ', '.join(missing))
    elif not eligible:
        summary.update(status='no_eligible_candidate', selection_error='No complete candidate meets configured thresholds')
    elif config['export_models']:
        summary['status'] = 'refit_pending'
    write_json(output / 'summary.json', summary)
    with (output / 'ranking.csv').open('w', newline='') as stream:
        fields = ['name', 'mean_macro_f1', 'seed_std', 'completed_seeds', 'eligible']
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(ranking)
    if config['export_models'] and eligible and not missing:
        final_seed = config['validation']['final_refit_seed']
        try:
            rows, labels, counts = sampled_population(paths, feature_config, config, final_seed)
        except (*FIT_ERRORS, TimeoutError, OSError) as error:
            reason = f'{type(error).__name__}: {error}'
            summary.update(status='refit_failed', selected=None, refit_error=reason, fits_executed=budget.fits)
            write_json(output / 'summary.json', summary)
            print(f'FAILED final sampling: {reason}', file=sys.stderr)
            return summary
        targets = champions if q4 else [(None, eligible[0])]
        finalists = []
        for model, entry in targets:
            spec = next(spec for spec in settings if spec['name'] == entry['name'])
            directory = output / 'finalists' / model if q4 else output / 'selected'
            directory.parent.mkdir(parents=True, exist_ok=True)
            final_report = refit_procedure(spec, entry, directory, rows, labels, counts,
                                          config, lineage, reports, budget)
            if final_report['status'] != 'refitted':
                summary.update(status='refit_failed', selected=None, refit_error=final_report['reason'])
                break
            finalists.append((model, directory))
        else:
            if q4:
                summary['status'] = 'q4_comparison_pending'
                write_json(output / 'summary.json', summary)
                try:
                    comparison = compare_finalists(paths, output, finalists, config, feature_config, budget)
                except (*FIT_ERRORS, TimeoutError, OSError) as error:
                    summary.update(status='q4_comparison_failed', selected=None,
                                   q4_error=f'{type(error).__name__}: {error}', fits_executed=budget.fits)
                    write_json(output / 'summary.json', summary)
                    print(f"FAILED Q4 comparison: {summary['q4_error']}", file=sys.stderr)
                    raise
                summary.update(q4_comparison=comparison, selected=comparison['selected'])
                final_report = json.loads((output / 'selected/report.json').read_text())
            directory = output / 'selected'
            summary['status'] = 'completed_with_failures' if failures else 'completed'
            summary['refit'] = dict(directory='selected', final_refit_seed=final_seed,
                                   predictor_sha256=final_report['predictor_sha256'])
            if tracker is not None:
                summary['status'] = 'registration_pending'
                write_json(output / 'summary.json', summary)
                summary['mlflow'] = tracker.winner(directory, model_name)
                summary['models_published'] = True
                summary['status'] = 'completed_with_failures' if failures else 'completed'
    summary['fits_executed'] = budget.fits
    write_json(output / 'summary.json', summary)
    return summary
