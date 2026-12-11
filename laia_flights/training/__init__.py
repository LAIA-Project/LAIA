"""Shared, bounded chronological selection; no tracking or serving side effects."""
from collections import Counter, defaultdict
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import sys
import shutil
import time
import warnings

import joblib
import numpy as np
from laia_flights.cache import cache_from_resources, training_cache
from laia_flights.checkpoint import current_journal

from laia_flights.data import development_sample
from laia_flights.training.evaluation import chronological_folds, evaluate, metric_scores, subgroup_reports
from laia_flights.features import fingerprint, validate_config, with_profile
from laia_flights.features.selection import component_test_count, score_sources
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
    if config['validation'].get('search_protocol') in {'staged', 'compact'}:
        if config['validation']['search_protocol'] == 'compact':
            from laia_flights.training.compact import plan
        else:
            from laia_flights.training.staged import plan
        return [], plan(config, feature_config)
    if config['validation'].get('search_protocol', 'nested') == 'joint':
        # Notebook and CLI use the same per-family, per-seed export contract.
        from scripts.training.local_finalists import local_plan
        config, settings, fits = local_plan(config, feature_config)
        total = len(settings) * len(config['validation']['seeds'])
        refits = len(config['models']) * len(config['validation']['seeds'])
        return settings, dict(candidates=len(settings), seed_candidate_runs=total,
            fold_fits=total * config['validation']['folds'], inner_fold_fits=0,
            final_search_fits_upper_bound=0, refits=refits, total_fits_upper_bound=fits,
            max_fits=config['resources']['max_fits'], search_protocol='joint',
            accelerator_retry_fits_upper_bound=fits - total * config['validation']['folds'] - refits,
            execution_policy=config['resources'].get('execution', {'enabled': False}),
            selection_score_not_independent_test=True, feature_selection_enabled=False,
            feature_selection_candidates=0, feature_selection_association_tests=0,
            max_feature_selection_tests=0, search_execution_available=True,
            estimated_seconds=(fits * config['resources']['estimated_seconds_per_fit']
                               if 'estimated_seconds_per_fit' in config['resources'] else None),
            period='2022_only', test_evaluated=False, q4_selection_enabled=False,
            finalists_upper_bound=len(config['models']))
    seeds, outer, inner = (config['validation'][key] for key in ('seeds', 'folds', 'inner_folds'))
    settings = list(configurations(config, feature_config))
    count = len(settings)
    total = count * len(seeds)
    if total > config['resources']['max_runs']:
        raise ValueError(f'Experiment requests {total} seed/candidate runs, above max_runs')
    if len({spec['name'] for spec in settings}) != len(settings):
        raise ValueError('Duplicate effective experiment names')
    inner_trials = [
        (len(model_parameter_grid(spec['model'])) *
         (8 if spec.get('feature_selection') else 1))
        if spec.get('feature_selection') or spec['model']['search']['enabled'] else 0
        for spec in settings
    ]
    inner_fits = sum(inner_trials) * outer * inner * len(seeds)
    q4 = 'q4_comparison' in config['selection']
    if q4:
        final_search = sum(max(size for spec, size in zip(settings, inner_trials)
                               if spec['model']['name'] == model['name'])
                           for model in config['models']) * inner
    else:
        final_search = max(inner_trials, default=0) * inner if config['export_models'] else 0
    refits = len(config['models']) if q4 else int(config['export_models'])
    fits = total * outer + inner_fits + final_search + refits
    cap = config['resources'].get('max_fits', fits)
    if fits > cap:
        raise ValueError(f'Experiment requests up to {fits} fits, above max_fits={cap}')
    estimate = config['resources'].get('estimated_seconds_per_fit')
    seconds = fits * estimate if estimate is not None else None
    if seconds is not None and seconds > config['resources'].get('max_seconds', float('inf')):
        raise ValueError('Estimated workload exceeds configured max_seconds')
    selection_specs = [spec for spec in settings if spec.get('feature_selection')]
    selection_tests = sum(
        component_test_count(spec['configuration']) * spec['feature_selection']['policy']['n_blocks']
        * len(seeds) * outer * (inner + 1)
        for spec in selection_specs
    )
    if config['export_models'] and selection_specs:
        per_model = {}
        for spec in selection_specs:
            per_model[spec['model']['name']] = max(
                per_model.get(spec['model']['name'], 0),
                component_test_count(spec['configuration'])
                * spec['feature_selection']['policy']['n_blocks'])
        if q4:
            selection_tests += sum(per_model.get(model['name'], 0)
                                   for model in config['models']) * (inner + 1)
        else:
            selection_tests += max(per_model.values(), default=0) * (inner + 1)
    max_selection_tests = config['resources'].get('max_feature_selection_tests', 0)
    if selection_tests > max_selection_tests:
        raise ValueError(
            f'Experiment requests up to {selection_tests} feature-selection association tests, '
            f'above max_feature_selection_tests={max_selection_tests}')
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
                         feature_selection_enabled=bool(selection_specs),
                         feature_selection_candidates=len(selection_specs),
                         feature_selection_association_tests=selection_tests,
                         max_feature_selection_tests=max_selection_tests,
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
        self.selection_limit = plan.get('max_feature_selection_tests', 0)
        self.selection_tests = 0

    def check(self):
        if self.max_seconds is not None and time.monotonic() - self.started >= self.max_seconds:
            raise TimeoutError('Training exceeded configured max_seconds between fits')

    def fit(self, rows, labels, settings):
        if settings.get('natural_history_features') is not None:
            from laia_flights.models.predictor import MatchedHistoryPredictor
            from laia_flights.training.compact_data import _base_history_feature_config

            fields = MatchedHistoryPredictor.HISTORY_FIELDS
            eligible = []
            base_rows = []
            for index, row in enumerate(rows):
                present = [field in row for field in fields]
                if any(present) and not all(present):
                    raise ValueError('History probabilities must be complete or absent')
                base_rows.append({key: value for key, value in row.items() if key not in fields})
                if all(present):
                    eligible.append(index)
            base_settings = deepcopy(settings)
            base_settings['configuration'] = _base_history_feature_config(settings['configuration'])
            base_predictor = self._fit_single(base_rows, labels, base_settings)

            history_rows = [rows[index] for index in eligible]
            history_labels = [labels[index] for index in eligible]
            history_predictor = None
            classes = set(settings['configuration']['classes'])
            if history_rows and set(history_labels) == classes:
                history_predictor = self._fit_single(history_rows, history_labels, settings)
                status = 'trained'
            elif history_rows:
                status = 'insufficient_class_coverage'
            else:
                status = 'no_eligible_rows'
            predictor = MatchedHistoryPredictor(
                settings['configuration'], base_predictor, history_predictor)
            predictor.history_training_n = len(history_rows)
            predictor.history_model_status = status
            predictor.history_training_class_counts = dict(Counter(history_labels))
            return predictor
        return self._fit_single(rows, labels, settings)

    def _fit_single(self, rows, labels, settings):
        self.check()
        if self.fits >= self.limit:
            raise TimeoutError('Training exhausted configured max_fits')
        self.fits += 1
        journal = current_journal()
        if journal is not None:
            journal.counts['classifier_fits_started'] += 1
        def retry():
            self.check()
            if self.fits >= self.limit:
                raise TimeoutError('No fit budget remains for CPU fallback')
            self.fits += 1
            if journal is not None:
                journal.counts['classifier_fits_started'] += 1
        from laia_flights.training.execution import retry_guard
        with retry_guard(retry), warnings.catch_warnings():
            warnings.simplefilter('error', UserWarning)
            predictor = fit_research(rows, labels, settings)
        self.check()
        return predictor

    def score_selection(self, amount):
        self.check()
        if self.selection_tests + amount > self.selection_limit:
            raise TimeoutError('Training exhausted configured max_feature_selection_tests')
        self.selection_tests += amount
        self.check()


