"""Keep descriptive evidence independent of staged model selection."""
import ast
import json
import os
from pathlib import Path

import pandas as pd
import pytest


def test_notebook_preserves_descriptive_study_without_top_k_selection():
    notebook = json.loads(Path('notebooks/01_flight_feature_analysis.ipynb').read_text())
    sources = [''.join(cell['source']) for cell in notebook['cells']]
    source = '\n'.join(sources)
    for cell, text in zip(notebook['cells'], sources):
        if cell['cell_type'] == 'code':
            ast.parse(text)
    assert 'configs/training/compact.json' in source
    assert 'build_policy_artifact' not in source
    assert 'FEATURE_DECISIONS' not in source
    assert 'feature-selection-policy.json' not in source
    for marker in ('feature_distributions(', 'feature_evidence(', 'Spearman',
                   'Cramer', 'Kruskal', 'encoding-diagnostics.json',
                   'feature-evidence.json', 'export_finalists('):
        assert marker.lower() in source.lower()
    assert source.index('feature_distributions(') < source.index('Spearman')
    assert source.index('Spearman') < source.index('export_finalists(')


def test_projections_remain_training_only_exploration():
    notebook = json.loads(Path('notebooks/01_flight_feature_analysis.ipynb').read_text())
    study = next(cell for cell in notebook['cells'] if cell.get('id') == 'exploratory-projections-code')
    source = ''.join(study['source'])
    assert 'training_display[:projection_n]' in source and 'y_train[:projection_n]' in source
    assert 'fit_transform(projection_matrix, projection_labels)' in source
    assert '2022_training_only_exploratory_not_model_selection' in source


@pytest.mark.parametrize('override', [False, True])
def test_notebook_defaults_to_dvc_and_forwards_lineage_without_implicit_pull(tmp_path, monkeypatch, override):
    from laia_flights.data import dvc_inputs
    from laia_flights.features import load_config
    from scripts.training import local_finalists

    notebook = json.loads(Path('notebooks/01_flight_feature_analysis.ipynb').read_text())
    paths = [tmp_path / '2022.zip', tmp_path / '2023.zip']
    provenance = dict(archives=[dict(partition='2022-01'), dict(partition='2023-01')])
    calls = []
    def resolve(repository, *, pull=False):
        assert repository == tmp_path and pull is False and not override
        calls.append('dvc')
        return paths, provenance
    monkeypatch.setattr(dvc_inputs, 'development_inputs', resolve)
    if override:
        monkeypatch.setenv('LAIA_NOTEBOOK_INPUTS', json.dumps([str(path) for path in paths]))
    else:
        monkeypatch.delenv('LAIA_NOTEBOOK_INPUTS', raising=False)
    source = next(''.join(cell['source']) for cell in notebook['cells']
                  if "override = os.environ.get('LAIA_NOTEBOOK_INPUTS')" in ''.join(cell['source']))
    namespace = dict(os=os, json=json, Path=Path, pd=pd, ROOT=tmp_path, config=load_config(),
                     display=lambda *args: None,
                     split_for_date=lambda day, config: 'train' if day.startswith('2022') else 'validation')
    exec(source.split('sampling_config =')[0], namespace)
    assert namespace['paths'] == (paths if override else paths[:1])
    assert calls == ([] if override else ['dvc'])
    def export(files, output, config, features, **options):
        assert files == paths
        assert options == (dict(resume=False) if override else dict(resume=False, data_provenance=provenance))
        return dict(finalists=[])
    monkeypatch.setattr(local_finalists, 'export_finalists', export)
    monkeypatch.setattr(local_finalists, 'local_plan', lambda *args: (None, [], 0))
    namespace.update(OUTPUT_DIR=tmp_path, RESUME_TRAINING=False,
                     experiment=dict(models=[], validation={}))
    source = next(''.join(cell['source']) for cell in notebook['cells']
                  if cell.get('id') == 'export-local-finalists')
    exec(source, namespace)
