"""Select feature recipes on 2022 folds and validate frozen pipelines across seeds."""
from pathlib import Path
from contextlib import nullcontext
from tempfile import TemporaryDirectory
import shutil

import joblib
from laia_flights.cache import cache_from_resources, training_cache
from laia_flights.checkpoint import TrainingJournal, atomic_json, digest, journal_context, run_identity

from laia_flights.training.execution import execution_context, execution_plan, fallback_multiplier, resolve_devices
from laia_flights.data import development_sample
from laia_flights.features import fingerprint, with_profile
from laia_flights.training import FitBudget, evaluate_procedure, mean_scores, refit_procedure, sha256, write_json
from laia_flights.training.configuration import configurations, model_parameter_grid, validate_experiment_config
from laia_flights.training.evaluation import evaluate, metric_scores
from scripts.training.train_flights import source_state
from scripts.training.seed_policy import BEST_VALIDATION, RULE, policy, selection_record, validation_std


def ranking(scores, name):
    return (-scores['macro_f1'], -scores['delay_precision'], -scores['severe_recall'], name)


def local_plan(experiment, features):
    """Validate a frozen training export and count its maximum number of fits."""
    expected_splits = {
        'train': {'start': '2022-01-01', 'end': '2023-01-01'},
        'validation': {'start': '2023-01-01', 'end': '2023-10-01'},
        'test': {'start': '2023-10-01', 'end': '2024-01-01'},
    }
    if features['splits'] != expected_splits:
        raise ValueError('Notebook releases require the reviewed train/validation/Q4 boundaries')
    config = validate_experiment_config(experiment)
    validation = config['validation']
    seeds = validation['seeds']
    if (validation['period'] != '2022_only' or len(seeds) < 2 or len(set(seeds)) != len(seeds)
            or 'q4_comparison' in config['selection'] or not config['export_models']):
        raise ValueError('Local export requires 2022_only, at least two distinct seeds for sample SD, export and no Q4 comparison')
    if not (validation.get('search_protocol') == 'compact' or config['features'].get('source_sets') or config['features'].get('derived_ablation')):
        raise ValueError('Declare features.source_sets or exhaustive features.derived_ablation')
    if validation.get('search_protocol') in {'staged', 'compact'}:
        if validation['search_protocol'] == 'compact':
            from laia_flights.training.compact import plan
        else:
            from laia_flights.training.staged import plan
        return config, [], plan(config, features)['total_fits_upper_bound']
    specs = list(configurations(config, features))
    resources = config['resources']
    n_seeds = len(validation['seeds'])
    if len(specs) * n_seeds > resources['max_runs']:
        raise ValueError('Recipe and seed count exceeds max_runs')
    fits = 0
    refit_cost = {}
    for spec in specs:
        cost = 1
        if spec['model']['search']['enabled']:
            cost += validation['inner_folds'] * len(model_parameter_grid(spec['model']))
        cost *= fallback_multiplier(resources, spec['model']['name'])
        fits += n_seeds * validation['folds'] * cost
        family = spec['model']['name']
        refit_cost[family] = max(refit_cost.get(family, 0), cost)
    fits += n_seeds * sum(refit_cost.values())
    if fits > resources.get('max_fits', 0):
        raise ValueError(f'Local experiment requires up to {fits} fits; check max_fits')
    estimate = resources.get('estimated_seconds_per_fit')
    if estimate is not None and fits * estimate > resources.get('max_seconds', float('inf')):
        raise ValueError('Estimated workload exceeds configured max_seconds')
    return config, specs, fits