FIT_ERRORS = (ValueError, np.linalg.LinAlgError, UserWarning)


def subset(rows, labels, indices):
    return [rows[i] for i in indices], [labels[i] for i in indices]


def mean_scores(values):
    return {key: float(np.mean([value[key] for value in values])) for key in values[0]}


def _feature_selection_candidate_key(trial):
    scores = trial['scores']
    return (-scores['macro_f1'], -scores['delay_precision'],
            -scores['severe_recall'], trial['selected_k'], trial['candidate_id'])


def _selected_source_spec(spec, selected_sources):
    selected_sources = list(selected_sources)
    selected = deepcopy(spec)
    configuration = selected['configuration']
    profile = configuration['profiles'][configuration['active_profile']]
    configuration['profiles'][configuration['active_profile']] = [
        feature for feature in profile if feature['source'] in set(selected_sources)]
    if not configuration['profiles'][configuration['active_profile']]:
        raise ValueError('Feature selection produced an empty feature profile')
    validate_config(configuration)
    selected['feature_selection'] = deepcopy(spec['feature_selection'])
    selected['feature_selection'].update(
        selected_sources=selected_sources, selected_k=len(selected_sources),
        selected_config_sha256=fingerprint(configuration),
        source_config_sha256=fingerprint(spec['configuration']))
    return selected


