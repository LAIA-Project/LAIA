"""Synthetic notebook execution and explicit training-only population boundaries."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import sys

import pytest

from laia_flights.data import development_sample
from laia_flights.features import load_config, with_profile

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / 'notebooks/01_flight_feature_analysis.ipynb'


def write_inputs(path):
    rows = []
    for month in range(1, 13):
        for repeat in range(4):
            for i in range(3):
                rows.append(dict(FL_DATE=f'2022-{month:02d}-{repeat+1:02d}',
                    OP_UNIQUE_CARRIER=['AA', 'BB', 'CC'][i], ORIGIN='JFK', DEST='LAX',
                    CRS_DEP_TIME=800+i*400+repeat, CRS_ARR_TIME=1100+i*400+repeat,
                    CRS_ELAPSED_TIME=100+i*70, DISTANCE=500+i*700+repeat,
                    ARR_DELAY=[0, 25, 90][i], CANCELLED=0, DIVERTED=0))
    rows.extend([
        dict(rows[0], CRS_ARR_TIME='', DISTANCE=''),
        dict(rows[0], CANCELLED=1),
        *[dict(rows[0], FL_DATE=day, ARR_DELAY='DO NOT PARSE',
               CANCELLED='DO NOT PARSE', DIVERTED='DO NOT PARSE')
          for day in ('2023-02-01', '2023-10-01')],
    ])
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_train_only_sampler_never_inspects_future_labels(tmp_path, monkeypatch):
    from laia_flights import data
    path = tmp_path / 'synthetic.csv'
    write_inputs(path)
    severity = data.severity

    def training_severity(row):
        assert row['FL_DATE'].startswith('2022-')
        return severity(row)

    monkeypatch.setattr(data, 'severity', training_severity)
    config = with_profile(load_config(), 'cyclical_with_arrival')
    samples, counts = development_sample([path], config, included_splits=('train',), audit_fields=True)
    assert set(samples) == {'train'}
    assert len(samples['train']) == 144
    assert counts['withheld_validation_rows'] == counts['protected_test_rows'] == 1
    assert counts['train:invalid_predictor'] == counts['train:cancelled'] == 1
    for field in ('CRS_ARR_TIME', 'DISTANCE'):
        assert counts['train:missing_field:' + field] == 1
        assert counts['train:invalid_field:' + field] == 1
    assert counts['raw'] == 148
    left, _ = development_sample([path], config, max_per_split=30, seed=42, included_splits=('train',))
    # The default development view has exactly the same training reservoir.
    monkeypatch.setattr(data, 'severity', severity)
    right, _ = development_sample([path], config, max_per_split=30, seed=42)
    assert left['train'] == right['train']


@pytest.mark.parametrize('splits', [(), ('test',), ('train', 'train'), ('future',)])
def test_invalid_sampling_views_fail_before_data_read(splits):
    with pytest.raises(ValueError, match='included_splits'):
        development_sample(['/not/read.csv'], load_config(), included_splits=splits)


def test_notebook_has_no_model_tournament_or_mutation_calls():
    notebook = json.loads(NOTEBOOK.read_text())
    forbidden_calls = {'fit', 'fit_transform', 'predict', 'predict_proba',
                       'fit_baseline', 'fit_research', 'compare', 'run_comparison',
                       'univariate_auc', 'run_training', 'run_experiments'}
    for cell in notebook['cells']:
        if cell['cell_type'] != 'code':
            continue
        assert cell['outputs'] == [] and cell['execution_count'] is None
        tree = ast.parse(''.join(cell['source']))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert not node.module.startswith(('sklearn', 'laia_flights.models',
                                                    'laia_flights.training', 'mlflow'))
            if isinstance(node, ast.Call):
                name = getattr(node.func, 'attr', getattr(node.func, 'id', ''))
                assert name not in forbidden_calls


@pytest.mark.parametrize('review', ['valid', 'missing_reviewer', 'missing_source',
                                  'unknown_decision', 'empty_rationale'])
def test_notebook_shortlist_requires_explicit_complete_review(tmp_path, review):
    from laia_flights.features import fingerprint, input_fields
    from laia_flights.features.study import feature_evidence
    from scripts.data.download_bts import sha256

    path = tmp_path / 'synthetic.csv'
    write_inputs(path)
    config = with_profile(load_config(), 'cyclical_with_arrival')
    samples, counts = development_sample([path], config, included_splits=('train',))
    evidence = feature_evidence([s['record'] for s in samples['train']],
                                [s['label'] for s in samples['train']], config)
    decisions = {source: dict(decision='consider', rationale='Synthetic review fixture')
                 for source in input_fields(config)}
    reviewer = 'synthetic-reviewer'
    if review == 'missing_reviewer':
        reviewer = ''
    elif review == 'missing_source':
        decisions.pop('CRS_ARR_TIME')
    elif review == 'unknown_decision':
        decisions['CRS_ARR_TIME']['decision'] = 'automatic_winner'
    elif review == 'empty_rationale':
        decisions['CRS_ARR_TIME']['rationale'] = ''
    notebook = json.loads(NOTEBOOK.read_text())
    source = next(''.join(cell['source']) for cell in notebook['cells']
                  if cell['id'] == 'persist-feature-evidence')
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in {'REVIEWER', 'FEATURE_DECISIONS'}:
                value = reviewer if node.targets[0].id == 'REVIEWER' else decisions
                node.value = ast.parse(repr(value), mode='eval').body
    namespace = dict(ROOT=ROOT, OUTPUT_DIR=tmp_path, evidence=evidence,
        eda_config=config, config=config, SAMPLE_LIMIT=200, SAMPLE_SEED=42,
        counts=counts, paths=[path], input_scope='synthetic_review_test',
        json=json, sha256=sha256, fingerprint=fingerprint)
    code = compile(ast.fix_missing_locations(tree), '<synthetic-review-cell>', 'exec')
    if review != 'valid':
        with pytest.raises(ValueError):
            exec(code, namespace)
        assert not (tmp_path / 'reviewed-feature-shortlist.json').exists()
    else:
        exec(code, namespace)
        shortlist = json.loads((tmp_path / 'reviewed-feature-shortlist.json').read_text())
        assert shortlist['reviewer'] == reviewer
        assert shortlist['decisions'] == decisions
        assert shortlist['evidence_sha256'] == sha256(tmp_path / 'feature-evidence.json')
        assert shortlist['config_sha256'] == fingerprint(config)
        assert shortlist['status'] == 'reviewed_raw_feature_candidates_not_model_selection'


def test_feature_notebook_executes_on_synthetic_inputs_without_fitting(tmp_path, monkeypatch):
    import nbformat
    from nbclient import NotebookClient
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager

    path = tmp_path / 'synthetic.csv'
    write_inputs(path)
    output = tmp_path / 'feature-evidence'
    monkeypatch.setenv('LAIA_NOTEBOOK_INPUTS', json.dumps([str(path)]))
    monkeypatch.setenv('LAIA_NOTEBOOK_OUTPUT_DIR', str(output))
    monkeypatch.setenv('LAIA_NOTEBOOK_SAMPLE_LIMIT', '200')
    monkeypatch.setenv('LAIA_NOTEBOOK_SEED', '42')
    monkeypatch.setenv('MPLBACKEND', 'Agg')
    kernel_root = tmp_path / 'kernels'
    kernel = kernel_root / 'laia-smoke'
    kernel.mkdir(parents=True)
    (kernel / 'kernel.json').write_text(json.dumps(dict(
        argv=[sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        display_name='LAIA synthetic smoke', language='python')))
    manager = KernelManager(kernel_name='laia-smoke',
                           kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernel_root)]))
    notebook = nbformat.read(NOTEBOOK, as_version=4)
    before = hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest()
    guard = nbformat.v4.new_code_cell("""from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
