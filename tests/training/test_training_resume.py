"""Interrupted joint runs reuse only verified folds, models and validation."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import joblib
import pytest

from laia_flights import training
from laia_flights.checkpoint import TrainingJournal, current_journal, file_digest
from laia_flights.features import load_config
from scripts.training import local_finalists


@pytest.fixture
def inputs(tmp_path):
    config = json.loads(Path('configs/training/ablations/exhaustive.json').read_text())
    config['resources']['execution']['enabled'] = False
    config['models'] = [dict(name='tree', parameters={'min_samples_leaf': 1},
        search=dict(enabled=True, param_grid={'max_depth': [1, 3]}))]
    config['representations'] = [dict(kind='none', scope='numeric')]
    config['features']['derived_ablation']['candidates'] = [
        dict(name='distance', source='DISTANCE', extract='identity', encoding='numeric')]
    config['resources'].update(max_runs=100, max_fits=55)
    path = tmp_path / 'development.csv'
    rows = [dict(FL_DATE=f'{month}-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK', DEST='LAX',
                 CRS_DEP_TIME=800, CRS_ARR_TIME=1100, CRS_ELAPSED_TIME=180,
                 DISTANCE=100 + 500 * label + repeat * 3, ARR_DELAY=delay,
                 CANCELLED=0, DIVERTED=0)
            for month in ['2022-01', '2022-02', '2022-03', '2022-04', '2022-05', '2022-06', '2023-02']
            for label, delay in enumerate([0, 25, 70]) for repeat in range(2)]
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return config, path, tmp_path / 'bundle'


def export(inputs, **options):
    config, path, output = inputs
    return local_finalists.export_finalists([path], output, config, load_config(), **options)


def test_resume_skips_committed_folds_and_retries_only_unfinished_work(inputs, monkeypatch):
    config, path, output = inputs
    fit = training.fit_research
    calls = []

    def interrupt(records, labels, spec):
        if len(calls) == 2:
            raise KeyboardInterrupt('Synthetic interruption')
        calls.append(spec['name'])
        return fit(records, labels, spec)

    monkeypatch.setattr(training, 'fit_research', interrupt)
    with pytest.raises(KeyboardInterrupt):
        export(inputs)
    assert len(calls) == 2 and current_journal() is None
    assert not (output / 'manifest.json').exists()
    assert json.loads((output / 'run_state.json').read_text())['status'] == 'interrupted'
    calls.clear()

    def counted(records, labels, spec):
        calls.append(spec['name'])
        return fit(records, labels, spec)

    monkeypatch.setattr(training, 'fit_research', counted)
    resumed = export(inputs, resume=True)
    assert len(calls) == 53  # 48 unfinished CV fits + five final fits.
    state = json.loads((output / 'run_state.json').read_text())
    assert state['status'] == 'complete' and state['reused_tasks'] == 2
    assert state['retried_unfinished_tasks'] == 1 and state['completed_task_records'] == 60
    assert state['classifier_fits_started'] == 53
    from scripts.training.finalist_contract import validate_bundle
    validate_bundle(resumed, output / 'blobs', config, load_config())
    reference = local_finalists.export_finalists([path], output.parent / 'reference', config, load_config())
    left, right = resumed['finalists'][0], reference['finalists'][0]
    assert (left['recipe'], left['training_scores'], left['scores']) == (
        right['recipe'], right['training_scores'], right['scores'])
    assert [m['parameters'] for m in left['members']] == [m['parameters'] for m in right['members']]


def test_resume_preserves_verified_refit_when_interrupted_before_validation(inputs, monkeypatch):
    evaluate, fit = local_finalists.evaluate, training.fit_research
    monkeypatch.setattr(local_finalists, 'evaluate', lambda *args: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        export(inputs)
    output = inputs[2]
    blobs_before = {path.name: file_digest(path) for path in (output / 'blobs').iterdir()}
    assert len(blobs_before) == 1
    monkeypatch.setattr(local_finalists, 'evaluate', evaluate)
    calls = []

    def counted(*args):
        calls.append(1)
        return fit(*args)

    monkeypatch.setattr(training, 'fit_research', counted)
    result = export(inputs, resume=True)
    assert len(calls) == 4
    assert result['finalists'][0]['members'][0]['sha256'] in blobs_before
    assert all(file_digest(output / 'blobs' / name) == value for name, value in blobs_before.items())


def test_complete_resume_verifies_without_any_fit_validation_or_pickle_load(inputs, monkeypatch):
    result = export(inputs)
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('Repeated fit'))
    monkeypatch.setattr(local_finalists, 'evaluate', lambda *args: pytest.fail('Repeated validation'))
    monkeypatch.setattr(joblib, 'load', lambda *args: pytest.fail('Unnecessary model load'))
    repeated = export(inputs, resume=True)
    assert repeated['finalists'] == result['finalists']
    state = json.loads((inputs[2] / 'run_state.json').read_text())
    assert state['reused_tasks'] == 60 and state.get('computed_tasks', 0) == 0
    assert state.get('classifier_fits_started', 0) == 0


@pytest.mark.parametrize('change', ['config', 'data', 'runtime'])
def test_resume_identity_mismatch_rejects_before_reuse(inputs, monkeypatch, change):
    fit = training.fit_research
    monkeypatch.setattr(training, 'fit_research', lambda *args: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        export(inputs)
    config, path, _ = inputs
    if change == 'config':
        config['validation']['seeds'][0] = 123
    elif change == 'data':
        with path.open('a') as stream:
            stream.write('\n')
    else:
        import laia_flights.checkpoint as module
        original = module.runtime_identity
        monkeypatch.setattr(module, 'runtime_identity', lambda: dict(original(), protocol=999))
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('Fit after mismatch'))
    with pytest.raises(ValueError, match='identity mismatch'):
        export(inputs, resume=True)
    monkeypatch.setattr(training, 'fit_research', fit)


def test_corrupt_json_task_is_recomputed_without_repeating_other_folds(inputs, monkeypatch):
    export(inputs)
    with sqlite3.connect(inputs[2] / 'checkpoint.sqlite3') as connection:
        connection.execute("UPDATE tasks SET payload='corrupt' WHERE key=(SELECT key FROM tasks WHERE stage='fold' LIMIT 1)")
    fit, calls = training.fit_research, []

    def counted(*args):
        calls.append(1)
        return fit(*args)

    monkeypatch.setattr(training, 'fit_research', counted)
    export(inputs, resume=True)
    assert len(calls) == 1
    assert json.loads((inputs[2] / 'run_state.json').read_text())['invalidated_tasks'] == 1


def test_corrupt_model_is_refitted_and_verified_before_any_load(inputs, monkeypatch):
    manifest = export(inputs)
    member = manifest['finalists'][0]['members'][0]
    (inputs[2] / 'blobs' / member['sha256']).write_bytes(b'corrupted model')
    fit, load, calls = training.fit_research, joblib.load, []

    def counted(*args):
        calls.append(1)
        return fit(*args)

    def verified_load(path):
        assert file_digest(path) == Path(path).name
        return load(path)

    monkeypatch.setattr(training, 'fit_research', counted)
    monkeypatch.setattr(joblib, 'load', verified_load)
    export(inputs, resume=True)
    assert len(calls) == 1
    assert json.loads((inputs[2] / 'run_state.json').read_text())['invalidated_tasks'] == 1


def test_existing_output_requires_explicit_resume_and_matching_checkpoint(inputs):
    export(inputs)
    with pytest.raises(FileExistsError):
        export(inputs)
    wrong = inputs[2].parent / 'unrelated'
    wrong.mkdir()
    with pytest.raises(ValueError, match='existing checkpointed run'):
        export((inputs[0], inputs[1], wrong), resume=True)
    assert not list(wrong.iterdir())
    disabled = deepcopy(inputs[0])
    disabled['resources']['checkpoint']['enabled'] = False
    with pytest.raises(ValueError, match='Resume requires'):
        export((disabled, inputs[1], inputs[2]), resume=True)


def test_single_writer_lock_is_released_after_exception(tmp_path):
    path = tmp_path / 'journal'
    with pytest.raises(KeyboardInterrupt):
        with TrainingJournal(path, {'test': 1}):
            with pytest.raises(OSError):
                with TrainingJournal(path, {'test': 1}, resume=True):
                    pytest.fail('Second writer acquired the lock')
            raise KeyboardInterrupt()
    with TrainingJournal(path, {'test': 1}, resume=True):
        pass


def test_hard_process_exit_leaves_completed_task_reusable_and_running_task_retryable(tmp_path):
    path = tmp_path / 'journal'
    code = '''
import os,sys
from laia_flights.checkpoint import TrainingJournal
with TrainingJournal(sys.argv[1], {'test': 1}) as journal:
    journal.task('test', {'n': 1}, lambda: {'value': 1})
    journal.task('test', {'n': 2}, lambda: os._exit(23))
'''
    result = subprocess.run([sys.executable, '-c', code, str(path)], check=False)
    assert result.returncode == 23
    assert json.loads((path / 'run_state.json').read_text())['status'] == 'running'
    with TrainingJournal(path, {'test': 1}, resume=True) as journal:
        assert journal.task('test', {'n': 1}, lambda: pytest.fail('Repeated completed task')) == {'value': 1}
        assert journal.task('test', {'n': 2}, lambda: {'value': 2}) == {'value': 2}
        assert journal.counts['reused_tasks'] == journal.counts['retried_unfinished_tasks'] == 1


def test_cli_forwards_explicit_resume_without_mutating_experiment(inputs, monkeypatch):
    from scripts.training import run_experiments
    config, path, output = inputs
    experiment = path.parent / 'experiment.json'
    experiment.write_text(json.dumps(config))
    calls = []

    def resumed(paths, destination, raw, features, *, resume=False):
        assert raw == config and resume is True
        calls.append((paths, destination))
        return {'finalists': []}

    monkeypatch.setattr(local_finalists, 'export_finalists', resumed)
    monkeypatch.setattr(sys, 'argv', ['run_experiments', '--experiment', str(experiment),
        '--data', str(path), '--output', str(output), '--resume'])
    assert run_experiments.main() == 0
    assert calls == [([path], output)]