def _score_selection_sources(rows, labels, spec, budget):
    policy = spec['feature_selection']['policy']
    budget.score_selection(component_test_count(spec['configuration']) * policy['n_blocks'])
    return score_sources(rows, labels, spec['configuration'], policy)


def tune_feature_selection(rows, labels, spec, inner_folds, budget):
    """Search top-1..8 sources jointly with all model settings on inner trains."""
    folds = chronological_folds(rows, labels, spec['configuration']['classes'], inner_folds)
    contexts, source_scores = [], []
    for number, (train, valid) in enumerate(folds, 1):
        train_rows, train_labels = subset(rows, labels, train)
        valid_rows, valid_labels = subset(rows, labels, valid)
        scores = _score_selection_sources(train_rows, train_labels, spec, budget)
        context = dict(fold=number, train=train_rows, train_labels=train_labels,
                       valid=valid_rows, valid_labels=valid_labels)
        contexts.append(context)
        source_scores.append(dict(
            fold=number, train_n=len(train), validation_n=len(valid),
            train_start=min(row['FL_DATE'] for row in train_rows),
            train_end=max(row['FL_DATE'] for row in train_rows),
            validation_start=min(row['FL_DATE'] for row in valid_rows),
            validation_end=max(row['FL_DATE'] for row in valid_rows),
            scores=scores,
        ))

    parameter_grid = list(model_parameter_grid(spec['model']))
    candidates = []
    for selected_k in range(1, 9):
        for parameters in parameter_grid:
            candidate_id = f'k={selected_k};parameters={json.dumps(parameters, sort_keys=True)}'
            trial = dict(index=len(candidates), candidate_id=candidate_id, selected_k=selected_k,
                         parameters=parameters, folds=[], status='evaluated')
            try:
                for context, source_report in zip(contexts, source_scores):
                    selected_sources = source_report['scores']['ranked_sources'][:selected_k]
                    candidate_spec = _selected_source_spec(spec, selected_sources)
                    candidate_spec['model']['parameters'] = parameters
                    predictor = budget.fit(
                        context['train'], context['train_labels'], candidate_spec)
                    metrics = evaluate(
                        predictor, context['valid'], context['valid_labels'])
                    scores = metric_scores(metrics)
                    del predictor
                    trial['folds'].append(dict(
                        fold=context['fold'], train_n=len(context['train']),
                        validation_n=len(context['valid']),
                        selected_sources=selected_sources, scores=scores))
                trial['scores'] = mean_scores([fold['scores'] for fold in trial['folds']])
            except FIT_ERRORS as error:
                trial.update(status='failed', reason=f'{type(error).__name__}: {error}')
                print(
                    f"FAILED feature-selection {spec['name']} {candidate_id}: {trial['reason']}",
                    file=sys.stderr)
            candidates.append(trial)

    completed = [trial for trial in candidates if trial['status'] == 'evaluated'
                 and len(trial['folds']) == len(folds)]
    curve = {}
    for selected_k in range(1, 9):
        size_candidates = [trial for trial in completed if trial['selected_k'] == selected_k]
        best_size = min(size_candidates, key=_feature_selection_candidate_key) \
            if size_candidates else None
        curve[str(selected_k)] = dict(
            candidate_count=sum(trial['selected_k'] == selected_k for trial in candidates),
            completed_count=len(size_candidates),
            best_macro_f1=best_size['scores']['macro_f1'] if best_size else None,
            best_candidate_id=best_size['candidate_id'] if best_size else None,
        )
    trace = dict(
        enabled=True, metric='macro_f1', inner_folds=inner_folds,
        feature_count_range=[1, 8], source_scores=source_scores,
        feature_count_curve=curve, candidates=candidates)
    if not completed:
        return None, dict(trace, status='failed',
                          reason='No complete inner feature-count/hyperparameter candidate')
    best = min(completed, key=_feature_selection_candidate_key)
    return deepcopy(best['parameters']), dict(
        trace, status='selected', selected_index=best['index'],
        selected_candidate_id=best['candidate_id'], selected_parameters=best['parameters'],
        selected_k=best['selected_k'],
        selected_sources_by_inner_fold=[
            dict(fold=fold['fold'], sources=fold['selected_sources'])
            for fold in best['folds']])


