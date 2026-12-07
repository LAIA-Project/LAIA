"""Bounded spawned execution preserves the chronological/continuation contract."""
from copy import deepcopy
import json
import os

import numpy as np
import pytest

from laia_flights.features import load_config
from laia_flights.training import execution
from scripts.training import local_finalists
from tests.training import test_training_resume

inputs = test_training_resume.inputs


def policy(config):
    value = config['resources']['execution']
    value.update(enabled=True, accelerator='cpu', memory_budget_bytes=4 * 1024**3,
                 parent_memory_bytes=1024**3, worker_memory_bytes=1024**3)
    return value


def test_admission_limits_workers_by_cpu_and_memory(inputs, monkeypatch):
    config = inputs[0]
    options = policy(config)
    options.update(max_workers=8, cpu_budget=8)
    monkeypatch.setattr(execution, 'cpu_capacity', lambda: 4)
    monkeypatch.setattr(execution, 'available_memory', lambda: 3 * 1024**3)
    assert execution.execution_plan(config['resources'])['workers'] == 2
    options['threads_per_worker'] = 4
    assert execution.execution_plan(config['resources'])['workers'] == 1
    options['threads_per_worker'] = 5
    with pytest.raises(ValueError, match='admission'):
        execution.execution_plan(config['resources'])
    options.update(threads_per_worker=1, worker_memory_bytes=1)
    with pytest.raises(ValueError, match='three dense'):
        execution.execution_plan(config['resources'])


def test_spawned_export_matches_sequential_and_resume_reuses_all_work(inputs, monkeypatch):
    config, path, output = inputs
    reference = local_finalists.export_finalists([path], output.parent / 'sequential', config, load_config())
    policy(config)
    monkeypatch.setattr(execution, 'cpu_capacity', lambda: 2)
    monkeypatch.setattr(execution, 'available_memory', lambda: 4 * 1024**3)
    actual = local_finalists.export_finalists([path], output, config, load_config())
    left, right = actual['finalists'][0], reference['finalists'][0]
    assert (left['recipe'], left['training_scores'], left['scores']) == (
        right['recipe'], right['training_scores'], right['scores'])
    report = json.loads((output / 'execution.json').read_text())
    assert report['plan']['workers'] == 2
    assert all(seed['maximum_in_flight'] == 2 for seed in report['seeds'])
    assert all(len(seed['worker_pids']) == 2 for seed in report['seeds'])
    assert all(os.getpid() not in seed['worker_pids'] for seed in report['seeds'])
    state = json.loads((output / 'run_state.json').read_text())
    assert state['classifier_fits_started'] == 55 and state['completed_task_records'] == 60
    monkeypatch.setattr(execution, 'cpu_capacity', lambda: 1)
    local_finalists.export_finalists([path], output, config, load_config(), resume=True)
    state = json.loads((output / 'run_state.json').read_text())
    assert state['reused_tasks'] == 60 and state.get('classifier_fits_started', 0) == 0
    report = json.loads((output / 'execution.json').read_text())
    assert all(not seed['worker_pids'] and seed['maximum_in_flight'] == 0 for seed in report['seeds'])


def test_gpu_capability_fallback_is_explicit_and_unrelated_errors_propagate(monkeypatch):
    plan = dict(accelerator='auto', threads_per_worker=1)
    def unavailable(*args):
        raise RuntimeError('CUDA driver is unavailable')
    monkeypatch.setattr(execution, 'probe_device', unavailable)
    devices = execution.resolve_devices([{'name': 'forest'}, {'name': 'xgboost'}, {'name': 'lightgbm'}], plan)
    assert all(value['device'] == 'cpu' for value in devices.values())
    assert devices['xgboost']['reason'].endswith('accelerator unavailable')
    monkeypatch.setattr(execution, 'probe_device', lambda *args: (_ for _ in ()).throw(ValueError('Invalid labels')))
    with pytest.raises(ValueError, match='labels'):
        execution.resolve_devices([{'name': 'xgboost'}], plan)