def export_finalists(paths, output, experiment, features, *, resume=False, data_provenance=None,
                     history_timezones=None, history_store_path=None, paired_baseline_path=None):
    config, settings, _ = local_plan(experiment, features)
    natural = config.get('compact_search', {}).get('natural_history_features')
    if history_store_path is not None and natural is None:
        raise ValueError('A history store requires compact natural_history_features')
    if paired_baseline_path is not None and natural is None:
        raise ValueError('A paired baseline requires natural_history_features')
    if natural is not None and paired_baseline_path is None:
        raise ValueError('Natural-history research export requires a validated paired baseline bundle')
    if paired_baseline_path is not None:
        from scripts.training.finalist_contract import load_paired_baseline
        from laia_flights.training.compact_data import paired_protocol
        baseline_manifest, baseline_population = load_paired_baseline(paired_baseline_path, features)
        if paired_protocol(local_plan(baseline_manifest['experiment'], features)[0]) != paired_protocol(config):
            raise ValueError('Paired baseline experiment protocol mismatch')
    checkpoint = config['resources'].get('checkpoint', {}).get('enabled', False)
    if resume and not checkpoint:
        raise ValueError('Resume requires resources.checkpoint.enabled and joint search')
    if data_provenance is not None and not checkpoint:
        raise ValueError('DVC inputs require checkpointing to bind data provenance to the run')
    paths = list(paths)
    plan = execution_plan(config['resources'])
    with execution_context(plan, {}):
        devices = resolve_devices(config['models'], plan)
    identity = run_identity(paths, experiment, features, data_provenance=data_provenance,
                            history_timezones=history_timezones,
                            history_store_path=history_store_path,
                            paired_baseline_path=paired_baseline_path) if checkpoint else None
    if identity is not None and plan is not None:
        # Admission can shrink with current available memory without changing fit semantics.
        identity['execution'] = dict(devices={key: value['device'] for key, value in devices.items()},
                                     threads=plan['threads_per_worker'])
    if paired_baseline_path is not None:
        from laia_flights.training.compact_data import paired_provenance
        if baseline_population['provenance_sha256'] != digest(paired_provenance(identity)):
            raise ValueError('Paired baseline source/runtime provenance mismatch')
    journal_manager = (TrainingJournal(output, identity, resume=resume)
                       if checkpoint else nullcontext(None))
    cache = cache_from_resources(config['resources'])
    with journal_manager as journal, journal_context(journal), training_cache(cache), execution_context(plan, devices):
        manifest = _export_finalists(paths, output, experiment, features, config, settings, journal, plan, devices,
                                     data_provenance=data_provenance, history_timezones=history_timezones,
                                     history_store_path=history_store_path, paired_baseline_path=paired_baseline_path)
        writer = atomic_json if journal is not None else write_json
        if cache is not None:
            writer(Path(output) / 'cache.json', cache.statistics())
        if journal is not None:
            from scripts.training.finalist_contract import validate_bundle
            validate_bundle(manifest, Path(output) / 'blobs', experiment, features)
            if policy(experiment) == BEST_VALIDATION and natural is None:
                from scripts.training.vm_bundle import publish_vm_bundle
                relative = publish_vm_bundle(manifest, Path(output), experiment, features)
                manifest['vm_bundle_path'] = relative
                atomic_json(Path(output) / 'manifest.json', manifest)
            journal.complete = True
        return manifest


