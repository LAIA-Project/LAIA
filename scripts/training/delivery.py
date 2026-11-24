"""Admit an explicit training configuration and export its exact MLflow winner."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil

from laia_flights.features import fingerprint, input_fields, load_config
from laia_flights.training import experiment_plan, sha256, write_json
from laia_flights.training.configuration import validate_experiment_config
from laia_flights.training.q4 import ROLE as Q4_ROLE
from scripts.training.run_experiments import run_experiments


def delivery_config(path, feature_config, *, feature_selection_policy=None):
    raw = json.loads(Path(path).read_text())
    if not raw.get('export_models'):
        raise ValueError('Delivery requires export_models=true')
    if 'selection' not in raw or 'minimum' not in raw['selection']:
        raise ValueError('Delivery requires explicit selection.metric and selection.minimum (empty is allowed)')
    if 'q4_comparison' not in raw['selection']:
        raise ValueError('Delivery requires explicit selection.q4_comparison')
    if 'max_fits' not in raw['resources']:
        raise ValueError('Delivery requires explicit resources.max_fits')
    configured_policy = raw.get('feature_selection', {}).get('policy_path')
    if raw.get('feature_selection', {}).get('enabled') is True:
        if feature_selection_policy is None:
            raise ValueError('Delivery requires an explicit --feature-selection-policy artifact path')
        if str(feature_selection_policy) != configured_policy:
            raise ValueError(
                'Delivery policy artifact path must match feature_selection.policy_path exactly')
    elif feature_selection_policy is not None:
        raise ValueError('A policy artifact path was supplied but the training config disables feature selection')
    config = validate_experiment_config(raw)
    experiment_plan(config, feature_config)
    return config


def export_winner(output, summary):
    """Verify metadata and bytes before packaging; never refit or choose a seed."""
    output = Path(output)
    if (summary['status'] not in {'completed', 'completed_with_failures'}
            or not summary.get('models_published') or not summary.get('refit')
            or not summary.get('mlflow') or not summary.get('selected')
            or not summary.get('q4_comparison')):
        raise ValueError('Delivery has no completed, registered aggregate winner')
    selected = output / 'selected'
    report = json.loads((selected / 'report.json').read_text())
    config = load_config(selected / 'feature_config.json')
    digest = sha256(selected / 'predictor.joblib')
    feature_selection = report.get('feature_selection')
    if feature_selection:
        selected_feature_config = deepcopy(config)
        selected_feature_config.pop('experiment', None)
        policy_summary = summary.get('feature_selection', {}).get('policy', {})
        if (feature_selection.get('policy_sha256') != policy_summary.get('policy_sha256')
                or feature_selection.get('selected_config_sha256')
                != fingerprint(selected_feature_config)
                or set(feature_selection.get('selected_sources', [])) != set(input_fields(config))
                or report.get('settings', {}).get('feature_selection', {}).get('policy_sha256')
                != feature_selection.get('policy_sha256')):
            raise ValueError('Selected feature-selection policy/configuration identity mismatch')
    if (report['status'] != 'refitted' or report['name'] != summary['selected']['name']
            or report['configuration'] != config or report['config_sha256'] != fingerprint(config)
            or report['predictor_sha256'] != digest or summary['refit']['predictor_sha256'] != digest
            or report['test_evaluated'] or not summary['selected']['eligible']
            or report.get('q4_selection', {}).get('scores') != summary['selected']['scores']
            or not report.get('q4_selection', {}).get('eligible')
            or summary['q4_comparison']['selected'] != summary['selected']
            or summary['selected'].get('predictor_sha256') != digest
            or summary['selected'].get('config_sha256') != fingerprint(config)
            or report['q4_selection'].get('role') != Q4_ROLE
            or report['q4_selection'].get('population') != summary['q4_comparison']['population']):
        raise ValueError('Selected artifact/configuration/selection identity mismatch')
    report = deepcopy(report)
    report.update(model=report['settings']['model']['name'], profile=config['active_profile'],
                  mlflow=summary['mlflow'], selection=summary['selection'],
                  procedure_status=summary['status'], q4_selection_evaluated=True)
    for name in ('predictor.joblib', 'feature_config.json'):
        shutil.copyfile(selected / name, output / name)
    write_json(output / 'report.json', report)
    write_json(output / 'mlflow.json', summary['mlflow'])
    return report


def train_delivery(paths, output, config, features, tracker, model_name):
    summary = run_experiments(paths, output, config, features, tracker=tracker, model_name=model_name)
    return export_winner(output, summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--training-config', type=Path, required=True)
    parser.add_argument('--feature-selection-policy', type=Path)
    parser.add_argument('--features', type=Path, default=Path('configs/flight_features.json'))
    parser.add_argument('--data', type=Path, nargs='+')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    features = load_config(args.features)
    config = delivery_config(
        args.training_config, features,
        feature_selection_policy=args.feature_selection_policy)
    if args.dry_run:
        print(json.dumps(experiment_plan(config, features)[1], indent=2))
        return
    if 'q4_comparison' in config['selection']:
        parser.error('Q4 testing belongs to VM Delivery; use the notebook for local training and validation')
    if not args.data or not args.output or args.output.exists():
        parser.error('Delivery requires data and a new output directory')
    names = [os.environ.get(key, '') for key in
             ('MLFLOW_EXPERIMENT_NAME', 'MLFLOW_MODEL_NAME', 'LAIA_RELEASE_ID')]
    if not all(names):
        parser.error('MLflow experiment/model and release identity are required')
    from scripts.tracking.mlflow_tracking import ExperimentTracking, check_connection, client_from_env
    from scripts.training.train_flights import source_state
    check_connection()
    tracker = ExperimentTracking(client_from_env(), names[0], source_state()[0], names[2])
    print(json.dumps(train_delivery(args.data, args.output, config, features, tracker, names[1]), indent=2))


if __name__ == '__main__':
    main()