def test_gpu_fit_falls_back_once_and_normalizes_cpu_inference():
    calls = []
    class Estimator:
        def __init__(self, **parameters):
            self.parameters = parameters
            calls.append(parameters)
        def fit(self, X, y):
            if self.parameters.get('device', 'cpu') != 'cpu':
                raise RuntimeError('CUDA out of memory')
            return self
        def set_params(self, **parameters):
            self.parameters.update(parameters)
    plan = dict(threads_per_worker=1)
    retries = []
    with execution.execution_context(plan, {'xgboost': {'device': 'cuda'}}), execution.retry_guard(lambda: retries.append(1)):
        estimator, runtime = execution.fit_booster('xgboost', Estimator,
            {'device': 'cpu', 'tree_method': 'hist'}, np.ones((3, 2)), [0, 1, 2])
    assert len(calls) == 2 and retries == [1]
    assert runtime['device'] == estimator.parameters['device'] == 'cpu'
    assert estimator.parameters['n_jobs'] == 1
    assert runtime['fallback'] and runtime['fit_attempts'] == 2


def test_execution_restores_environment_and_requires_joint_checkpoint(inputs):
    from laia_flights.training.configuration import validate_experiment_config
    config = deepcopy(inputs[0])
    policy(config)
    before = {key: os.environ.get(key) for key in execution.THREAD_ENV}
    with pytest.raises(RuntimeError), execution.execution_context(config['resources']['execution'], {}):
        assert os.environ['OMP_NUM_THREADS'] == '1'
        raise RuntimeError()
    assert {key: os.environ.get(key) for key in execution.THREAD_ENV} == before
    config['resources']['checkpoint']['enabled'] = False
    with pytest.raises(ValueError, match='requires checkpointing'):
        validate_experiment_config(config)
    config['resources']['checkpoint']['enabled'] = True
    config['models'][0]['parameters']['n_jobs'] = -1
    with pytest.raises(ValueError, match='n_jobs'):
        validate_experiment_config(config)


def test_gpu_fallback_attempts_are_admitted_in_full_workload(inputs):
    config = deepcopy(inputs[0])
    policy(config)['accelerator'] = 'auto'
    config['models'][0] = dict(name='xgboost', parameters={'n_estimators': 1},
        search=dict(enabled=True, param_grid={'max_depth': [1, 3]}))
    with pytest.raises(ValueError, match='110 fits'):
        local_finalists.local_plan(config, load_config())


def test_parallel_interruption_commits_finished_workers_and_resumes(inputs, monkeypatch):
    from laia_flights.checkpoint import TrainingJournal
    config, path, output = inputs
    policy(config)
    monkeypatch.setattr(execution, 'cpu_capacity', lambda: 2)
    monkeypatch.setattr(execution, 'available_memory', lambda: 4 * 1024**3)
    finish = TrainingJournal.finish
    completed = []

    def interrupt(self, stage, payload, result):
        value = finish(self, stage, payload, result)
        if stage == 'fold':
            completed.append(payload)
            if len(completed) == 1:
                raise KeyboardInterrupt('Synthetic parent interruption after first durable result')
        return value

    monkeypatch.setattr(TrainingJournal, 'finish', interrupt)
    with pytest.raises(KeyboardInterrupt):
        local_finalists.export_finalists([path], output, config, load_config())
    assert not (output / 'manifest.json').exists()
    state = json.loads((output / 'run_state.json').read_text())
    assert state['status'] == 'interrupted' and state['completed_task_records'] >= 1
    previous = state['completed_task_records']
    monkeypatch.setattr(TrainingJournal, 'finish', finish)
    local_finalists.export_finalists([path], output, config, load_config(), resume=True)
    state = json.loads((output / 'run_state.json').read_text())
    assert state['status'] == 'complete' and state['reused_tasks'] == previous
    assert state['classifier_fits_started'] == 55 - previous