def _export_finalists(paths, output, experiment, features, config, settings, journal, plan, devices,
                      *, data_provenance=None, history_timezones=None, history_store_path=None,
                      paired_baseline_path=None):
    validation = config['validation']
    seeds = validation['seeds']
    output = Path(output)
    if journal is None:
        output.mkdir(parents=True, exist_ok=False)
    blobs = output / 'blobs'
    blobs.mkdir(exist_ok=journal is not None)
    writer = atomic_json if journal is not None else write_json
    budget = FitBudget(config['resources'], config['resources'])
    populations = {}
    reports = {spec['name']: [] for spec in settings}
    execution_reports = []
    if validation.get('search_protocol') == 'compact':
        from laia_flights.training.compact import select
        from laia_flights.training.compact_data import sample_training
        sampling = config['compact_search']
        temporal_study = config.get('temporal_study')
        natural = sampling.get('natural_history_features')
        options = None
        if natural is not None:
            if history_timezones is None:
                raise ValueError('Natural-history export requires an explicit pinned AirportTimezones mapping')
            if history_timezones.sha256 != natural['airport_source_sha256']:
                raise ValueError('Natural-history airport source does not match experiment configuration')
            options = {key: natural[key] for key in ('sigma_time', 'sigma_duration', 'm')}
        sampled = sample_training(
            paths, with_profile(features, 'cyclical_with_arrival'), sampling,
            learning_curve_sizes=(temporal_study['learning_curve_sizes'] if temporal_study else None),
            history_timezones=history_timezones,
            natural_history_features=options,
            history_store_path=history_store_path,
            rolling_holdout_history=sampling.get('rolling_holdout_history', False),
        )
        settings, reports, selection = select(sampled, config, features, journal, budget, plan, devices)
        execution_reports = selection['execution']
        semantic = {key: value for key, value in selection.items() if key not in {'timings', 'execution'}}
        evidence = journal.task('selection_evidence', dict(selection=digest(semantic)), lambda: selection,
            verify=lambda value: {key: item for key, item in value.items() if key not in {'timings', 'execution'}} == semantic)
        writer(output / 'selection.json', evidence)
        validation_options = dict(retain_flight_identity=True) if history_timezones is not None else {}
        held_out, validation_counts = development_sample(paths, with_profile(features, 'cyclical_with_arrival'),
            max_per_split=validation['max_per_split'], seed=sampling['sampling_seed'],
            included_splits=('validation',), reject_test_rows=True, **validation_options)
        valid = held_out['validation']
        if {item['label'] for item in valid} != set(features['classes']):
            raise ValueError('Held-out validation must contain all classes')
        if history_timezones is not None:
            from laia_flights.training.compact_data import validation_population_evidence
            writer(output / 'validation_population.json', validation_population_evidence(valid))
        if natural is not None:
            from laia_flights.training.compact_data import attach_validation_history
            valid, validation_history = attach_validation_history(
                valid, paths, with_profile(features, 'cyclical_with_arrival'), history_timezones,
                sigma_time=natural['sigma_time'], sigma_duration=natural['sigma_duration'],
                m=natural['m'])
            writer(output / 'validation_history.json', validation_history)
        if history_timezones is not None:
            from laia_flights.training.compact_data import paired_population_evidence
            paired = paired_population_evidence(sampled, valid, config, run_provenance=journal.identity,
                                                 selected_specs=settings)
            writer(output / 'paired_population.json', paired)
            writer(output / 'pairing_provenance.json', journal.identity)
            if natural is not None:
                from scripts.training.finalist_contract import load_paired_baseline
                from scripts.training.vm_bundle import _copy
                from laia_flights.training.compact_data import verify_paired_populations
                if paired_baseline_path is None:
                    raise ValueError('History finalist validation requires a paired baseline bundle')
                _, baseline = load_paired_baseline(paired_baseline_path, features)
                verification = verify_paired_populations(baseline, paired)
                for source, target in (('manifest.json', 'baseline_manifest.json'),
                                       ('paired_population.json', 'baseline_population.json')):
                    _copy(Path(paired_baseline_path) / source, output / target,
                          journal.identity['paired_baseline'][source])
                writer(output / 'pairing_verification.json', verification)
        for spec in settings:
            items = sampled['final']['balanced' if spec['imbalance_policy'] == 'class_balanced' else 'natural']
            rows, labels = unpack(items)
            for seed in seeds:
                populations[(spec['model']['name'], seed)] = rows, labels, valid, dict(sampled['counts'],
                    validation_sample=validation_counts, imbalance_policy=spec['imbalance_policy'])
    elif validation.get('search_protocol') == 'staged':
        from laia_flights.training.staged import select
        samples, counts = development_sample(paths, with_profile(features, 'cyclical_with_arrival'),
            max_per_split=validation['max_per_split'], seed=config['staged_search']['sampling_seed'],
            included_splits=('train',), reject_test_rows=True)
        if not counts.get('withheld_validation_rows'):
            raise ValueError('Staged export requires validation-period input dates; outcomes remain withheld')
        rows, labels = unpack(samples['train'])
        settings, reports, selection = select(rows, labels, config, features, journal, budget, plan, devices)
        # Freeze the 2022 choice before even sampling held-out validation labels.
        execution_reports = selection['execution']
        semantic = {key: value for key, value in selection.items() if key not in {'timings', 'execution'}}
        evidence = journal.task('selection_evidence', dict(selection=digest(semantic)), lambda: selection,
            verify=lambda value: {key: item for key, item in value.items() if key not in {'timings', 'execution'}} == semantic)
        writer(output / 'selection.json', evidence)
        held_out, validation_counts = development_sample(paths, with_profile(features, 'cyclical_with_arrival'),
            max_per_split=validation['max_per_split'], seed=config['staged_search']['sampling_seed'],
            included_splits=('validation',), reject_test_rows=True)
        valid = held_out['validation']
        if set(labels) != set(features['classes']) or {item['label'] for item in valid} != set(features['classes']):
            raise ValueError('Training and held-out validation must contain all classes')
        for seed in seeds:
            populations[seed] = rows, labels, valid, dict(counts, validation_sample=validation_counts)
            journal.population(seed, rows, labels, valid, populations[seed][3], scope='staged:final')
    else:
        for seed in seeds:
            samples, counts = development_sample(paths, with_profile(features, 'cyclical_with_arrival'),
                max_per_split=validation['max_per_split'], seed=seed, reject_test_rows=True)
            for items in samples.values():
                if {item['label'] for item in items} != set(features['classes']):
                    raise ValueError('Training and validation must contain every class for every seed')
            rows, labels = unpack(samples['train'])
            populations[seed] = rows, labels, samples['validation'], counts
            if journal is not None:
                journal.population(seed, rows, labels, samples['validation'], counts)
            if plan is not None:
                from laia_flights.training.parallel import evaluate_seed
                seed_reports, execution_report = evaluate_seed(rows, labels, settings, seed, validation,
                    config['resources'], plan, devices, journal, budget)
                execution_reports.append(dict(seed=seed, **execution_report))
                for name, result in seed_reports.items():
                    reports[name].append(dict(seed=seed, **result))
            else:
                for spec in settings:
                    seeded = dict(spec, classifier_seed=seed)
                    result = evaluate_procedure(rows, labels, seeded, validation, budget)
                    reports[spec['name']].append(dict(seed=seed, **result))
    if plan is not None:
        writer(output / 'execution.json', dict(plan=plan, devices=devices, seeds=execution_reports,
            gpu_fit_slots=1, cache_scope='process-local; new pool per seed',
            memory_limit_kind='admission reservations, not a hard RSS/VRAM cap'))
    writer(output / 'training.json', reports)
    if config.get('temporal_study') is not None:
        finalists, learning_curve = _export_learning_curve(
            output, blobs, config, features, settings, reports, sampled, valid, validation_counts,
            journal, budget, writer)
        writer(output / 'learning_curve.json', learning_curve)
        writer(output / 'validation.json', finalists)
        commit, dirty = source_state()
        manifest = dict(version=3, feature_contract_sha256=fingerprint(features), splits=features['splits'],
            source_commit=commit, source_dirty=dirty, seeds=seeds, seed_policy=BEST_VALIDATION,
            artifact_scope='all_members', seed_selection_rule=RULE,
            validation_sampling_seed=sampling['sampling_seed'], experiment=experiment,
            validation_sha256=sha256(output / 'validation.json'),
            learning_curve_sha256=sha256(output / 'learning_curve.json'),
            selection_sha256=sha256(output / 'selection.json'),
            archives=[dict(name=Path(p).name, sha256=sha256(p)) for p in paths], finalists=finalists)
        if data_provenance is not None:
            manifest['data_provenance'] = data_provenance
        _bind_population_contract(manifest, output, config, history_timezones)
        if journal is not None:
            checked = run_identity(paths, experiment, features, data_provenance=data_provenance,
                                   history_timezones=history_timezones, history_store_path=history_store_path,
                                   paired_baseline_path=paired_baseline_path)
            if plan is not None:
                checked['execution'] = dict(devices={key: value['device'] for key, value in devices.items()},
                                            threads=plan['threads_per_worker'])
            if checked != journal.identity:
                raise ValueError('Run inputs or source/runtime identity changed during execution')
        writer(output / 'manifest.json', manifest)
        return manifest
    finalists = []
    for model in config['models']:
        family = model['name']
        eligible = []
        for spec in settings:
            trials = reports[spec['name']]
            if spec['model']['name'] == family and all(t['status'] == 'evaluated' for t in trials):
                scores = mean_scores([t['scores'] for t in trials])
                eligible.append((ranking(scores, spec['name']), spec, scores))
        if not eligible:
            raise ValueError(f'{family} has no complete cross-seed training result')
        _, best, training_scores = min(eligible, key=lambda entry: entry[0])
        members = []
        for seed in seeds:
            if validation.get('search_protocol') == 'compact':
                rows, labels, valid, counts = populations[(family, seed)]
                journal.population(seed, rows, labels, valid, counts, scope=f'compact:final:{family}')
            else:
                rows, labels, valid, counts = populations[seed]
            seeded_config = dict(config, validation=dict(validation, final_refit_seed=seed))
            def fit_final():
                staging = output / 'staging' if journal is not None else output
                with TemporaryDirectory(dir=staging) as tmp:
                    trial = Path(tmp) / 'trial'
                    report = refit_procedure(dict(best, classifier_seed=seed, final_refit_seed=seed),
                        dict(scores=training_scores, seed_std={}), trial, rows, labels, counts,
                        seeded_config, {}, [], budget)
                    if report['status'] != 'refitted':
                        raise ValueError(f"{family}, seed {seed}: {report['reason']}")
                    if (validation.get('search_protocol', 'nested') in {'joint', 'staged', 'compact'} and
                            report['final_parameters'] != best['model']['parameters']):
                        raise ValueError('Joint final refit changed the selected fixed parameters')
                    if journal is not None:
                        model_hash = journal.publish_model(trial / 'predictor.joblib')
                    else:
                        model_hash = sha256(trial / 'predictor.joblib')
                        shutil.copyfile(trial / 'predictor.joblib', blobs / model_hash)
                    member = dict(sha256=model_hash, configuration=report['configuration'],
                                  parameters=report['final_parameters'])
                    if 'execution' in report:
                        member['execution'] = report['execution']
                    return member

            if journal is None:
                fitted = fit_final()
            else:
                payload = dict(candidate=digest(best), seed=seed, population=journal.populations[seed])
                fitted = journal.task('refit', payload, fit_final, verify=lambda member:
                    journal.valid_model(member) and member.get('parameters') == best['model']['parameters'])

            def validate_final():
                if journal is not None and not journal.valid_model(fitted):
                    raise ValueError('Final model failed verification before deserialization')
                predictor = joblib.load(blobs / fitted['sha256'])
                metrics = evaluate(predictor, *unpack(valid))
                return (dict(scores=metric_scores(metrics), metrics=metrics) if validation.get('search_protocol') == 'compact'
                        else dict(scores=metric_scores(metrics)))

            if journal is None:
                result = validate_final()
            else:
                result = journal.task('validation', dict(model=fitted['sha256'], seed=seed,
                    population=journal.populations[seed]), validate_final,
                    verify=lambda value: isinstance(value.get('scores'), dict))
            member = dict(seed=seed, **fitted, scores=result['scores'])
            if validation.get('search_protocol') == 'compact':
                from collections import Counter
                member.update(validation_metrics=result['metrics'],
                              training_class_counts=dict(Counter(labels)), training_n=len(rows))
            members.append(member)
        scores = mean_scores([m['scores'] for m in members])
        if any(scores[key] < value for key, value in config['selection']['minimum'].items()):
            raise ValueError(f'{family} failed minimum local validation thresholds')
        finalist = dict(model=family, recipe=best['name'], scores=scores,
                        training_scores=training_scores, members=members)
        if policy(experiment) == BEST_VALIDATION:
            finalist['selected_member'] = selection_record(finalist)
            finalist['validation_std'] = validation_std(finalist)
        finalists.append(finalist)
    writer(output / 'validation.json', finalists)
    commit, dirty = source_state()
    manifest = dict(version=2, feature_contract_sha256=fingerprint(features), splits=features['splits'],
                    source_commit=commit, source_dirty=dirty, seeds=seeds, deployment_seed=seeds[0],
                    experiment=experiment, validation_sha256=sha256(output / 'validation.json'),
                    archives=[dict(name=Path(p).name, sha256=sha256(p)) for p in paths], finalists=finalists)
    if policy(experiment) == BEST_VALIDATION:
        manifest.update(version=3, seed_policy=BEST_VALIDATION, artifact_scope='all_members',
            seed_selection_rule=RULE, validation_sampling_seed=config.get('compact_search', config.get('staged_search', {})).get('sampling_seed', seeds[0]))
        del manifest['deployment_seed']
    if validation.get('search_protocol') in {'staged', 'compact'}:
        manifest['selection_sha256'] = sha256(output / 'selection.json')
    if data_provenance is not None:
        manifest['data_provenance'] = data_provenance
    _bind_population_contract(manifest, output, config, history_timezones)
    if journal is not None:
        checked = run_identity(paths, experiment, features, data_provenance=data_provenance,
                               history_timezones=history_timezones, history_store_path=history_store_path,
                               paired_baseline_path=paired_baseline_path)
        if plan is not None:
            checked['execution'] = dict(devices={key: value['device'] for key, value in devices.items()},
                                                  threads=plan['threads_per_worker'])
        if checked != journal.identity:
            raise ValueError('Run inputs or source/runtime identity changed during execution')
    writer(output / 'manifest.json', manifest)
    return manifest


