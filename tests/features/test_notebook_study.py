"""Keep descriptive evidence independent of staged model selection."""
import ast
import json
from pathlib import Path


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