def test_gpu_slot_serializes_accelerator_fits_across_processes(tmp_path):
    import subprocess
    import sys
    program = tmp_path / 'gpu_slots.py'
    program.write_text('''
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import time
from laia_flights.training.execution import execution_context, fit_booster

LOCK = ACTIVE = PEAK = None

def initialize(lock, active, peak):
    global LOCK, ACTIVE, PEAK
    LOCK, ACTIVE, PEAK = lock, active, peak

class Estimator:
    def __init__(self, **parameters): pass
    def fit(self, X, y):
        with ACTIVE.get_lock():
            ACTIVE.value += 1
            PEAK.value = max(PEAK.value, ACTIVE.value)
        time.sleep(0.1)
        with ACTIVE.get_lock(): ACTIVE.value -= 1
        return self
    def set_params(self, **parameters): pass

def fit(_):
    with execution_context({'threads_per_worker': 1}, {'lightgbm': {'device': 'cuda'}}, LOCK):
        # Mimic the booster CPU-inference adapter without importing a GPU library.
        class Booster:
            params = {}
        Estimator.booster_ = Booster()
        fit_booster('lightgbm', Estimator, {}, [[1]], [0])

if __name__ == '__main__':
    context = mp.get_context('spawn')
    active, peak = context.Value('i', 0), context.Value('i', 0)
    with ProcessPoolExecutor(2, mp_context=context, initializer=initialize,
            initargs=(context.BoundedSemaphore(1), active, peak)) as pool:
        list(pool.map(fit, range(4)))
    assert peak.value == 1, peak.value
''')
    environment = dict(os.environ, PYTHONPATH=os.getcwd())
    subprocess.run([sys.executable, str(program)], check=True, env=environment, timeout=30)


def test_installed_boosters_use_cpu_when_capability_probe_fails(inputs, monkeypatch):
    from laia_flights.models.registry import make_classifier
    plan = policy(inputs[0])
    plan['accelerator'] = 'auto'
    monkeypatch.setattr(execution, 'probe_device', lambda *args: (_ for _ in ()).throw(RuntimeError('No GPU device')))
    models = [{'name': name} for name in ['xgboost', 'lightgbm']]
    devices = execution.resolve_devices(models, plan)
    X = np.asarray([[i, i % 3] for i in range(18)], dtype=float)
    y = np.asarray(['a', 'b', 'c'] * 6)
    with execution.execution_context(plan, devices):
        for model in models:
            classifier = make_classifier(model['name'], {'n_estimators': 1}).fit(X, y)
            assert classifier.execution_['device'] == 'cpu'
            assert classifier.predict(X).shape == y.shape


def test_unrelated_gpu_training_errors_do_not_trigger_fallback():
    class Estimator:
        def __init__(self, **parameters): pass
        def fit(self, X, y): raise ValueError('Invalid labels')
    with execution.execution_context({'threads_per_worker': 1}, {'xgboost': {'device': 'cuda'}}):
        with pytest.raises(ValueError, match='Invalid labels'):
            execution.fit_booster('xgboost', Estimator, {}, [[1]], [0])


@pytest.mark.parametrize('limit,expected,raises', [(1, 1, True), (2, 2, False)])
def test_fallback_consumes_a_separate_fit_budget_attempt(monkeypatch, limit, expected, raises):
    from laia_flights import training
    class Estimator:
        def __init__(self, **parameters): self.parameters = parameters
        def fit(self, X, y):
            if self.parameters.get('device') != 'cpu':
                raise RuntimeError('CUDA driver unavailable')
            return self
        def set_params(self, **parameters): pass
    def fit(*args):
        return execution.fit_booster('xgboost', Estimator, {'device': 'cpu'}, [[1]], [0])
    monkeypatch.setattr(training, 'fit_research', fit)
    budget = training.FitBudget({'max_fits': limit}, {})
    with execution.execution_context({'threads_per_worker': 1}, {'xgboost': {'device': 'cuda'}}):
        if raises:
            with pytest.raises(TimeoutError, match='CPU fallback'):
                budget.fit([], [], {})
        else:
            budget.fit([], [], {})
    assert budget.fits == expected
