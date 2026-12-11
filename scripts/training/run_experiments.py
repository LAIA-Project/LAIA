"""Run the shared chronological engine; tracking requires explicit CLI opt-in."""
import argparse
import json
from pathlib import Path
from laia_flights.features import load_config
from laia_flights.training.configuration import load_experiment_config
from laia_flights.training import experiment_plan, run_training, sha256
from scripts.training.train_flights import source_state


def run_experiments(paths, output, config, feature_config, *, tracker=None, model_name=None, resume=False,
                    data_provenance=None, history_timezones=None, history_store_path=None, paired_baseline_path=None):
    if history_store_path is not None and config.get('compact_search', {}).get('natural_history_features') is None:
        raise ValueError('A history store requires compact natural_history_features')
    if paired_baseline_path is not None and config.get('compact_search', {}).get('natural_history_features') is None:
        raise ValueError('A paired baseline requires natural_history_features')
    if config['validation'].get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}:
        if tracker is not None or model_name is not None:
            raise ValueError('Joint search exports frozen finalists locally; MLflow tracking belongs to VM Delivery')
        from scripts.training.local_finalists import export_finalists
        options = {}
        if resume:
            options['resume'] = True
        if data_provenance is not None:
            options['data_provenance'] = data_provenance
        if history_timezones is not None:
            options['history_timezones'] = history_timezones
        if history_store_path is not None:
            options['history_store_path'] = history_store_path
        if paired_baseline_path is not None:
            options['paired_baseline_path'] = paired_baseline_path
        manifest = export_finalists(paths, output, config, feature_config, **options)
        summary = dict(status='completed', search_protocol=config['validation']['search_protocol'], test_evaluated=False,
                    manifest=str(Path(output) / 'manifest.json'),
                    finalists=manifest['finalists'])
        if 'vm_bundle_path' in manifest:
            summary['vm_candidates_manifest'] = str(Path(output) / manifest['vm_bundle_path'] / 'manifest.json')
        return summary
    if data_provenance is not None:
        raise ValueError('DVC input mode requires a checkpointed joint/staged/compact finalist export')
    if resume:
        raise ValueError('Resume currently requires joint finalist export')
    if history_timezones is not None or history_store_path is not None:
        raise ValueError('History inputs require compact finalist export')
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
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--data', type=Path, nargs='+',
                        help='Explicitly override default DVC inputs with local archives (no DVC lineage)')
    inputs.add_argument('--dvc-data', action='store_true',
                        help='Verify the reviewed DVC development snapshot (default unless --data is supplied)')
    parser.add_argument('--dvc-pull', action='store_true',
                        help='Explicitly restore the development snapshot before DVC verification')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dry-run', action='store_true', help='Validate and count fits without reading flight data')
    parser.add_argument('--resume', action='store_true', help='Verify and continue an existing joint/staged checkpoint run')
    parser.add_argument('--track', action='store_true', help='Explicitly log/register with the configured MLflow service')
    parser.add_argument('--experiment-name')
    parser.add_argument('--model-name')
    parser.add_argument('--release-id')
    parser.add_argument('--airport-timezones', type=Path,
                        help='Pinned SHA-verified IATA-to-IANA airport timezone CSV')
    parser.add_argument('--airport-source-sha256',
                        help='Expected SHA-256 for --airport-timezones')
    parser.add_argument('--history-store', type=Path,
                        help='Verified immutable 2022 history database for history-aware research export')
    parser.add_argument('--paired-baseline', type=Path,
                        help='Complete validated time-aware baseline bundle required for history-aware research export')
    args = parser.parse_args()
    if args.dvc_pull and args.data:
        parser.error('--dvc-pull cannot be combined with the explicit --data override')
    use_dvc = args.data is None
    config, features = load_experiment_config(args.experiment), load_config(args.features)
    joint = config['validation'].get('search_protocol', 'nested') in {'joint', 'staged', 'compact'}
    natural = config.get('compact_search', {}).get('natural_history_features')
    if args.history_store is not None and natural is None:
        parser.error('--history-store requires compact natural_history_features')
    if args.paired_baseline is not None and natural is None:
        parser.error('--paired-baseline requires compact natural_history_features')
    if args.dry_run:
        _, plan = experiment_plan(config, features)
        print(json.dumps(plan, indent=2))
        return 0
    if natural is not None and args.paired_baseline is None:
        parser.error('Natural-history research export requires --paired-baseline')
    if use_dvc and (not joint or not config['resources'].get('checkpoint', {}).get('enabled')):
        parser.error('Default DVC inputs require a checkpointed joint/staged/compact export; '
                     'legacy protocols require an explicit --data override')
    if 'q4_comparison' in config['selection']:
        parser.error('Q4 testing belongs to VM Delivery; use the notebook for local training and validation')
    if not args.output:
        parser.error('--output is required unless --dry-run is used')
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
    if args.history_store is not None:
        options['history_store_path'] = args.history_store
    if args.paired_baseline is not None:
        options['paired_baseline_path'] = args.paired_baseline
    if args.airport_timezones is not None or args.airport_source_sha256 is not None:
        if config['validation'].get('search_protocol') != 'compact':
            parser.error('Airport timezone mapping requires the compact protocol')
        if args.airport_timezones is None:
            parser.error('--airport-timezones is required when a source SHA-256 is supplied')
        if natural is None and args.airport_source_sha256 is None:
            parser.error('Time-aware baseline sampling requires --airport-source-sha256')
    if natural is not None:
        if args.airport_timezones is None:
            parser.error('Natural-history experiments require --airport-timezones')
        configured_sha = natural['airport_source_sha256']
        expected_sha = args.airport_source_sha256 or configured_sha
        if expected_sha != configured_sha:
            parser.error('Airport timezone source SHA-256 does not match the experiment configuration')
    else:
        expected_sha = args.airport_source_sha256
    if args.airport_timezones is not None:
        try:
            from laia_flights.data.airport_timezones import load_airport_timezones
            options['history_timezones'] = load_airport_timezones(
                args.airport_timezones, expected_sha256=expected_sha)
        except (OSError, ValueError) as error:
            parser.error(str(error))
    if use_dvc:
        from laia_flights.data.dvc_inputs import development_inputs
        try:
            args.data, options['data_provenance'] = development_inputs(pull=args.dvc_pull)
        except (OSError, ValueError, RuntimeError) as error:
            parser.error(str(error))
    if args.resume:
        options['resume'] = True
    summary = run_experiments(args.data, args.output, experiment, features, **options)
    print(json.dumps(summary, indent=2))
    return 0 if summary['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
