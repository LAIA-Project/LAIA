"""Legacy frozen-logistic regression reference; not the Delivery entry point.

No minimum performance thresholds are applied.
Every candidate sees the same sampled train/validation rows; never score test.
Current automated jobs use scripts.training.delivery and the shared engine.
"""
import argparse
from collections import Counter
import gc
import json
import os
from pathlib import Path
import shutil
import time

import joblib

from laia_flights.data import development_sample
from laia_flights.training.evaluation import chronological_folds, evaluate, metric_scores
from laia_flights.features import FROZEN_PROFILE, load_config, with_profile
from laia_flights.models.predictor import fit_baseline
from scripts.data.download_bts import sha256
from scripts.tracking.mlflow_tracking import Tracking, check_connection, client_from_env, selection_policy
from scripts.training.train_flights import source_state


def candidate_specs(policy):
    if policy != selection_policy():
        raise ValueError('Delivery requires the frozen logistic cross-validation policy')
    return [(FROZEN_PROFILE, 'logistic')]


def choose(candidates, baseline, policy):
    if not candidates:
        raise ValueError('No completed candidates to select')
    return sorted(candidates, key=lambda r: (-r['scores']['macro_f1'],
                                         -r['scores']['delay_precision'], -r['scores']['severe_recall'], r['name']))[0]


