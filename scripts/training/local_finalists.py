"""Select feature recipes on 2022 folds and validate frozen pipelines across seeds."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

import joblib

from laia_flights.data import development_sample
from laia_flights.features import fingerprint, with_profile
from laia_flights.training import FitBudget, evaluate_procedure, mean_scores, refit_procedure, sha256, write_json
from laia_flights.training.configuration import configurations, model_parameter_grid, validate_experiment_config
from laia_flights.training.evaluation import evaluate, metric_scores
from scripts.training.train_flights import source_state


def ranking(scores, name):
    return (-scores['macro_f1'], -scores['delay_precision'], -scores['severe_recall'], name)


def local_plan(experiment, features):
    """Validate the notebook grid and count its maximum number of fits."""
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
    if (validation['period'] != '2022_only' or len(seeds) < 5 or len(set(seeds)) != len(seeds)
            or 'q4_comparison' in config['selection'] or not config['export_models']):
        raise ValueError('Local export requires 2022_only, at least five distinct seeds, export and no Q4 comparison')
    if not config['features'].get('source_sets'):
        raise ValueError('Declare the included raw features in features.source_sets')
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
        fits += n_seeds * validation['folds'] * cost
        family = spec['model']['name']
        refit_cost[family] = max(refit_cost.get(family, 0), cost)
    fits += n_seeds * sum(refit_cost.values())
    if fits > resources.get('max_fits', 0):
        raise ValueError(f'Local experiment requires up to {fits} fits; check max_fits')
    return config, specs, fits


def export_finalists(paths, output, experiment, features):
    config, settings, _ = local_plan(experiment, features)
    validation = config['validation']
    seeds = validation['seeds']
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    blobs = output / 'blobs'
    blobs.mkdir()
    budget = FitBudget(config['resources'], config['resources'])
    populations = {}
    reports = {spec['name']: [] for spec in settings}
    for seed in seeds:
        samples, counts = development_sample(paths, with_profile(features, 'cyclical_with_arrival'),
            max_per_split=validation['max_per_split'], seed=seed, reject_test_rows=True)
        for items in samples.values():
            if {item['label'] for item in items} != set(features['classes']):
                raise ValueError('Training and validation must contain every class for every seed')
        rows, labels = unpack(samples['train'])
        populations[seed] = rows, labels, samples['validation'], counts
        for spec in settings:
            seeded = dict(spec, classifier_seed=seed)
            result = evaluate_procedure(rows, labels, seeded, validation, budget)
            reports[spec['name']].append(dict(seed=seed, **result))
    write_json(output / 'training.json', reports)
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
            rows, labels, valid, counts = populations[seed]
            seeded_config = dict(config, validation=dict(validation, final_refit_seed=seed))
            with TemporaryDirectory(dir=output) as tmp:
                trial = Path(tmp) / 'trial'
                report = refit_procedure(dict(best, classifier_seed=seed, final_refit_seed=seed), dict(scores=training_scores,
                    seed_std={}), trial, rows, labels, counts, seeded_config, {}, [], budget)
                if report['status'] != 'refitted':
                    raise ValueError(f"{family}, seed {seed}: {report['reason']}")
                predictor = joblib.load(trial / 'predictor.joblib')
                scores = metric_scores(evaluate(predictor, *unpack(valid)))
                digest = sha256(trial / 'predictor.joblib')
                shutil.copyfile(trial / 'predictor.joblib', blobs / digest)
                members.append(dict(seed=seed, sha256=digest, configuration=predictor.config,
                                    parameters=report['final_parameters'], scores=scores))
        scores = mean_scores([m['scores'] for m in members])
        if any(scores[key] < value for key, value in config['selection']['minimum'].items()):
            raise ValueError(f'{family} failed minimum local validation thresholds')
        finalists.append(dict(model=family, recipe=best['name'], scores=scores,
                              training_scores=training_scores, members=members))
    write_json(output / 'validation.json', finalists)
    commit, dirty = source_state()
    manifest = dict(version=2, feature_contract_sha256=fingerprint(features), splits=features['splits'],
                    source_commit=commit, source_dirty=dirty, seeds=seeds, deployment_seed=seeds[0],
                    experiment=experiment, validation_sha256=sha256(output / 'validation.json'),
                    archives=[dict(name=Path(p).name, sha256=sha256(p)) for p in paths], finalists=finalists)
    write_json(output / 'manifest.json', manifest)
    return manifest


def unpack(items):
    return [item['record'] for item in items], [item['label'] for item in items]