def tune_parameters(rows, labels, spec, inner_folds, budget):
    """Tune on supplied training population only; retain every unsuccessful grid."""
    if spec.get('feature_selection'):
        return tune_feature_selection(rows, labels, spec, inner_folds, budget)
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


def evaluate_procedure(rows, labels, spec, validation, budget, *, folds_override=None):
    """Evaluate every fold, reusing only verified checkpointed task results."""
    reports = []
    journal = current_journal()
    folds = (folds_override if folds_override is not None else chronological_folds(
        rows, labels, spec['configuration']['classes'], validation['folds'],
        allow_single=spec.get('search_protocol') == 'staged'))
    for number, (train, valid) in enumerate(folds, 1):
        def operation():
            return _evaluate_fold(rows, labels, spec, validation, budget, number, train, valid)
        if journal is None:
            outcome = operation()
        else:
            payload = journal.fold_payload(spec, number, train, valid)
            outcome = journal.task('fold', payload, operation,
                verify=lambda result: result.get('status') in {'evaluated', 'failed'} and
                result.get('report', {}).get('fold') == number)
        reports.append(outcome['report'])
        if outcome['status'] != 'evaluated':
            return dict(status='failed', reason=outcome['reason'], folds=reports)
    scores = mean_scores([report['scores'] for report in reports])
    return dict(status='evaluated', folds=reports, scores=scores,
                fold_std={key: float(np.std([report['scores'][key] for report in reports])) for key in scores})


def _evaluate_fold(rows, labels, spec, validation, budget, number, train, valid):
    train_rows, train_labels = subset(rows, labels, train)
    valid_rows, valid_labels = subset(rows, labels, valid)
    parameters, search = tune_parameters(train_rows, train_labels, spec, validation['inner_folds'], budget)
    report = dict(fold=number, train_n=len(train), validation_n=len(valid),
        train_start=min(row['FL_DATE'] for row in train_rows),
        train_end=max(row['FL_DATE'] for row in train_rows),
        validation_start=min(row['FL_DATE'] for row in valid_rows),
        validation_end=max(row['FL_DATE'] for row in valid_rows), search=search)
    if parameters is None:
        return dict(status='failed', reason=search['reason'], report=report)
    candidate_spec = deepcopy(spec)
    if spec.get('feature_selection'):
        selected_k = search['selected_k']
        source_scores = _score_selection_sources(train_rows, train_labels, spec, budget)
        selected_sources = source_scores['ranked_sources'][:selected_k]
        candidate_spec = _selected_source_spec(spec, selected_sources)
        report['feature_selection'] = dict(
            selected_k=selected_k, selected_sources=selected_sources,
            source_scores=source_scores,
            policy_path=spec['feature_selection']['policy_path'],
            policy_sha256=spec['feature_selection']['policy_sha256'],
            source_config_sha256=fingerprint(spec['configuration']),
            selected_config_sha256=fingerprint(candidate_spec['configuration']),
        )
    candidate_spec['model']['parameters'] = parameters
    try:
        predictor = budget.fit(train_rows, train_labels, candidate_spec)
        metrics = evaluate(predictor, valid_rows, valid_labels)
        from laia_flights.training.execution import current_execution
        if current_execution() is not None:
            report['execution'] = getattr(predictor.estimator.steps[-1][1], 'execution_',
                                          dict(device='cpu', fit_attempts=1))
        report.update(parameters=parameters, metrics=metrics, scores=metric_scores(metrics))
        from laia_flights.models.predictor import MatchedHistoryPredictor
        if isinstance(predictor, MatchedHistoryPredictor):
            report['matched_history'] = dict(
                base_training_n=len(train_rows),
                history_training_n=predictor.history_training_n,
                history_training_class_counts=predictor.history_training_class_counts,
                history_model_status=predictor.history_model_status,
            )
        if spec.get('search_protocol') == 'compact':
            from collections import Counter
            report.update(imbalance_policy=spec['imbalance_policy'],
                          train_class_counts=dict(Counter(train_labels)))
        if spec.get('diagnostics') != 'compact':
            report.update(subgroups={field: subgroup_reports(predictor, valid_rows, valid_labels, field)
                       for field in ('OP_UNIQUE_CARRIER', 'ORIGIN')},
            gaussian_diagnostics=gaussian_diagnostics(
                train_rows, train_labels, candidate_spec['configuration'],
                predictor=predictor))
        del predictor
    except FIT_ERRORS as error:
        return dict(status='failed', reason=f'{type(error).__name__}: {error}', report=report)
    return dict(status='evaluated', report=report)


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
        if spec.get('feature_selection'):
            selected_k = search['selected_k']
            source_scores = _score_selection_sources(rows, labels, spec, budget)
            selected_sources = source_scores['ranked_sources'][:selected_k]
            final_spec = _selected_source_spec(spec, selected_sources)
            report['feature_selection'] = dict(
                selected_k=selected_k, selected_sources=selected_sources,
                source_scores=source_scores, inner_search=search,
                policy_path=spec['feature_selection']['policy_path'],
                policy_sha256=spec['feature_selection']['policy_sha256'],
                policy=spec['feature_selection']['policy'],
                provenance=spec['feature_selection']['provenance'],
                source_config_sha256=fingerprint(spec['configuration']),
                selected_config_sha256=fingerprint(final_spec['configuration']),
            )
        final_spec['model']['parameters'] = parameters
        final_spec['classifier_seed'] = final_seed
        predictor = budget.fit(rows, labels, final_spec)
        joblib.dump(predictor, directory / 'predictor.joblib')
        write_json(directory / 'feature_config.json', predictor.config)
        from laia_flights.training.execution import current_execution
        if current_execution() is not None:
            report['execution'] = getattr(predictor.estimator.steps[-1][1], 'execution_',
                                          dict(device='cpu', fit_attempts=1))
        report.update(status='refitted', settings=final_spec, configuration=predictor.config,
            config_sha256=predictor.config_hash,
            hyperparameters=predictor.estimator.steps[-1][1].get_params(deep=False),
            final_parameters=parameters, predictor_sha256=sha256(directory / 'predictor.joblib'))
        from laia_flights.models.predictor import MatchedHistoryPredictor
        if isinstance(predictor, MatchedHistoryPredictor):
            report['matched_history'] = dict(
                base_training_n=len(rows),
                history_training_n=predictor.history_training_n,
                history_training_class_counts=predictor.history_training_class_counts,
                history_model_status=predictor.history_model_status,
            )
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


