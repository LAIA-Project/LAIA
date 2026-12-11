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


KERNEL_OPTIONS = {'sigma_time': 60, 'sigma_duration': 20, 'm': 10}


def test_natural_history_export_fails_before_creating_output(tmp_path):
    config = json.loads(Path('configs/training/paired-phase-a-history.json').read_text())
    config['compact_search']['natural_history_features'] = dict(
        **KERNEL_OPTIONS,
        airport_source_sha256=config['compact_search']['natural_history_features']['airport_source_sha256'],
    )
    config['resources']['max_fits'] = 100000
    output = tmp_path / 'not-ready'
    with pytest.raises(ValueError, match='validated paired baseline'):
        local_finalists.export_finalists([], output, config, load_config())
    assert not output.exists()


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


def test_cli_requires_and_forwards_pinned_natural_history_mapping(tmp_path, monkeypatch):
    import hashlib
    import sys
    from scripts.training import local_finalists, run_experiments

    config = json.loads(Path('configs/training/compact.json').read_text())
    sha = "c" * 64
    config["compact_search"]["natural_history_features"] = {
        **KERNEL_OPTIONS,
        "airport_source_sha256": sha,
    }
    experiment = tmp_path / "natural.json"
    experiment.write_text(json.dumps(config))
    data = tmp_path / "development.csv"
    data.write_text("FL_DATE,Origin\n2022-01-01,JFK\n")
    output = tmp_path / "output"
    airport = tmp_path / "airports.csv"
    airport.write_text("iata,tz\nJFK,America/New_York\n")
    actual_sha = hashlib.sha256(airport.read_bytes()).hexdigest()
    config["compact_search"]["natural_history_features"]["airport_source_sha256"] = actual_sha
    experiment.write_text(json.dumps(config))

    calls = []

    def exported(paths, destination, raw, features, **options):
        calls.append((paths, destination, options))
        return {"status": "completed", "finalists": []}

    monkeypatch.setattr(local_finalists, "export_finalists", exported)
    monkeypatch.setattr(sys, "argv", ["run_experiments", "--experiment", str(experiment),
                                      "--data", str(data), "--output", str(output),
                                      "--airport-timezones", str(airport),
                                      "--history-store", str(tmp_path / "history.sqlite3"),
                                      "--paired-baseline", str(tmp_path / "baseline")])
    assert run_experiments.main() == 0
    assert calls[0][2]["history_timezones"].sha256 == actual_sha
    assert calls[0][2]["history_store_path"] == tmp_path / "history.sqlite3"
    assert calls[0][2]["paired_baseline_path"] == tmp_path / "baseline"

    calls.clear()
    monkeypatch.setattr(sys, "argv", ["run_experiments", "--experiment", str(experiment),
                                      "--data", str(data), "--output", str(output),
                                      "--paired-baseline", str(tmp_path / "baseline")])
    with pytest.raises(SystemExit):
        run_experiments.main()

    calls.clear()
    monkeypatch.setattr(sys, "argv", ["run_experiments", "--experiment", str(experiment),
                                      "--data", str(data), "--output", str(output),
                                      "--airport-timezones", str(airport),
                                      "--airport-source-sha256", "d" * 64,
                                      "--paired-baseline", str(tmp_path / "baseline")])
    with pytest.raises(SystemExit):
        run_experiments.main()
    monkeypatch.setattr(sys, "argv", ["run_experiments", "--experiment", str(experiment),
                                      "--data", str(data), "--output", str(output),
                                      "--airport-timezones", str(airport)])
    with pytest.raises(SystemExit):
        run_experiments.main()


def test_cli_rejects_history_store_without_history_before_data_access(tmp_path, monkeypatch):
    from scripts.training import run_experiments
    monkeypatch.setattr(sys, 'argv', ['run_experiments', '--experiment', 'configs/training/compact.json',
                                    '--history-store', str(tmp_path / 'history.sqlite3'), '--dry-run'])
    with pytest.raises(SystemExit):
        run_experiments.main()


def test_cli_rejects_paired_baseline_without_history_before_data_access(tmp_path, monkeypatch):
    from scripts.training import run_experiments
    monkeypatch.setattr(sys, 'argv', ['run_experiments', '--experiment', 'configs/training/compact.json',
                                    '--paired-baseline', str(tmp_path / 'baseline'), '--dry-run'])
    with pytest.raises(SystemExit):
        run_experiments.main()


def test_cli_baseline_requires_explicit_pinned_timezone_mapping(tmp_path, monkeypatch):
    import hashlib
    from scripts.training import run_experiments
    airport = tmp_path / 'airports.csv'
    airport.write_text('iata,tz\nJFK,America/New_York\n')
    expected = hashlib.sha256(airport.read_bytes()).hexdigest()
    argv = ['run_experiments', '--experiment', 'configs/training/compact.json',
            '--data', str(tmp_path / 'unused.csv'), '--output', str(tmp_path / 'output'),
            '--airport-timezones', str(airport)]
    calls = []

    def exported(*args, **options):
        calls.append(options)
        return {'finalists': []}

    monkeypatch.setattr(local_finalists, 'export_finalists', exported)
    monkeypatch.setattr(sys, 'argv', argv)
    with pytest.raises(SystemExit):
        run_experiments.main()
    assert calls == []
    monkeypatch.setattr(sys, 'argv', [*argv, '--airport-source-sha256', expected])
    assert run_experiments.main() == 0
    assert calls[0]['history_timezones'].sha256 == expected


def test_finalist_sampler_receives_history_options_without_lifting_guard(tmp_path, monkeypatch):
    from laia_flights.features import with_profile
    from laia_flights.training.configuration import validate_experiment_config
    from laia_flights.training import compact_data

    experiment = json.loads(Path('configs/training/paired-phase-a-history.json').read_text())
    experiment['compact_search']['natural_history_features'] = dict(
        **KERNEL_OPTIONS,
        airport_source_sha256=experiment['compact_search']['natural_history_features']['airport_source_sha256'],
    )
    experiment['resources']['max_fits'] = 100000
    experiment['compact_search']['rolling_holdout_history'] = True
    config = validate_experiment_config(experiment)
    features = load_config()
    store = tmp_path / 'history.sqlite3'
    from laia_flights.data.airport_timezones import AirportTimezones
    zones = AirportTimezones(
        sha256=config['compact_search']['natural_history_features']['airport_source_sha256'],
        zones={'JFK': 'America/New_York'})

    class SampleReached(Exception):
        pass

    def sampled(paths, sampling_features, policy, **options):
        assert paths == ['synthetic.csv']
        assert sampling_features == with_profile(features, 'cyclical_with_arrival')
        assert options['history_store_path'] == store
        assert options['rolling_holdout_history'] is True
        assert options['history_timezones'] is zones
        raise SampleReached

    monkeypatch.setattr(compact_data, 'sample_training', sampled)
    with pytest.raises(ValueError, match='validated paired baseline'):
        local_finalists.export_finalists([], tmp_path / 'guarded', experiment, features,
                                        history_timezones=zones, history_store_path=store)
    assert not (tmp_path / 'guarded').exists()
    with pytest.raises(SampleReached):
        local_finalists._export_finalists(
            ['synthetic.csv'], tmp_path / 'internal', experiment, features, config, [], None, None, {},
            history_timezones=zones, history_store_path=store)
