"""Trusted legacy import paths and contextual runtime packaging acceptance."""
import ast
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys

import joblib
import pytest

from laia_flights.features import load_config
from laia_flights.models.predictor import FlightPredictor
from laia_flights.models.registry import (DenseInput, FisherLDA, LightGBMClassifier,
    MahalanobisCentroid, MinimumDistanceCentroid, MODEL_NAMES, XGBoostClassifier)
from laia_flights.training.configuration import ResearchRepresentation, configurations, fit_research
from laia_flights.training.representations import FeatureRepresentation
from scripts.deployment.prepare_build_context import prepare_context
from tests.models import test_research_experiments
from tests.fixed_config import load_fixed_experiment_config

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('name', sorted(MODEL_NAMES))
def test_legacy_flight_artifact_paths_load_in_recursive_runtime_context(name, tmp_path, monkeypatch):
    rows, labels = test_research_experiments.data.__wrapped__()
    config = load_fixed_experiment_config('configs/training/all_models.json')
    config['models'] = [{'name': name, 'parameters': {}}]
    config['features']['drop_sources'] = ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'FL_DATE', 'CRS_DEP_TIME']
    config['representations'] = [dict(kind='pca', scope='numeric', components=2)]
    settings = next(configurations(config, load_config()))
    model = fit_research(rows[:216], labels[:216], settings)
    expected = list(model.predict(rows[216:222]))
    legacy = {
        FlightPredictor: 'laia_flights.model',
        FeatureRepresentation: 'laia_flights.experiments',
        ResearchRepresentation: 'laia_flights.research',
        **{classifier: 'laia_flights.research_models' for classifier in
           (DenseInput, FisherLDA, LightGBMClassifier, MahalanobisCentroid,
            MinimumDistanceCentroid, XGBoostClassifier)},
    }
    path = tmp_path / 'trusted-legacy-flight.joblib'
    with monkeypatch.context() as patch:
        for cls, module in legacy.items():
            patch.setattr(cls, '__module__', module)
        joblib.dump(model, path)
    # Never load the retired historical Iris binary; this is a fresh flight fixture.
    restored = joblib.load(path)
    assert list(restored.predict(rows[216:222])) == expected
    config_path = tmp_path / 'feature_config.json'
    config_path.write_text(json.dumps(model.config))
    context = prepare_context(tmp_path / 'context', path, config_path=config_path)
    (context / 'input.json').write_text(json.dumps(rows[216:222]))
    code = """import json, joblib
from laia_flights.serving.api import create_app
model = joblib.load('model_data/model.pkl')
rows = json.load(open('input.json'))
response = create_app(model).test_client().post('/classify', json={'instances': rows})
assert response.status_code == 200
print(json.dumps(response.json['classifications']))
"""
    result = subprocess.run([sys.executable, '-c', code], cwd=context, capture_output=True,
                            text=True, check=True, timeout=60)
    assert json.loads(result.stdout.strip()) == expected
    assert (context / 'laia_flights/models/registry.py').is_file()
    assert not (context / 'scripts').exists()
    assert not (context / 'docs').exists()


def test_notebook_imports_remain_available_without_running_its_study():
    notebook = json.loads((ROOT / 'notebooks/01_flight_feature_analysis.ipynb').read_text())
    imports = []
    for cell in notebook['cells']:
        if cell['cell_type'] != 'code':
            continue
        for node in ast.parse(''.join(cell['source'])).body:
            if isinstance(node, ast.ImportFrom) and node.module.startswith(('laia_flights', 'scripts')):
                imports.append(node)
    namespace = {}
    module = ast.Module(body=imports, type_ignores=[])
    exec(compile(module, '<notebook-import-compatibility>', 'exec'), namespace)
    assert 'feature_evidence' in namespace and 'sha256' in namespace
    assert 'evaluate' not in namespace
    for path in ('laia_flights/eda_plots.py', 'laia_flights/feature_study.py',
                 'laia_flights/evaluation.py', 'scripts/download_bts.py'):
        assert not (ROOT / path).exists()


def test_only_generated_flight_model_path_remains():
    for path in ('app.py', 'train.py', 'test_api.py', 'scripts/train_fixture_model.py', 'model_data/model.pkl'):
        assert not (ROOT / path).exists()
    assert 'COPY model_data/model.pkl model_data/model.pkl' in (ROOT / 'Dockerfile').read_text()


def test_isolated_frozen_training_workspace_has_every_contextual_import(tmp_path):
    work = tmp_path / 'training'
    work.mkdir()
    shutil.copytree(ROOT / 'laia_flights', work / 'laia_flights',
                    ignore=shutil.ignore_patterns('__pycache__'))
    scripts = work / 'scripts'
    scripts.mkdir()
    shutil.copyfile(ROOT / 'scripts/__init__.py', scripts / '__init__.py')
    for context, files in {
        'data': ['__init__.py', 'download_bts.py'],
        'training': ['__init__.py', 'train_flights.py', 'train_candidates.py'],
        'tracking': ['__init__.py', 'mlflow_tracking.py'],
    }.items():
        (scripts / context).mkdir()
        for name in files:
            shutil.copyfile(ROOT / 'scripts' / context / name, scripts / context / name)
    (work / 'configs').mkdir()
    shutil.copyfile(ROOT / 'configs/flight_features.json', work / 'configs/flight_features.json')
    result = subprocess.run([sys.executable, '-c',
        "from scripts.training.train_candidates import candidate_specs; "
        "from scripts.tracking.mlflow_tracking import selection_policy; "
        "from laia_flights.features import load_config; "
        "assert candidate_specs(selection_policy()) == [('categorical_robust', 'logistic')]; "
        "assert load_config()['active_profile'] == 'categorical_robust'"],
        cwd=work, env=dict(os.environ, PYTHONPATH=str(work)), capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