def feature_selection_summary(reports):
    """Aggregate outer-fold source/frequency/feature-count evidence for tracking."""
    procedures = defaultdict(lambda: dict(
        outer_observations=0, selected_source_counts=Counter(),
        selected_k_counts=Counter(), inner_winner_source_counts=Counter(),
        inner_selected_k_counts=Counter(), source_scores=defaultdict(list),
        feature_count_curves=defaultdict(list)))
    policy = None
    for report in reports:
        settings = report.get('settings', {})
        selection = settings.get('feature_selection')
        if not selection:
            continue
        policy = dict(
            policy_path=selection['policy_path'],
            policy_sha256=selection['policy_sha256'],
            policy=selection['policy'], provenance=selection['provenance'])
        procedure = procedures[report['name']]
        for fold in report.get('folds', []):
            outer_selection = fold.get('feature_selection')
            if outer_selection:
                procedure['outer_observations'] += 1
                procedure['selected_k_counts'][outer_selection['selected_k']] += 1
                procedure['selected_source_counts'].update(outer_selection['selected_sources'])
                for source in outer_selection['source_scores']['sources']:
                    procedure['source_scores'][source['source']].append({
                        key: source[key] for key in
                        ('mean_points', 'sample_sd_points', 'stability_points', 'total_score')
                    })
            search = fold.get('search', {})
            if search.get('enabled'):
                for chosen in search.get('selected_sources_by_inner_fold', []):
                    procedure['inner_winner_source_counts'].update(chosen['sources'])
                if search.get('selected_k') is not None:
                    procedure['inner_selected_k_counts'][search['selected_k']] += 1
                for count, values in search.get('feature_count_curve', {}).items():
                    if values.get('best_macro_f1') is not None:
                        procedure['feature_count_curves'][count].append(values['best_macro_f1'])
    if not procedures:
        return None
    output = {}
    for name, result in sorted(procedures.items()):
        observations = result['outer_observations']
        output[name] = dict(
            outer_observations=observations,
            selected_k_counts=dict(sorted(result['selected_k_counts'].items())),
            selected_source_counts=dict(sorted(result['selected_source_counts'].items())),
            selected_source_frequency={
                source: count / observations
                for source, count in sorted(result['selected_source_counts'].items())
            } if observations else {},
            inner_selected_k_counts=dict(sorted(result['inner_selected_k_counts'].items())),
            inner_winner_source_counts=dict(sorted(result['inner_winner_source_counts'].items())),
            source_score_means={
                source: {
                    key: float(np.mean([item[key] for item in values]))
                    for key in ('mean_points', 'sample_sd_points', 'stability_points', 'total_score')
                }
                for source, values in sorted(result['source_scores'].items())
            },
            feature_count_curve={
                count: dict(mean_macro_f1=float(np.mean(values)), observations=len(values))
                for count, values in sorted(result['feature_count_curves'].items(),
                                            key=lambda item: int(item[0]))
            },
        )
    return dict(version=1, policy=policy, procedures=output)


