"""Opt-in all-family inference in the actual CPU serving image, no publication."""
import json
import os
from pathlib import Path
import subprocess
import uuid

import joblib
import pytest

from laia_flights.features import load_config
from laia_flights.models.registry import MODEL_NAMES
from laia_flights.training.configuration import configurations, fit_research
from scripts.deployment.prepare_build_context import prepare_context
from tests.models.test_research_experiments import data
from tests.fixed_config import load_fixed_experiment_config

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def runtime_image(tmp_path_factory):
    image = os.environ.get('LAIA_MODEL_RUNTIME_IMAGE')
    build = os.environ.get('LAIA_BUILD_MODEL_RUNTIME') == '1'
    if not image and not build:
        pytest.skip('Opt-in existing serving image or owned local runtime build')
    if image:
        yield image
        return
    directory = tmp_path_factory.mktemp('all-model-runtime-build')
    # The fixture CLI supplies the same trusted minimal flight model used by CI.
    subprocess.run([os.sys.executable, '-m', 'scripts.fixtures.train_flight_fixture',
                    '--output', str(directory / 'model.pkl')], cwd=ROOT, check=True)
    context = prepare_context(directory / 'context', directory / 'model.pkl')
    image = 'laia-stage6:' + uuid.uuid4().hex
    try:
        subprocess.run(['docker', 'build', '--tag', image, str(context)],
                       check=True, timeout=600)
        yield image
    finally:
        result = subprocess.run(['docker', 'image', 'inspect', image], capture_output=True)
        if result.returncode == 0:
            subprocess.run(['docker', 'image', 'rm', image], check=True, timeout=60)


@pytest.mark.parametrize('name', sorted(MODEL_NAMES))
def test_all_model_families_load_and_classify_in_actual_image(runtime_image, tmp_path, name):
    rows, labels = data.__wrapped__()
    config = load_fixed_experiment_config('configs/training/all_models.json')
    config['models'] = [dict(name=name, parameters={}, search=dict(enabled=False, param_grid={}))]
    config['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME']
    config['representations'] = [dict(kind='pca', scope='numeric', components=2)]
    model = fit_research(rows[:216], labels[:216], next(configurations(config, load_config())))
    joblib.dump(model, tmp_path / 'predictor.joblib')
    (tmp_path / 'config.json').write_text(json.dumps(model.config))
    inputs = [rows[216], rows[217], dict(rows[218], ORIGIN='ZZZ')]
    (tmp_path / 'inputs.json').write_text(json.dumps(inputs))
    # Only these synthetic fixture files must be readable by the image's UID10001.
    tmp_path.chmod(0o755)
    for path in (tmp_path / 'predictor.joblib', tmp_path / 'config.json', tmp_path / 'inputs.json'):
        path.chmod(0o644)
    code = """import json, joblib
from laia_flights.serving.api import create_app
model = joblib.load('/fixtures/predictor.joblib')
rows = json.load(open('/fixtures/inputs.json'))
config = json.load(open('/fixtures/config.json'))
client = create_app(model, config).test_client()
batch = client.post('/classify', json={'instances': rows})
assert batch.status_code == 200
single = [client.post('/classify', json={'instances': [r]}).json['classifications'][0] for r in rows]
assert batch.json['classifications'] == single
assert client.post('/classify', json={'instances': [{}]}).json == {'classifications': ['on_time']}
print(json.dumps(batch.json['classifications']))
"""
    result = subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--read-only',
        '--tmpfs', '/tmp:rw,noexec,nosuid,size=64m,mode=1777',
        '--cpus', '1', '--memory', '1g', '--pids-limit', '256', '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges', '--volume', f'{tmp_path}:/fixtures:ro',
        '--entrypoint', 'python', runtime_image, '-c', code],
        check=True, text=True, capture_output=True, timeout=90)
    assert json.loads(result.stdout.strip()) == list(model.predict(inputs))
