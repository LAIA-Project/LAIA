"""Test reviewed, frozen notebook finalists on Q4 and package the cross-seed Q4 winner."""
import argparse
import json
import os
from pathlib import Path
import shutil

import joblib

from laia_flights.features import load_config, with_profile
from laia_flights.training import mean_scores, sha256, write_json
from scripts.training.finalist_contract import require_standalone_bundle, validate_bundle
from scripts.training.seed_policy import BEST_VALIDATION, LEGACY, vm_members
from laia_flights.training.q4 import prepare_population, evaluate_population


def test_frozen(manifest, blobs, paths, output, features, experiment):
    require_standalone_bundle(experiment)
    validate_bundle(manifest, blobs, experiment, features)
    finalists = manifest['finalists']
    output.mkdir(parents=True, exist_ok=False)
    population = output / 'q4-population.jsonl'
    metadata = prepare_population(paths, with_profile(features, 'cyclical_with_arrival'),
                                  population, {'seed': manifest.get('validation_sampling_seed', manifest.get('deployment_seed'))}, lambda: None)
    metadata['role'] = 'q4_model_selection'
    metadata['records_sha256'] = sha256(population)
    results = {}
    for item in finalists:
        evaluations = []
        for member in vm_members(manifest, item):
            predictor = joblib.load(blobs / member['sha256'])
            settings = predictor.config.get('experiment', {})
            if (predictor.config != member['configuration'] or settings.get('classifier_seed') != member['seed']
                    or settings.get('model', {}).get('name') != item['model']
                    or settings.get('name') != item['recipe']):
                raise ValueError('Frozen feature configuration mismatch')
            evaluation = evaluate_population(predictor, population, lambda: None)
            evaluations.append(dict(seed=member['seed'], sha256=member['sha256'], **evaluation))
        results[item['model']] = dict(scores=mean_scores([e['scores'] for e in evaluations]),
                                      seeds=evaluations)
    population.unlink()
    def ranking(item):
        scores = results[item['model']]['scores']
        return (-scores['macro_f1'], -scores['delay_precision'], -scores['severe_recall'], item['model'])

    winner = min(finalists, key=ranking)
    deployed = vm_members(manifest, winner)[0]
    shutil.copyfile(blobs / deployed['sha256'], output / 'predictor.joblib')
    write_json(output / 'feature_config.json', deployed['configuration'])
    report = dict(model=winner['model'], recipe=winner['recipe'], deployment_seed=deployed['seed'],
                  predictor_sha256=deployed['sha256'], population=metadata, test_evaluated=True,
                  experiment=experiment, finalists=finalists, results=results)
    report['seed_policy'] = manifest.get('seed_policy', LEGACY)
    report['q4_aggregation'] = 'selected_artifact' if report['seed_policy'] == BEST_VALIDATION else 'mean_across_seeds'
    write_json(output / 'report.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--blobs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--data', type=Path, nargs='+', required=True)
    parser.add_argument('--experiment', type=Path, default=Path('configs/training/notebook.json'))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    experiment = json.loads(args.experiment.read_text())
    report = test_frozen(manifest, args.blobs, args.data, args.output,
                         load_config('configs/flight_features.json'), experiment)
    from scripts.tracking.mlflow_tracking import Tracking, client_from_env
    client = client_from_env()
    tracker = Tracking(client, os.environ['MLFLOW_EXPERIMENT_NAME'], os.environ['LAIA_SOURCE_SHA'],
                       os.environ['LAIA_RELEASE_ID'])
    track_results(tracker, report, args.output, os.environ['MLFLOW_MODEL_NAME'])


def track_results(tracker, report, output, registered_name):
    from scripts.tracking.mlflow_tracking import population_fingerprint
    client = tracker.client
    by_name = {f['model']: f for f in report['finalists']}
    # Delivery pulls the Q4 archives from DVC and passes the pointer hash; unset outside Delivery.
    data_version = os.environ.get('LAIA_DATA_VERSION')
    for model, result in report['results'].items():
        finalist = by_name[model]
        selected = report.get('seed_policy', LEGACY) == BEST_VALIDATION
        seed = finalist['selected_member']['seed'] if selected else report['deployment_seed']
        run = tracker.start(model, {'recipe': finalist['recipe'],
            'selection': 'validation_seed_then_q4' if selected else 'mean_q4_across_seeds',
            'model': model, 'deployment_seed': seed})
        try:
            client.set_tag(run, 'laia.test_evaluated', 'true')
            client.set_tag(run, 'laia.q4_winner', str(model == report['model']).lower())
            if data_version:
                client.set_tag(run, 'laia.q4_dvc_md5', data_version)
            for metric, value in result['scores'].items():
                client.log_metric(run, f"{'q4_selected' if selected else 'q4_mean'}.{metric}", value)
            for member in result['seeds']:
                for metric, value in member['scores'].items():
                    client.log_metric(run, f"q4_seed_{member['seed']}.{metric}", value)
            if selected:
                client.set_tag(run, 'laia.seed_policy', BEST_VALIDATION)
                client.set_tag(run, 'laia.selected_seed', str(seed))
                client.set_tag(run, 'laia.selected_predictor_sha256', finalist['selected_member']['sha256'])
                client.set_tag(run, 'laia.q4_score_role', 'model_selection')
                for member in finalist['members']:
                    for metric, value in member['scores'].items():
                        client.log_metric(run, f"validation_seed_{member['seed']}.{metric}", value)
                for metric, value in finalist['scores'].items():
                    client.log_metric(run, f'validation_mean.{metric}', value)
                for metric, value in finalist['validation_std'].items():
                    client.log_metric(run, f'validation_std.{metric}', value)
            artifact = output / f'{model}-q4.json'
            write_json(artifact, dict(finalist=finalist, population=report['population'], result=result,
                                      experiment=report['experiment']))
            client.log_artifact(run, str(artifact), 'q4')
            if model == report['model']:
                winner_run = run
                deployed = next(e for e in result['seeds'] if e['seed'] == report['deployment_seed'])
                client.log_metric(run, 'test.macro_f1', deployed['scores']['macro_f1'])
            client.set_terminated(run, status='FINISHED')
        except Exception:
            tracker.failed(run)
            raise
    reference = tracker.publish(winner_run, output, registered_name)
    client.set_model_version_tag(reference['model_name'], reference['model_version'],
        'laia.q4_population_sha256', population_fingerprint(report['population']))
    if data_version:
        client.set_model_version_tag(reference['model_name'], reference['model_version'],
                                     'laia.q4_dvc_md5', data_version)
    write_json(output / 'mlflow.json', reference)


if __name__ == '__main__':
    main()