def run_training(paths, output, config, feature_config, *, source=None, tracker=None, model_name=None):
    """Run with an isolated bounded cache, when explicitly configured."""
    config = validate_experiment_config(config)
    cache = cache_from_resources(config['resources'])
    with training_cache(cache):
        summary = _run_training(paths, output, config, feature_config,
                                source=source, tracker=tracker, model_name=model_name)
        if cache is not None:
            summary['cache'] = cache.statistics()
            write_json(Path(output) / 'cache.json', summary['cache'])
            write_json(Path(output) / 'summary.json', summary)
        return summary


def _run_training(paths, output, config, feature_config, *, source=None, tracker=None, model_name=None):
    """Evaluate procedures; optionally compare family finalists before registering."""
    config = validate_experiment_config(config)
    if config['validation'].get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}:
        raise ValueError('Joint search uses local_finalists.export_finalists or the run_experiments CLI')
    settings, plan = experiment_plan(config, feature_config)
    output = Path(output)
    if output.exists():
        raise ValueError('Use a new output directory; existing evidence is never overwritten')
    if tracker is not None and (not model_name or not config['export_models']):
        raise ValueError('Tracking requires a model_name and export_models=true')
    paths = list(paths)
    root = Path(__file__).resolve().parents[2]
    selection_settings = next((spec['feature_selection'] for spec in settings
                               if spec.get('feature_selection')), None)
    experiment_sha = (fingerprint(config) if selection_settings is None else fingerprint(dict(
        config=config, feature_selection_policy_sha256=selection_settings['policy_sha256'])))
    input_hashes = {str(path): sha256(path) for path in paths}
    if selection_settings:
        input_hashes[selection_settings['policy_path']] = selection_settings['policy_sha256']
    lineage = dict(source or {}, experiment_config=config, experiment_sha256=experiment_sha,
        base_config_sha256=fingerprint(feature_config), plan=plan, test_evaluated=False,
        input_sha256=input_hashes,
        dependency_sha256={name: sha256(root / name) for name in
                           ('requirements.txt', 'requirements-experiments.txt', 'requirements-tracking.txt')},
        experiment_schema_sha256=sha256(root / 'configs/training/schema.json'),
        feature_selection_artifact_schema_sha256=sha256(root / 'configs/feature_selection_artifact.schema.json')
        if selection_settings else None,
        source_file_sha256={str(path.relative_to(root)): sha256(path)
                            for path in sorted((root / 'laia_flights').rglob('*.py'))})
    if selection_settings:
        lineage['feature_selection_policy'] = selection_settings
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
                    plan=plan, fits_executed=budget.fits,
                    feature_selection_tests_executed=budget.selection_tests,
                    selected=None, models_published=False, test_evaluated=False))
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
    selection_evidence = feature_selection_summary(reports)
    if selection_evidence is not None:
        write_json(output / 'feature-selection-summary.json', selection_evidence)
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
                   feature_selection=selection_evidence,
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
            summary.update(
                status='refit_failed', selected=None, refit_error=reason,
                fits_executed=budget.fits,
                feature_selection_tests_executed=budget.selection_tests)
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
                                   q4_error=f'{type(error).__name__}: {error}',
                                   fits_executed=budget.fits,
                                   feature_selection_tests_executed=budget.selection_tests)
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
    summary['feature_selection_tests_executed'] = budget.selection_tests
    write_json(output / 'summary.json', summary)
    return summary
