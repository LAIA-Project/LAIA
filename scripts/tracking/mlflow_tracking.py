"""MLflow access and exact-release approval for trusted Delivery/Staging jobs.

HTTP is explicitly supported for the team's VPN-only tracking endpoint. Never
embed credentials in a URL, print authorization headers, or silently fall back
to a local tracking store. Serving has no dependency on this optional client.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def tracking_uri():
    uri = os.environ.get('MLFLOW_TRACKING_URI', '').rstrip('/')
    parsed = urlsplit(uri)
    if (parsed.scheme not in ('http', 'https') or not parsed.hostname
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError('MLFLOW_TRACKING_URI must be HTTP(S) without embedded credentials/query/fragment')
    for key in ('MLFLOW_TRACKING_USERNAME', 'MLFLOW_TRACKING_PASSWORD'):
        if not os.environ.get(key):
            raise ValueError(key + ' is required')
    return uri


def check_connection():
    """Read-only authenticated API check; standard library works on the runner."""
    uri = tracking_uri()
    pair = os.environ['MLFLOW_TRACKING_USERNAME'] + ':' + os.environ['MLFLOW_TRACKING_PASSWORD']
    request = Request(uri + '/api/2.0/mlflow/experiments/search',
                      data=b'{"max_results":1}', method='POST',
                      headers={'Content-Type': 'application/json',
                               'Authorization': 'Basic ' + base64.b64encode(pair.encode()).decode()})
    try:
        with urlopen(request, timeout=20) as response:
            if response.status != 200 or not isinstance(json.load(response), dict):
                raise ValueError('Unexpected MLflow API response')
    except HTTPError as error:
        raise RuntimeError(f'MLflow API check failed: HTTP {error.code}') from None
    except (URLError, TimeoutError):
        raise RuntimeError('MLflow API unreachable or timed out') from None
    print('Authenticated MLflow API access verified')


def client_from_env():
    from mlflow import MlflowClient
    uri = tracking_uri()
    return MlflowClient(tracking_uri=uri, registry_uri=uri)


def selection_policy():
    """Historical frozen-reference policy; configurable Delivery uses its JSON."""
    return {'mode': 'frozen-logistic-cv', 'folds': 5}


def log_source_selection_metrics(client, run_id, selection, prefix='feature_selection'):
    """Log exact association/effect, stability and selection metadata."""
    if not selection:
        return
    for key in ('policy_sha256', 'policy_path'):
        if selection.get(key):
            client.log_param(run_id, f'{prefix}.{key}', str(selection[key]))
    if selection.get('selected_k') is not None:
        client.log_metric(run_id, f'{prefix}.selected_k', selection['selected_k'])
    selected_sources = selection.get('selected_sources')
    if selected_sources is not None:
        client.log_param(run_id, f'{prefix}.selected_sources', json.dumps(selected_sources))
    scores = selection.get('source_scores')
    if not scores:
        return
    for source in scores.get('sources', []):
        name = source['source']
        for key in ('mean_points', 'sample_sd_points', 'stability_points', 'total_score'):
            client.log_metric(run_id, f'{prefix}.source.{name}.{key}', source[key])
        client.log_metric(run_id, f'{prefix}.source.{name}.mean_effect',
                          float(sum(source['block_effects']) / len(source['block_effects'])))
    for block in scores.get('blocks', []):
        for source, value in block.get('sources', {}).items():
            client.log_metric(
                run_id, f'{prefix}.block_{block["block"]}.source.{source}.points', value['points'])
            if value['statistic_family'] == 'categorical':
                components = [
                    coordinate
                    for logical in value['logical_components']
                    for coordinate in logical['coordinates']
                ]
                client.log_metric(
                    run_id, f'{prefix}.block_{block["block"]}.source.{source}.cramers_v',
                    float(sum(item['cramers_v'] for item in components) / len(components)))
                client.log_metric(
                    run_id, f'{prefix}.block_{block["block"]}.source.{source}.corrected_cramers_v',
                    value['effect_size'])
                client.log_metric(
                    run_id, f'{prefix}.block_{block["block"]}.source.{source}.sparse_warning',
                    float(value['sparse_warning']))
            else:
                client.log_metric(
                    run_id, f'{prefix}.block_{block["block"]}.source.{source}.eta_squared_h',
                    value['effect_size'])


def log_feature_count_curve(client, run_id, search, prefix):
    for size, result in search.get('feature_count_curve', {}).items():
        if result.get('best_macro_f1') is not None:
            client.log_metric(
                run_id, f'{prefix}.top_{size}.best_macro_f1', result['best_macro_f1'])



class Tracking:
    """Log candidates, then register only the exact selected artifact bundle."""
    def __init__(self, client, experiment, source_sha, release_id):
        self.client, self.source_sha, self.release_id = client, source_sha, release_id
        found = client.get_experiment_by_name(experiment)
        self.experiment_id = found.experiment_id if found else client.create_experiment(experiment)

    def start(self, name, parameters):
        run_id = self.client.create_run(self.experiment_id, tags={
            'mlflow.runName': name, 'mlflow.source.git.commit': self.source_sha,
            'laia.release_id': self.release_id, 'laia.environment': 'development',
            'laia.test_evaluated': 'false'}).info.run_id
        try:
            for key, value in parameters.items():
                self.client.log_param(run_id, key, str(value))
        except Exception:
            try:
                self.failed(run_id)
            except Exception:
                pass
            raise
        return run_id

    def finish(self, run_id, scores, report_path):
        report = json.loads(Path(report_path).read_text())
        self.client.log_param(run_id, 'config_sha256', report['config_sha256'])
        self.client.log_param(run_id, 'classifier_parameters', json.dumps(report['hyperparameters'], sort_keys=True))
        for key, value in scores.items():
            self.client.log_metric(run_id, 'validation.' + key, value)
        for key, value in report.get('score_std', {}).items():
            self.client.log_metric(run_id, 'cv_std.' + key, value)
        for fold in report.get('folds', []):
            for key, value in fold['scores'].items():
                self.client.log_metric(run_id, f"fold_{fold['fold']}.{key}", value)
        if report.get('feature_selection'):
            log_source_selection_metrics(
                self.client, run_id, report['feature_selection'])
            log_feature_count_curve(
                self.client, run_id,
                report['feature_selection'].get('inner_search', {}),
                'feature_selection.final_search')
        self.client.log_artifact(run_id, str(report_path), 'reports')
        self.client.set_terminated(run_id, status='FINISHED')

    def failed(self, run_id):
        self.client.set_terminated(run_id, status='FAILED')

    def publish(self, run_id, output, model_name):
        from mlflow.exceptions import MlflowException
        output = Path(output)
        for name in ('predictor.joblib', 'feature_config.json', 'report.json'):
            self.client.log_artifact(run_id, str(output / name), 'model')
        try:
            self.client.create_registered_model(model_name)
        except MlflowException as error:
            if error.error_code != 'RESOURCE_ALREADY_EXISTS':
                raise
        tags = {'laia.release_id': self.release_id, 'laia.source_sha': self.source_sha,
                'laia.predictor_sha256': hashlib.sha256((output / 'predictor.joblib').read_bytes()).hexdigest(),
                'laia.feature_config_file_sha256': hashlib.sha256((output / 'feature_config.json').read_bytes()).hexdigest(),
                'laia.status': 'candidate'}
        population = json.loads((output / 'report.json').read_text()).get('q4_selection', {}).get('population')
        if population is not None:
            tags['laia.q4_population_sha256'] = population_fingerprint(population)
        version = self.client.create_model_version(
            model_name, f'runs:/{run_id}/model', run_id=run_id, tags=tags)
        if version.status != 'READY':
            raise ValueError('MLflow registration is not ready')
        return {'run_id': run_id, 'model_name': model_name, 'model_version': str(version.version)}


class ExperimentTracking(Tracking):
    """Adapter for the shared engine; only the aggregate winner is registered."""
    def candidate(self, report_path, lineage):
        report = json.loads(Path(report_path).read_text())
        selection = report.get('settings', {}).get('feature_selection')
        parameters = {
            'sampling_seed': report['seed'],
            'experiment_sha256': lineage['experiment_sha256'],
            'settings': json.dumps(report['settings'], sort_keys=True),
        }
        if selection:
            parameters.update(
                feature_selection_policy_sha256=selection['policy_sha256'],
                feature_selection_policy_path=selection['policy_path'],
            )
        run_id = self.start(f"{report['name']}/seed-{report['seed']}", {
            **parameters})
        try:
            for key, value in report.get('scores', {}).items():
                self.client.log_metric(run_id, 'validation.' + key, value)
            for fold in report['folds']:
                for key, value in fold.get('scores', {}).items():
                    self.client.log_metric(run_id, f"outer_{fold['fold']}.{key}", value)
                for trial in fold.get('search', {}).get('candidates', []):
                    selected_k = trial.get('selected_k')
                    curve_prefix = (f"outer_{fold['fold']}.top_{selected_k}"
                                    if selected_k is not None else
                                    f"outer_{fold['fold']}.grid_{trial['index']}")
                    if trial.get('scores'):
                        self.client.log_metric(
                            run_id, curve_prefix + '.macro_f1', trial['scores']['macro_f1'])
                    for inner in trial['folds']:
                        self.client.log_metric(run_id,
                            f"{curve_prefix}.inner_{inner['fold']}.macro_f1",
                            inner['scores']['macro_f1'])
                if fold.get('feature_selection'):
                    log_source_selection_metrics(
                        self.client, run_id, fold['feature_selection'],
                        prefix=f"outer_{fold['fold']}.feature_selection")
                    log_feature_count_curve(
                        self.client, run_id, fold.get('search', {}),
                        f"outer_{fold['fold']}.feature_count_curve")
            self.client.log_artifact(run_id, str(report_path), 'reports')
            if selection:
                self.client.log_artifact(run_id, selection['policy_path'], 'selection/policy')
            self.client.set_terminated(run_id, status='FINISHED' if report['status'] == 'evaluated' else 'FAILED')
        except Exception:
            self.failed(run_id)
            raise
        return run_id

    def winner(self, directory, model_name):
        report = json.loads((Path(directory) / 'report.json').read_text())
        run_id = self.start(report['name'] + '/aggregate-winner', {
            'experiment_sha256': report['experiment_sha256'],
            'final_refit_seed': report['final_refit_seed'], 'refit_rows': report['refit_rows']})
        try:
            self.finish(run_id, report['scores'], Path(directory) / 'report.json')
            if report.get('aggregate_seed_std') is not None:
                self.client.log_metric(run_id, 'sampling_seed_std.macro_f1', report['aggregate_seed_std'])
            for name in ('experiment.json', 'ranking.csv'):
                self.client.log_artifact(run_id, str(Path(directory).parent / name), 'selection')
            selection_summary = Path(directory).parent / 'feature-selection-summary.json'
            if selection_summary.is_file():
                self.client.log_artifact(run_id, str(selection_summary), 'selection')
                details = json.loads(selection_summary.read_text())
                for procedure, values in details.get('procedures', {}).items():
                    for source, frequency in values.get('selected_source_frequency', {}).items():
                        self.client.log_metric(
                            run_id, f'selection_frequency.{procedure}.{source}', frequency)
                    for count, curve in values.get('feature_count_curve', {}).items():
                        self.client.log_metric(
                            run_id, f'selection_curve.{procedure}.top_{count}.macro_f1',
                            curve['mean_macro_f1'])
            if report.get('feature_selection'):
                policy_path = report['feature_selection']['policy_path']
                self.client.log_artifact(run_id, policy_path, 'selection/policy')
            if 'q4_selection' in report:
                self.client.set_tag(run_id, 'laia.q4_selection_evaluated', 'true')
                self.client.set_tag(run_id, 'laia.q4_role', report['q4_selection']['role'])
                for key, value in report['q4_selection']['scores'].items():
                    self.client.log_metric(run_id, 'q4_selection.' + key, value)
                root = Path(directory).parent
                for name in ('q4-comparison.json', 'q4-population.json'):
                    self.client.log_artifact(run_id, str(root / name), 'selection')
                for path in sorted((root / 'finalists').glob('*/report.json')):
                    finalist = json.loads(path.read_text())
                    model = finalist['settings']['model']['name']
                    for key, value in finalist['q4_selection']['scores'].items():
                        self.client.log_metric(run_id, f'finalist.{model}.q4_selection.{key}', value)
                    self.client.log_artifact(run_id, str(path), 'selection/finalists/' + model)
            return self.publish(run_id, directory, model_name)
        except Exception:
            self.failed(run_id)
            raise


Q4_METRIC = 'q4_selection.macro_f1'


def publish_operational(client, experiment, source_sha, release_id, model_name, bundle, q4_report, trusted_report,
                        *, without_q4=False):
    """Register the exact frozen cascade with its available evaluation evidence."""
    from mlflow.exceptions import MlflowException
    from scripts.deployment.release import require, unique_keys

    require(source_sha, r'[0-9a-f]{40}', 'source SHA')
    require(release_id, r'r[1-9][0-9]*-[1-9][0-9]*', 'release ID')
    require(model_name, r'[A-Za-z0-9_.-]{1,128}', 'MLflow model name')
    require(trusted_report, r'[0-9a-f]{64}', 'candidate report checksum')
    bundle = Path(bundle)
    if bundle.is_symlink() or not bundle.is_dir():
        raise ValueError('Expected a regular candidate directory')
    if without_q4:
        if q4_report is not None:
            raise ValueError('Direct registration cannot include a Q4 report')
    else:
        if q4_report is None:
            raise ValueError('A complete Q4 evaluation of this candidate is required')
        q4_report = Path(q4_report)
        if q4_report.is_symlink() or not q4_report.is_file():
            raise ValueError('Expected a regular Q4 report')
    files = ('cascade.joblib', 'feature_config.json', 'report.json', 'airport_timezones.csv', 'bundle.json')
    for name in files:
        path = bundle / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('Operational candidate contains missing or nonregular files')
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    if digest(bundle / 'report.json') != trusted_report:
        raise ValueError('Operational candidate report checksum mismatch')
    report = json.loads((bundle / 'report.json').read_text(), object_pairs_hook=unique_keys)
    if (digest(bundle / 'cascade.joblib') != report['model_sha256']
            or digest(bundle / 'feature_config.json') != report['feature_config_file_sha256']
            or digest(bundle / 'airport_timezones.csv') != report['airport_timezone_sha256']):
        raise ValueError('Operational candidate checksum mismatch')
    if not without_q4:
        q4 = json.loads(q4_report.read_text(), object_pairs_hook=unique_keys)
        if (q4.get('scope') != 'q4_inference_only'
                or q4.get('trusted_candidate_report_sha256') != trusted_report
                or q4.get('model_sha256') != report['model_sha256']):
            raise ValueError('A complete Q4 evaluation of this candidate is required')
        score, count = q4['scores']['macro_f1'], q4['scores']['count']
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 1:
            raise ValueError('Invalid Q4 macro-F1')
        if type(count) is not int or count < 1:
            raise ValueError('Invalid Q4 evaluation count')
        archives = q4['source_sha256']
        if not isinstance(archives, dict) or len(archives) != 3:
            raise ValueError('Q4 source evidence must identify three archives')
        sources = {}
        for path, checksum in archives.items():
            if not isinstance(path, str):
                raise ValueError('Invalid Q4 archive path')
            require(checksum, r'[0-9a-f]{64}', 'Q4 archive checksum')
            sources[Path(path).name] = checksum
        if len(sources) != 3:
            raise ValueError('Q4 source evidence must identify three distinct archives')
    tracker = Tracking(client, experiment, source_sha, release_id)
    run_id = tracker.start('operational-cascade', {'candidate_report_sha256': trusted_report})
    try:
        for name in files:
            client.log_artifact(run_id, str(bundle / name), 'model')
        if not without_q4:
            client.log_artifact(run_id, str(q4_report), 'reports')
            client.log_metric(run_id, Q4_METRIC, score)
        try:
            client.create_registered_model(model_name)
        except MlflowException as error:
            if error.error_code != 'RESOURCE_ALREADY_EXISTS':
                raise
        tags = {'laia.release_id': release_id, 'laia.source_sha': source_sha,
                'laia.predictor_sha256': report['model_sha256'],
                'laia.feature_config_file_sha256': report['feature_config_file_sha256'],
                'laia.q4_evaluated': 'false' if without_q4 else 'true',
                'laia.status': 'candidate'}
        if not without_q4:
            tags['laia.q4_population_sha256'] = population_fingerprint(sources)
        version = client.create_model_version(model_name, f'runs:/{run_id}/model', run_id=run_id, tags=tags)
        if version.status != 'READY':
            raise ValueError('MLflow registration is not ready')
        client.set_terminated(run_id, status='FINISHED')
    except Exception:
        tracker.failed(run_id)
        raise
    return {'run_id': run_id, 'model_name': model_name, 'model_version': str(version.version)}


def population_fingerprint(population):
    return hashlib.sha256(json.dumps(population, sort_keys=True).encode()).hexdigest()


def compare_with_production(client, reference):
    """Describe why the staged model should not replace the deployed one, or return None.

    Q4 already influenced model selection, so this flags a likely regression
    rather than proving an unbiased difference. It never blocks: a first
    deployment (no `production` alias) returns None, and a comparison that
    cannot be made is reported as a message too.
    """
    name, version = reference['model_name'], reference['model_version']
    staged = client.get_model_version(name, version)
    try:
        deployed = client.get_model_version_by_alias(name, 'production')
    except Exception as error:  # an MlflowException; duck-typed so the optional client is not imported here
        if getattr(error, 'error_code', None) != 'RESOURCE_DOES_NOT_EXIST':
            raise
        return None
    if deployed.version == staged.version:
        return None
    staged_metrics = client.get_run(staged.run_id).data.metrics
    deployed_metrics = client.get_run(deployed.run_id).data.metrics
    staged_score = staged_metrics.get('test.macro_f1', staged_metrics.get(Q4_METRIC))
    deployed_score = deployed_metrics.get('test.macro_f1', deployed_metrics.get(Q4_METRIC))
    if staged_score is None or deployed_score is None:
        return f'Cannot compare staged version {staged.version} with deployed version {deployed.version}: a run has no {Q4_METRIC} metric'
    if staged.tags.get('laia.q4_population_sha256') != deployed.tags.get('laia.q4_population_sha256'):
        return (f'Cannot compare staged version {staged.version} with deployed version {deployed.version}: '
                'they were scored on a different Q4 population')
    if staged_score < deployed_score:
        return (f'Staged model version {staged.version} scored Q4 macro-F1 {staged_score:.4f}, below the deployed '
                f'version {deployed.version} at {deployed_score:.4f}')
    return None


def admitted_version(client, candidate_path, staged_path, repository):
    """The MLflow version of an exact model/image release that passed the release chain."""
    from scripts.deployment.release import chain, load
    candidate, raw = load(candidate_path)
    staged, _ = load(staged_path)
    chain(candidate, staged, raw, repository, candidate['source']['tree'], staged['staging_run_id'])
    reference = candidate['training']['mlflow']
    version = client.get_model_version(reference['model_name'], reference['model_version'])
    expected = {'laia.release_id': candidate['release_id'],
                'laia.source_sha': candidate['source']['sha'],
                'laia.predictor_sha256': candidate['training']['model_sha256']}
    if 'feature_config_sha256' in candidate['training']:
        expected['laia.feature_config_file_sha256'] = candidate['training']['feature_config_sha256']
    if (version.status != 'READY' or version.run_id != reference['run_id']
            or any(version.tags.get(k) != v for k, v in expected.items())):
        raise ValueError('MLflow model version does not match the admitted release')
    return candidate, staged, version


def approve_staging(client, candidate_path, staged_path, repository):
    """Only a successful, admitted exact model/image release may move the alias."""
    candidate, staged, version = admitted_version(client, candidate_path, staged_path, repository)
    for key, value in {'laia.image': candidate['serving']['image'],
                       'laia.staging_run_id': staged['staging_run_id'],
                       'laia.status': 'staging-approved'}.items():
        client.set_model_version_tag(version.name, version.version, key, value)
    client.set_registered_model_alias(version.name, 'staging', version.version)


def approve_production(client, candidate_path, staged_path, repository):
    """Mark the exact release that was rolled out, so later releases compare against it."""
    _, _, version = admitted_version(client, candidate_path, staged_path, repository)
    client.set_model_version_tag(version.name, version.version, 'laia.status', 'production-deployed')
    client.set_registered_model_alias(version.name, 'production', version.version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('check', 'approve-staging', 'warn-regression', 'approve-production',
                                               'register-operational'))
    parser.add_argument('--require-policy', action='store_true')
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--staging', type=Path)
    parser.add_argument('--repository')
    parser.add_argument('--q4-report', type=Path)
    parser.add_argument('--without-q4', action='store_true')
    parser.add_argument('--trusted-report')
    parser.add_argument('--source-sha')
    parser.add_argument('--release-id')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.operation == 'check':
        if args.require_policy:
            selection_policy()
        check_connection()
    elif args.operation == 'register-operational':
        if not all((args.candidate, args.trusted_report, args.source_sha, args.release_id,
                    args.output, os.environ.get('MLFLOW_EXPERIMENT_NAME'), os.environ.get('MLFLOW_MODEL_NAME'))):
            parser.error('Operational registration requires candidate, identities, output and MLflow names')
        reference = publish_operational(
            client_from_env(), os.environ['MLFLOW_EXPERIMENT_NAME'], args.source_sha, args.release_id,
            os.environ['MLFLOW_MODEL_NAME'], args.candidate, args.q4_report, args.trusted_report,
            without_q4=args.without_q4)
        args.output.write_text(json.dumps(reference, sort_keys=True) + '\n')
    elif args.operation == 'warn-regression':
        if not args.candidate:
            parser.error('Comparison requires candidate')
        from scripts.deployment.release import load
        try:
            reference = load(args.candidate)[0]['training']['mlflow']
            message = compare_with_production(client_from_env(), reference)
        except Exception as error:  # a warning-only check must not stop the deployment
            message = f'Could not compare the staged model with the deployed model: {type(error).__name__}'
        if message:
            print(f'::warning title=Staged model not better than deployed model::{message}')
        else:
            print('Staged model is not worse than the deployed model')
    else:
        if not all((args.candidate, args.staging, args.repository)):
            parser.error('Approval requires candidate, staging and repository')
        approve = approve_staging if args.operation == 'approve-staging' else approve_production
        approve(client_from_env(), args.candidate, args.staging, args.repository)
        print('Exact release approved in MLflow')


if __name__ == '__main__':
    main()