def unpack(items):
    return [item['record'] for item in items], [item['label'] for item in items]


def _bind_population_contract(manifest, output, config, history_timezones):
    if history_timezones is not None:
        from scripts.training.finalist_contract import population_evidence_files
        natural = config.get('compact_search', {}).get('natural_history_features') is not None
        manifest['population_evidence'] = {name: sha256(output / name) for name in population_evidence_files(natural)}
        if natural:
            manifest['history_mode'] = 'offline_research'


def _export_learning_curve(output, blobs, config, features, settings, reports, sampled, valid,
                           validation_counts, journal, budget, writer):
    from collections import Counter
    from statistics import stdev
    from laia_flights.training.compact_data import evidence

    study = config['temporal_study']
    valid_rows, valid_labels = unpack(valid)
    if len(valid_rows) != study['validation_sample_size']:
        raise ValueError('Temporal learning-curve evaluation requires the configured natural sample size')
    validation_evidence = dict(**evidence(valid), population_sha256=digest([valid_rows, valid_labels]),
                               sampling=validation_counts)
    result_by_size = {str(size): {} for size in study['learning_curve_sizes']}
    finalists = []
    model_by_family = {spec['model']['name']: spec for spec in settings}
    for model in config['models']:
        family = model['name']
        winner = model_by_family[family]
        training_trials = reports[winner['name']]
        if not training_trials or training_trials[0]['status'] != 'evaluated':
            raise ValueError(f'{family} has no complete 2022-only selection result')
        training_scores = training_trials[0]['scores']
        members_by_size = {}
        for size in study['learning_curve_sizes']:
            size_key = str(size)
            population = sampled['learning_curve'][size_key]
            use_balanced = winner['imbalance_policy'] == 'class_balanced'
            items = population['balanced' if use_balanced else 'natural']
            rows, labels = unpack(items)
            training_evidence = evidence(items)
            training_population = dict(
                **training_evidence,
                requested_cap=size,
                population_policy='class_balanced' if use_balanced else 'natural',
                population_sha256=digest([rows, labels]),
                balanced_class_quota=population['balanced_class_quota'] if use_balanced else None)
            members = []
            for seed in study['learning_curve_seeds']:
                seeded = dict(winner, classifier_seed=seed, final_refit_seed=seed,
                    cache_identity=dict(learning_curve_size=size,
                                        training_population_sha256=training_population['population_sha256'],
                                        imbalance_policy=winner['imbalance_policy']))
                final_config = dict(config, validation=dict(config['validation'], final_refit_seed=seed))
                counts = dict(sampled['counts'], training_class_counts=dict(Counter(labels)),
                              training_n=len(rows), imbalance_policy=winner['imbalance_policy'],
                              validation_sample=validation_counts)
                export_model = size == study['export_size']
                diagnostic = output / 'diagnostics' / 'learning_curve' / 'models' / size_key
                artifact_path = None if export_model else diagnostic / f'{family}-seed-{seed}.joblib'
                expected_spec = dict(winner, classifier_seed=seed, final_refit_seed=seed)
                expected_configuration = dict(expected_spec['configuration'])
                expected_configuration['experiment'] = {
                    key: value for key, value in expected_spec.items() if key != 'configuration'}
                payload = dict(
                    candidate=digest(winner), family=family, encoding_recipe=winner['encoding_recipe'],
                    imbalance_policy=winner['imbalance_policy'], parameters=winner['model']['parameters'],
                    sample_size=size, requested_cap=size, seed=seed,
                    training_population_sha256=training_population['population_sha256'],
                    validation_population_sha256=validation_evidence['population_sha256'],
                    feature_contract_sha256=fingerprint(features), experiment_sha256=digest(config),
                    artifact_scope='export' if export_model else 'diagnostic')

                def fit_final():
                    output_staging = output / 'staging'
                    output_staging.mkdir(exist_ok=True)
                    with TemporaryDirectory(dir=output_staging) as tmp:
                        trial = Path(tmp) / 'trial'
                        report = refit_procedure(seeded, dict(scores=training_scores, seed_std={}),
                            trial, rows, labels, counts, final_config, {}, [], budget)
                        if report['status'] != 'refitted':
                            raise ValueError(f"{family}, {size}, seed {seed}: {report['reason']}")
                        if report['final_parameters'] != winner['model']['parameters']:
                            raise ValueError('Learning-curve refit changed frozen 2022 parameters')
                        if export_model:
                            model_hash = journal.publish_model(trial / 'predictor.joblib')
                            relative = f'blobs/{model_hash}'
                        else:
                            for parent in (output / 'diagnostics', output / 'diagnostics' / 'learning_curve',
                                           output / 'diagnostics' / 'learning_curve' / 'models', diagnostic):
                                if parent.is_symlink():
                                    raise ValueError('Learning-curve diagnostic paths cannot be symbolic links')
                            diagnostic.mkdir(parents=True, exist_ok=True)
                            with TemporaryDirectory(dir=diagnostic) as stage:
                                staged_model = Path(stage) / 'predictor.joblib'
                                shutil.copyfile(trial / 'predictor.joblib', staged_model)
                                model_hash = sha256(staged_model)
                                staged_model.replace(artifact_path)
                            relative = artifact_path.relative_to(output).as_posix()
                        return dict(sha256=model_hash, artifact_path=relative,
                                    configuration=report['configuration'],
                                    parameters=report['final_parameters'],
                                    execution=report.get('execution'))

                def valid_fit(value):
                    expected_path = (f"blobs/{value.get('sha256', '')}" if export_model else
                                     artifact_path.relative_to(output).as_posix())
                    return _verified_curve_fit(output, value, winner['model']['parameters'],
                                               expected_configuration, expected_path)

                if journal is None:
                    fitted = fit_final()
                else:
                    fitted = journal.task('learning_curve_refit', payload, fit_final, verify=valid_fit)
                if not valid_fit(fitted):
                    raise ValueError('Learning-curve fitted artifact failed checksum verification')

                def validate_final():
                    predictor = joblib.load(output / fitted['artifact_path'])
                    metrics = evaluate(predictor, valid_rows, valid_labels)
                    return dict(scores=metric_scores(metrics), metrics=metrics)

                validation_payload = dict(
                    refit=digest(fitted), sample_size=size, seed=seed,
                    training_population_sha256=training_population['population_sha256'],
                    validation_population_sha256=validation_evidence['population_sha256'],
                    feature_contract_sha256=fingerprint(features), experiment_sha256=digest(config))
                measured = (validate_final() if journal is None else
                    journal.task('learning_curve_validation', validation_payload, validate_final,
                        verify=lambda value: isinstance(value.get('scores'), dict) and
                        value.get('metrics', {}).get('support') == validation_evidence['class_counts']))
                member = dict(seed=seed, **fitted, scores=measured['scores'],
                              validation_metrics=measured['metrics'],
                              training_n=len(rows), training_class_counts=dict(Counter(labels)),
                              training_population=training_population)
                members.append(member)
                result_by_size[size_key].setdefault(family, []).append(member)
            scores = [member['scores'] for member in members]
            members_by_size[size_key] = dict(
                requested_cap=size, actual_training_n=[member['training_n'] for member in members],
                mean_scores=mean_scores(scores),
                seed_sd_scores={key: stdev(value[key] for value in scores) for key in scores[0]},
                uncertainty='classifier-seed variation on fixed training and validation rows',
                members=members)
        exported = members_by_size[str(study['export_size'])]['members']
        finalist = dict(model=family, recipe=winner['name'], scores=members_by_size[str(study['export_size'])]['mean_scores'],
                        training_scores=training_scores, members=[
                            {key: member[key] for key in ('seed', 'sha256', 'configuration', 'parameters', 'scores', 'validation_metrics',
                                                           'training_n', 'training_class_counts')}
                            for member in exported])
        finalist['selected_member'] = selection_record(finalist)
        finalist['validation_std'] = validation_std(finalist)
        enforce_export_minimum(finalist['scores'], study['export_size'], study['export_size'],
                               config['selection']['minimum'], family)
        finalists.append(finalist)
    learning_curve = dict(
        version=1, protocol='temporal_large_learning_curve',
        frozen_selection=dict(period='2022_only', held_out_validation_used=False,
                              export_size=study['export_size'], family_winners=[
                                  dict(model=spec['model']['name'], recipe=spec['name'],
                                       encoding_recipe=spec['encoding_recipe'],
                                       imbalance_policy=spec['imbalance_policy'],
                                       parameters=spec['model']['parameters']) for spec in settings]),
        size_caps=study['learning_curve_sizes'], seeds=study['learning_curve_seeds'],
        evaluation_population=validation_evidence,
        uncertainty=dict(classifier_randomness='sample SD across seeds; same row populations per family and size',
                         temporal_uncertainty='not estimated by the single shared January–September 2023 sample'),
        sizes=members_by_family_size(result_by_size, study['learning_curve_sizes']))
    return finalists, learning_curve