def forbidden_fit(*args, **kwargs):
    raise AssertionError('A feature-only notebook must not fit an estimator')
for cls in (LogisticRegression, PCA, LinearDiscriminantAnalysis):
    cls.fit = forbidden_fit
import laia_flights.data as data
original_severity = data.severity
def train_only_severity(row):
    assert row['FL_DATE'].startswith('2022-')
    return original_severity(row)
data.severity = train_only_severity
""")
    notebook.cells.insert(0, guard)
    NotebookClient(notebook, km=manager, timeout=120,
                   resources={'metadata': {'path': str(ROOT)}}).execute()
    assert hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest() == before
    evidence = json.loads((output / 'feature-evidence.json').read_text())
    assert evidence['model_fitted'] is False
    assert evidence['validation_evaluated'] is evidence['test_evaluated'] is False
    assert evidence['population_counts']['withheld_validation_rows'] == 1
    assert evidence['n'] == 144 and evidence['sampling_seed'] == 42
    assert len(evidence['raw_sources']) == 8
    assert len(evidence['subgroups']['FL_DATE']) == 12
    assert evidence['source_sha256']['notebooks/01_flight_feature_analysis.ipynb'] == before
    policy = json.loads((output / 'feature-selection-policy.json').read_text())
    assert policy['artifact_version'] == 1
    assert policy['exploratory_results']['training_only'] is True
    assert len(policy['exploratory_results']['encoding_scores']) == 12
    assert (output / 'training-associations.csv').is_file()
    assert (output / 'training-spearman-correlation.csv').is_file()
    assert len(list(output.glob('*.png'))) == 15
    assert not (output / 'reviewed-feature-shortlist.json').exists()
    assert not list(output.glob('*.pkl'))
