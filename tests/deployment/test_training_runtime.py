"""Opt-in exact isolated Delivery copy/import acceptance in its CPU image."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_isolated_delivery_runtime_imports_and_preflights_all_models(tmp_path):
    if os.environ.get('LAIA_BUILD_MODEL_RUNTIME') != '1':
        pytest.skip('Opt-in owned local training image build')
    for name in ('requirements.txt', 'requirements-experiments.txt', 'requirements-tracking.txt'):
        shutil.copyfile(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / 'laia_flights', tmp_path / 'laia_flights',
                    ignore=shutil.ignore_patterns('__pycache__'))
    scripts = tmp_path / 'scripts'
    scripts.mkdir()
    shutil.copyfile(ROOT / 'scripts/__init__.py', scripts / '__init__.py')
    for context, names in {
        'data': ['__init__.py', 'download_bts.py'],
        'training': ['__init__.py', 'train_flights.py', 'run_experiments.py', 'delivery.py'],
        'tracking': ['__init__.py', 'mlflow_tracking.py'],
    }.items():
        (scripts / context).mkdir()
        for name in names:
            shutil.copyfile(ROOT / 'scripts' / context / name, scripts / context / name)
    (tmp_path / 'configs/training').mkdir(parents=True)
    shutil.copyfile(ROOT / 'configs/flight_features.json', tmp_path / 'configs/flight_features.json')
    for name in ('schema.json', 'baseline_delivery.json'):
        shutil.copyfile(ROOT / 'configs/training' / name, tmp_path / 'configs/training' / name)
    image = 'laia-stage6-training:' + uuid.uuid4().hex
    try:
        subprocess.run(['docker', 'build', '--file', str(ROOT / 'deploy/training/Dockerfile'),
                        '--tag', image, str(tmp_path)], check=True, timeout=600)
        prefix = ['docker', 'run', '--rm', '--network', 'none', '--read-only',
                  '--user', f'{os.getuid()}:{os.getgid()}', '--cpus', '1', '--memory', '1g',
                  '--pids-limit', '256', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
                  '-e', 'HOME=/tmp', '-e', 'PYTHONPATH=/work', '-v', f'{tmp_path}:/work:ro', image]
        result = subprocess.run([*prefix, 'python', '-m', 'scripts.training.delivery',
            '--training-config', 'configs/training/baseline_delivery.json', '--dry-run'],
            check=True, capture_output=True, text=True, timeout=60)
        plan = json.loads(result.stdout)
        assert plan['total_fits_upper_bound'] == 26 and plan['refits'] == 1
        code = """from mlflow import MlflowClient
from laia_flights.models.registry import MODEL_NAMES, make_classifier
from scripts.training.delivery import delivery_config
from laia_flights.features import load_config
config = delivery_config('configs/training/baseline_delivery.json', load_config())
assert len(MODEL_NAMES) == 17
for name in MODEL_NAMES:
    make_classifier(name, {}, 42)
print('all-model CPU training imports ready')
"""
        result = subprocess.run([*prefix, 'python', '-c', code],
                                check=True, capture_output=True, text=True, timeout=60)
        assert 'all-model CPU training imports ready' in result.stdout
    finally:
        result = subprocess.run(['docker', 'image', 'inspect', image], capture_output=True)
        if result.returncode == 0:
            subprocess.run(['docker', 'image', 'rm', image], check=True, timeout=60)
