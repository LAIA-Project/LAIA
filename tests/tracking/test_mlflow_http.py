"""Real HTTP authentication/path checks and optional actual MLflow roundtrip."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time

import pytest
import requests

from scripts.tracking.mlflow_tracking import Tracking, approve_staging, check_connection, client_from_env
from scripts.training.train_candidates import train_candidates
from laia_flights.features import load_config
import tests.tracking.test_mlflow_pipeline as test_mlflow_pipeline
from tests.fixed_config import load_fixed_experiment_config
@pytest.fixture
def training_input(tmp_path, monkeypatch):
    return test_mlflow_pipeline.training_input.__wrapped__(tmp_path, monkeypatch)


def test_preflight_uses_authenticated_post_at_the_configured_prefix(monkeypatch):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = self.rfile.read(int(self.headers['Content-Length']))
            received.append((self.path, self.headers.get('Authorization'), json.loads(payload)))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"experiments":[]}')

        def log_message(self, *args):pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv('MLFLOW_TRACKING_URI', f'http://127.0.0.1:{server.server_port}/mlflow')
    monkeypatch.setenv('MLFLOW_TRACKING_USERNAME', 'test-admin')
    monkeypatch.setenv('MLFLOW_TRACKING_PASSWORD', 'synthetic-fixture')
    try:
        check_connection()
    finally:
        server.shutdown();thread.join();server.server_close()
    assert received == [('/mlflow/api/2.0/mlflow/experiments/search',
                         'Basic ' + base64.b64encode(b'test-admin:synthetic-fixture').decode(), {'max_results': 1})]


def test_preflight_reports_auth_failure_without_response_secrets(monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(401);self.end_headers();self.wfile.write(b'sensitive-response-sentinel')
        def log_message(self, *args):pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True);thread.start()
    monkeypatch.setenv('MLFLOW_TRACKING_URI', f'http://127.0.0.1:{server.server_port}/mlflow')
    monkeypatch.setenv('MLFLOW_TRACKING_USERNAME', 'test-admin')
    monkeypatch.setenv('MLFLOW_TRACKING_PASSWORD', 'synthetic-fixture')
    try:
        with pytest.raises(RuntimeError, match='HTTP 401') as error:
            check_connection()
        assert 'sensitive-response-sentinel' not in str(error.value)
        assert 'synthetic-fixture' not in str(error.value)
    finally:
        server.shutdown();thread.join();server.server_close()


def test_operational_registration_requires_matching_bundle_and_full_q4(tmp_path):
    pytest.importorskip('mlflow')
    from types import SimpleNamespace
    from scripts.tracking.mlflow_tracking import publish_operational

    bundle = tmp_path / 'bundle'
    bundle.mkdir()
    for name in ('cascade.joblib', 'feature_config.json', 'airport_timezones.csv', 'bundle.json'):
        (bundle / name).write_bytes(name.encode())
    digest = lambda name: hashlib.sha256((bundle / name).read_bytes()).hexdigest()
    report = {'model_sha256': digest('cascade.joblib'), 'feature_config_file_sha256': digest('feature_config.json'),
              'airport_timezone_sha256': digest('airport_timezones.csv')}
    (bundle / 'report.json').write_text(json.dumps(report))
    trusted = digest('report.json')
    q4 = tmp_path / 'q4.json'
    q4_data = {
        'scope': 'q4_inference_only', 'trusted_candidate_report_sha256': trusted,
        'model_sha256': report['model_sha256'],
        'scores': {'macro_f1': 0.4, 'count': 12},
        'source_sha256': {f'/data/{month}.zip': str(month)[-1] * 64 for month in (10, 11, 12)},
    }
    q4.write_text(json.dumps(q4_data))

    class Client:
        def __init__(self):
            self.artifacts, self.metrics, self.tags, self.terminated = [], [], {}, []
        def get_experiment_by_name(self, _name):
            return SimpleNamespace(experiment_id='1')
        def create_run(self, _experiment, tags):
            return SimpleNamespace(info=SimpleNamespace(run_id='a' * 32))
        def log_param(self, *_args):
            pass
        def log_artifact(self, _run, path, group):
            self.artifacts.append((Path(path).name, group))
        def log_metric(self, _run, name, value):
            self.metrics.append((name, value))
        def create_registered_model(self, _name):
            pass
        def create_model_version(self, _name, _source, run_id, tags):
            self.tags = tags
            return SimpleNamespace(status='READY', version='3')
        def set_terminated(self, _run, status):
            self.terminated.append(status)

    client = Client()
    reference = publish_operational(client, 'experiment', 'b' * 40, 'r123-1', 'cascade',
                                    bundle, q4, trusted)
    assert reference == {'run_id': 'a' * 32, 'model_name': 'cascade', 'model_version': '3'}
    assert ('cascade.joblib', 'model') in client.artifacts
    assert client.metrics == [('q4_selection.macro_f1', 0.4)]
    assert client.tags['laia.predictor_sha256'] == report['model_sha256']
    assert client.terminated == ['FINISHED']
    q4_data['model_sha256'] = '0' * 64
    q4.write_text(json.dumps(q4_data))
    with pytest.raises(ValueError, match='evaluation of this candidate'):
        publish_operational(Client(), 'experiment', 'b' * 40, 'r123-1', 'cascade', bundle, q4, trusted)
    q4_data['model_sha256'] = report['model_sha256']
    q4_data['scores']['count'] = 0
    q4.write_text(json.dumps(q4_data))
    with pytest.raises(ValueError, match='evaluation count'):
        publish_operational(Client(), 'experiment', 'b' * 40, 'r123-1', 'cascade', bundle, q4, trusted)
    q4_data['scores']['count'] = 12
    q4_data['source_sha256']['/data/10.zip'] = 'invalid'
    q4.write_text(json.dumps(q4_data))
    with pytest.raises(ValueError, match='archive checksum'):
        publish_operational(Client(), 'experiment', 'b' * 40, 'r123-1', 'cascade', bundle, q4, trusted)
    q4_data['source_sha256']['/data/10.zip'] = '0' * 64
    q4.write_text(json.dumps(q4_data))
    (bundle / 'cascade.joblib').write_bytes(b'tampered')
    with pytest.raises(ValueError, match='checksum mismatch'):
        publish_operational(client, 'experiment', 'b' * 40, 'r123-1', 'cascade', bundle, q4, trusted)


@pytest.fixture
def mlflow_server(tmp_path, monkeypatch):
    if os.environ.get('LAIA_TEST_MLFLOW') != '1':pytest.skip('Opt-in actual temporary MLflow server')
    pytest.importorskip('mlflow')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0));port=sock.getsockname()[1]
    uri = f'http://127.0.0.1:{port}/mlflow'
    monkeypatch.setenv('MLFLOW_TRACKING_URI', uri)
    monkeypatch.setenv('MLFLOW_TRACKING_USERNAME', 'synthetic-admin')
    monkeypatch.setenv('MLFLOW_TRACKING_PASSWORD', 'synthetic-fixture')
    monkeypatch.setenv('MLFLOW_HTTP_REQUEST_TIMEOUT', '5')
    monkeypatch.setenv('MLFLOW_HTTP_REQUEST_MAX_RETRIES', '1')
    with (tmp_path / 'server.log').open('w') as log:
        process = subprocess.Popen([sys.executable, '-m', 'mlflow', 'server', '--host=127.0.0.1',
            f'--port={port}', '--workers=1', '--static-prefix=/mlflow', '--serve-artifacts',
            f'--backend-store-uri=sqlite:///{tmp_path}/tracking.db',
            f'--artifacts-destination={tmp_path}/artifacts'], stdout=log, stderr=log,
            env=dict(os.environ, MLFLOW_DISABLE_AGENT_HINT='1'), start_new_session=True)
        try:
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                if process.poll() is not None:pytest.fail('MLflow startup failed; inspect temporary server log')
                try:
                    if requests.get(uri+'/health', timeout=1).status_code==200:break
                except requests.RequestException:pass
                time.sleep(.2)
            else:pytest.fail('Temporary MLflow startup timed out')
            yield uri
        finally:
            import signal
            os.killpg(process.pid, signal.SIGTERM);process.wait(timeout=15)


def test_actual_server_logging_artifact_roundtrip_registration_and_staging(mlflow_server, tmp_path, training_input):
    check_connection()
    client=client_from_env()
    tracker=Tracking(client, 'synthetic-development', 'a'*40, 'r123-1')
    path,_=training_input
    output=tmp_path/'run'
    result=train_candidates([path], output, load_config(), test_mlflow_pipeline.POLICY,
                            tracker, 'flight-delay-model', 200)
    reference=result['mlflow']
    downloaded=client.download_artifacts(reference['run_id'], 'model/predictor.joblib', str(tmp_path/'download'))
    assert Path(downloaded).read_bytes()==(output/'predictor.joblib').read_bytes()
    candidate,staged,_=test_mlflow_pipeline.release_files(tmp_path)
    candidate['training']['mlflow']=reference
    candidate['training']['model_sha256']=result['predictor_sha256']
    raw=json.dumps(candidate).encode()
    staged['previous_sha256']=hashlib.sha256(raw).hexdigest()
    (tmp_path/'candidate.json').write_bytes(raw)
    (tmp_path/'staging.json').write_text(json.dumps(staged))
    approve_staging(client,tmp_path/'candidate.json',tmp_path/'staging.json','LAIA-Project/LAIA')
    assert client.get_model_version_by_alias(reference['model_name'],'staging').version==reference['model_version']
    assert client.get_run(reference['run_id']).data.metrics['validation.macro_f1']>=0


def test_actual_server_shared_nested_engine_registers_only_exact_winner(
        mlflow_server, tmp_path, monkeypatch):
    from scripts.tracking.mlflow_tracking import ExperimentTracking
    from scripts.training.delivery import train_delivery
    import tests.training.test_chronological_training

    population = tests.training.test_chronological_training.population.__wrapped__()
    tests.training.test_chronological_training.inject_population(monkeypatch, population)
    config = load_fixed_experiment_config('configs/training/logistic_feature_grid.json')
    config['features'].update(date_encodings=['categorical'], clock_encodings=['categorical'],
                              numeric_scalers=['robust'])
    config['validation'].update(seeds=[42, 43], classifier_seed=7, final_refit_seed=19)
    config['resources']['max_fits'] = 100
    config['models'][0]['search'] = dict(enabled=True, param_grid={'C': [.1, 1]})
    config['export_models'] = True
    client = client_from_env()
    monkeypatch.setenv('LAIA_SOURCE_SHA', 'a' * 40)
    tracker = ExperimentTracking(client, 'synthetic-shared-engine', 'a' * 40, 'r123-1')
    report = train_delivery([], tmp_path / 'unified', config, load_config(),
                            tracker, 'synthetic-unified')
    result = json.loads((tmp_path / 'unified/summary.json').read_text())
    assert result['status'] == 'completed' and report['status'] == 'refitted'
    assert result['models_published']
    reference = result['mlflow']
    runs = client.search_runs([tracker.experiment_id])
    assert len(runs) == 3
    assert all(run.info.status == 'FINISHED' for run in runs)
    versions = client.search_model_versions("name = 'synthetic-unified'")
    assert len(versions) == 1 and versions[0].run_id == reference['run_id']
    assert versions[0].tags['laia.predictor_sha256'] == result['refit']['predictor_sha256']
    from laia_flights.features import fingerprint
    exported = json.loads((tmp_path / 'unified/selected/feature_config.json').read_text())
    assert client.get_run(reference['run_id']).data.params['config_sha256'] == fingerprint(exported)
    assert any('outer_1.grid_0.inner_1.macro_f1' in run.data.metrics for run in runs)
    downloaded = client.download_artifacts(reference['run_id'], 'model/predictor.joblib',
                                           str(tmp_path / 'unified-download'))
    assert Path(downloaded).read_bytes() == (tmp_path / 'unified/selected/predictor.joblib').read_bytes()
    assert Path(downloaded).read_bytes() == (tmp_path / 'unified/predictor.joblib').read_bytes()
    candidate, staged, _ = test_mlflow_pipeline.release_files(tmp_path)
    candidate['training'].update(mlflow=reference, model_sha256=report['predictor_sha256'],
        feature_config_sha256=hashlib.sha256((tmp_path / 'unified/feature_config.json').read_bytes()).hexdigest())
    raw = json.dumps(candidate).encode()
    staged['previous_sha256'] = hashlib.sha256(raw).hexdigest()
    (tmp_path / 'candidate.json').write_bytes(raw)
    (tmp_path / 'staging.json').write_text(json.dumps(staged))
    approve_staging(client, tmp_path / 'candidate.json', tmp_path / 'staging.json', 'LAIA-Project/LAIA')
    assert client.get_model_version_by_alias(reference['model_name'], 'staging').version == reference['model_version']
