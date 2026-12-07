"""Run the shared chronological engine; tracking requires explicit CLI opt-in."""
import argparse
import json
from pathlib import Path
from laia_flights.features import load_config
from laia_flights.training.configuration import load_experiment_config
from laia_flights.training import experiment_plan, run_training, sha256
from scripts.training.train_flights import source_state


def run_experiments(paths, output, config, feature_config, *, tracker=None, model_name=None, resume=False):
    if config['validation'].get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}:
        if tracker is not None or model_name is not None:
            raise ValueError('Joint search exports frozen finalists locally; MLflow tracking belongs to VM Delivery')
        from scripts.training.local_finalists import export_finalists
        manifest = (export_finalists(paths, output, config, feature_config, resume=True) if resume
                    else export_finalists(paths, output, config, feature_config))
        summary = dict(status='completed', search_protocol=config['validation']['search_protocol'], test_evaluated=False,
                    manifest=str(Path(output) / 'manifest.json'),
                    finalists=manifest['finalists'])
        if 'vm_bundle_path' in manifest:
            summary['vm_candidates_manifest'] = str(Path(output) / manifest['vm_bundle_path'] / 'manifest.json')
        return summary
    if resume:
        raise ValueError('Resume currently requires joint finalist export')
    source_sha, source_dirty = source_state()
    return run_training(paths, output, config, feature_config,
                        source=dict(source_sha=source_sha, source_dirty=source_dirty,
                                    entrypoint_sha256=sha256(__file__),
                                    tracking_adapter_sha256=sha256(Path(__file__).resolve().parents[1]
                                                                  / 'tracking/mlflow_tracking.py')),
                        tracker=tracker, model_name=model_name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', type=Path, required=True)
    parser.add_argument('--features', type=Path, default=Path('configs/flight_features.json'))
    parser.add_argument('--data', type=Path, nargs='+')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dry-run', action='store_true', help='Validate and count fits without reading flight data')
    parser.add_argument('--resume', action='store_true', help='Verify and continue an existing joint/staged checkpoint run')
    parser.add_argument('--track', action='store_true', help='Explicitly log/register with the configured MLflow service')
    parser.add_argument('--experiment-name')
    parser.add_argument('--model-name')
    parser.add_argument('--release-id')
    args = parser.parse_args()
    config, features = load_experiment_config(args.experiment), load_config(args.features)
    if args.dry_run:
        _, plan = experiment_plan(config, features)
        print(json.dumps(plan, indent=2))
        return 0
    if 'q4_comparison' in config['selection']:
        parser.error('Q4 testing belongs to VM Delivery; use the notebook for local training and validation')
    if not args.data or not args.output:
        parser.error('--data and --output are required unless --dry-run is used')
    joint = config['validation'].get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}
    if joint and (args.track or any((args.experiment_name, args.model_name, args.release_id))):
        parser.error('Joint search exports locally; MLflow tracking belongs to VM Delivery')
    tracker = None
    if args.track:
        if not all((args.experiment_name, args.model_name, args.release_id)) or not config['export_models']:
            parser.error('--track requires experiment/model/release names and export_models=true')
        # Validate workload before creating remote experiments or reading data.
        experiment_plan(config, features)
        if args.output.exists():
            parser.error('Use a new output directory; existing evidence is never overwritten')
        from scripts.tracking.mlflow_tracking import ExperimentTracking, check_connection, client_from_env
        check_connection()
        source_sha, _ = source_state()
        tracker = ExperimentTracking(client_from_env(), args.experiment_name, source_sha, args.release_id)
    elif any((args.experiment_name, args.model_name, args.release_id)):
        parser.error('Tracking names require explicit --track')
    # Preserve the reviewed JSON verbatim in joint manifests. Validation adds
    # operational defaults, which must not change experiment equality in CI.
    experiment = json.loads(args.experiment.read_text()) if joint else config
    options = dict(tracker=tracker, model_name=args.model_name)
    if args.resume:
        options['resume'] = True
    summary = run_experiments(args.data, args.output, experiment, features, **options)
    print(json.dumps(summary, indent=2))
    return 0 if summary['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