def train_candidates(paths, output, config, policy, tracker, model_name, limit=50000):
    output = Path(output)
    specs = candidate_specs(policy)
    if config['active_profile'] != FROZEN_PROFILE:
        raise ValueError('Delivery requires the frozen categorical_robust profile')
    if output.exists() or limit <= 0:
        raise ValueError('Use a new output directory and positive sample limit')
    # All modes use the same common-input population as the recorded feature
    # comparison, including valid scheduled arrival clocks. The frozen
    # predictor still uses only its own profile's approved features.
    sampling_config = with_profile(config, 'cyclical_with_arrival')
    samples, counts = development_sample(paths, sampling_config, max_per_split=limit)
    rows = {n: [v['record'] for v in samples[n]] for n in ('train', 'validation')}
    labels = {n: [v['label'] for v in samples[n]] for n in rows}
    if any(set(v) != set(config['classes']) for v in labels.values()):
        raise ValueError('Both development samples must contain all three classes; no test fallback')
    source_sha, source_dirty = source_state()
    root = Path(__file__).resolve().parents[2]
    code = [*sorted((root / 'laia_flights').rglob('*.py')), Path(__file__).resolve(),
            root / 'scripts/tracking/mlflow_tracking.py', root / 'scripts/training/train_flights.py']
    lineage = dict(source_sha=source_sha, source_dirty=source_dirty, seed=42, counts=counts,
                   sample_support={n: dict(Counter(v)) for n, v in labels.items()},
                   max_per_split=limit, sampling_profile=sampling_config['active_profile'],
                   policy=policy, test_evaluated=False,
                   input_sha256={str(p): sha256(p) for p in paths},
                   source_file_sha256={str(p.relative_to(root)): sha256(p) for p in code})
    output.mkdir(parents=True)
    all_rows = rows['train'] + rows['validation']
    all_labels = labels['train'] + labels['validation']
    folds = chronological_folds(all_rows, all_labels, config['classes'])
    lineage['cross_validation'] = dict(strategy='expanding-whole-date', folds=5,
                                     selection_metric='mean_macro_f1', refit='all_sampled_development')
    records = []
    for profile, model in [(FROZEN_PROFILE, 'dummy'), *specs]:
        name = f'{profile}-all-{model}'
        directory = output / 'candidates' / name
        directory.mkdir(parents=True)
        run_id = tracker.start(name, {'model': model, 'profile': profile, 'representation': 'all',
                                     'numeric_scaling': 'robust' if model == 'logistic' else 'maxabs',
                                     'seed': 42, 'max_per_split': limit, **policy})
        started = time.monotonic()
        try:
            candidate_config = with_profile(config, profile)
            fold_reports = []
            for number, (train, valid) in enumerate(folds, 1):
                train_rows, train_labels = [all_rows[i] for i in train], [all_labels[i] for i in train]
                predictor = fit_baseline(train_rows, train_labels, candidate_config, model)
                metrics = evaluate(predictor, [all_rows[i] for i in valid], [all_labels[i] for i in valid])
                fold_reports.append(dict(fold=number, train_n=len(train), validation_n=len(valid),
                    train_start=min(all_rows[i]['FL_DATE'] for i in train),
                    train_end=max(all_rows[i]['FL_DATE'] for i in train),
                    validation_start=min(all_rows[i]['FL_DATE'] for i in valid),
                    validation_end=max(all_rows[i]['FL_DATE'] for i in valid),
                    scores=metric_scores(metrics), metrics=metrics))
                del predictor
            scores = {key: sum(f['scores'][key] for f in fold_reports) / len(folds)
                      for key in fold_reports[0]['scores']}
            deviation = {key: (sum((f['scores'][key] - scores[key]) ** 2 for f in fold_reports)
                               / len(folds)) ** .5 for key in scores}
            # Refit candidates once for an exact reusable artifact; these models
            # are never evaluated on development rows or used to rank folds.
            predictor = fit_baseline(all_rows, all_labels, candidate_config, model)
            report = dict(lineage, name=name, model=model, profile=profile, run_id=run_id,
                          configuration=predictor.config, config_sha256=predictor.config_hash,
                          hyperparameters=predictor.estimator.steps[-1][1].get_params(deep=False),
                          folds=fold_reports, scores=scores, score_std=deviation,
                          refit_rows=len(all_rows), elapsed_seconds=time.monotonic() - started)
            joblib.dump(predictor, directory / 'predictor.joblib')
            report['predictor_sha256'] = sha256(directory / 'predictor.joblib')
            (directory / 'feature_config.json').write_text(json.dumps(predictor.config, indent=2) + '\n')
            (directory / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
            tracker.finish(run_id, report['scores'], directory / 'report.json')
            records.append(report)
            del predictor
            gc.collect()
        except Exception:
            try:
                tracker.failed(run_id)
            except Exception:
                pass
            raise
    baseline = records[0]['scores']['macro_f1']
    summary = dict(lineage, baseline_macro_f1=baseline, candidates=[
        {k: r[k] for k in ('name', 'run_id', 'scores')} for r in records[1:]])
    (output / 'selection.json').write_text(json.dumps(summary, indent=2) + '\n')
    tracker.client.log_artifact(records[0]['run_id'], str(output / 'selection.json'), 'selection')
    selected = choose(records[1:], baseline, policy)
    directory = output / 'candidates' / selected['name']
    for file in ('predictor.joblib', 'feature_config.json', 'report.json'):
        shutil.copyfile(directory / file, output / file)
    reference = tracker.publish(selected['run_id'], output, model_name)
    selected['mlflow'] = reference
    selected['baseline_macro_f1'] = baseline
    (output / 'report.json').write_text(json.dumps(selected, indent=2) + '\n')
    (output / 'mlflow.json').write_text(json.dumps(reference, indent=2) + '\n')
    tracker.client.log_artifact(selected['run_id'], str(output / 'selection.json'), 'selection')
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=Path('configs/flight_features.json'))
    parser.add_argument('--limit', type=int, default=50000)
    args = parser.parse_args()
    policy = selection_policy()
    check_connection()  # Actual training container must reach the authenticated API.
    tracker = Tracking(client_from_env(), os.environ['MLFLOW_EXPERIMENT_NAME'],
                       source_state()[0], os.environ['LAIA_RELEASE_ID'])
    result = train_candidates(args.data, args.output, load_config(args.config), policy,
                              tracker, os.environ['MLFLOW_MODEL_NAME'], args.limit)
    print(json.dumps({'selected': result['name'], 'scores': result['scores'], 'mlflow': result['mlflow']}))


if __name__ == '__main__':
    main()