def members_by_family_size(results, sizes):
    from statistics import stdev

    summary = {}
    for size in sizes:
        groups = {}
        for family, members in results[str(size)].items():
            score_sets = [member['scores'] for member in members]
            groups[family] = dict(
                requested_cap=size, actual_training_n=[member['training_n'] for member in members],
                class_counts=[member['training_class_counts'] for member in members],
                mean_scores=mean_scores(score_sets),
                seed_sd_scores={key: stdev(value[key] for value in score_sets) for key in score_sets[0]},
                members=members)
        summary[str(size)] = groups
    return summary


def _verified_curve_fit(output, value, expected_parameters, expected_configuration, expected_path):
    model_hash = value.get('sha256', '')
    if (not isinstance(model_hash, str) or len(model_hash) != 64 or
            any(character not in '0123456789abcdef' for character in model_hash) or
            value.get('parameters') != expected_parameters or
            value.get('configuration') != expected_configuration or
            value.get('artifact_path') != expected_path):
        return False
    model_path = Path(output) / expected_path
    if any(parent.is_symlink() for parent in model_path.parents if parent != Path(output).parent):
        return False
    return (not model_path.is_symlink() and model_path.is_file() and sha256(model_path) == model_hash)


def enforce_export_minimum(scores, size, export_size, minimum, family):
    if size != export_size:
        return
    if any(scores[key] < threshold for key, threshold in minimum.items()):
        raise ValueError(f'{family} failed minimum local validation thresholds at the export size')
