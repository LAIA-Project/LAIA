"""Bounded local execution, private worker caches and optional GPU training."""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
import json
import math
import multiprocessing
import os
from pathlib import Path
import threading
import warnings

_ACTIVE = ContextVar('laia_execution', default=None)
_RETRY = ContextVar('laia_fit_retry', default=None)
GPU_MODELS = frozenset({'xgboost', 'lightgbm', 'catboost'})


@contextmanager
def retry_guard(callback):
    token = _RETRY.set(callback)
    try:
        yield
    finally:
        _RETRY.reset(token)


def fallback_multiplier(resources, family):
    policy = resources.get('execution', {})
    return 2 if policy.get('enabled') and policy.get('accelerator') == 'auto' and family in GPU_MODELS else 1
THREAD_ENV = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
              'BLIS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')


def current_execution():
    return _ACTIVE.get()


def cpu_capacity():
    count = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1
    for path in [Path('/sys/fs/cgroup/cpu.max')]:
        try:
            quota, period = path.read_text().split()
            if quota != 'max':
                count = min(count, max(1, math.floor(int(quota) / int(period))))
        except (OSError, ValueError):
            pass
    return count


def available_memory():
    limits = []
    try:
        fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        limits.append(int(fields['MemAvailable'].split()[0]) * 1024)
    except (OSError, KeyError, ValueError):
        pass
    try:
        root = Path('/sys/fs/cgroup')
        maximum = (root / 'memory.max').read_text().strip()
        if maximum != 'max':
            limits.append(max(0, int(maximum) - int((root / 'memory.current').read_text())))
    except (OSError, ValueError):
        pass
    return min(limits) if limits else None


def execution_plan(resources):
    policy = resources.get('execution', {})
    if not policy.get('enabled'):
        return None
    threads = policy['threads_per_worker']
    cpus = min(cpu_capacity(), policy['cpu_budget'])
    available = available_memory()
    memory = min(policy['memory_budget_bytes'], available) if available is not None else policy['memory_budget_bytes']
    cache = resources.get('cache', {})
    minimum = resources['max_dense_bytes'] * 3 + (cache.get('max_bytes', 0) if cache.get('enabled') else 0)
    if policy['worker_memory_bytes'] < minimum:
        raise ValueError('worker_memory_bytes must reserve at least three dense limits plus the worker cache')
    workers = min(policy['max_workers'], cpus // threads,
                  (memory - policy['parent_memory_bytes']) // policy['worker_memory_bytes'])
    if workers < 1:
        raise ValueError('CPU/memory admission cannot accommodate one training worker')
    return dict(policy, workers=workers, admitted_cpu_budget=cpus,
                admitted_memory_bytes=memory, memory_detection_available=available is not None)


@contextmanager
def thread_environment(threads):
    previous = {key: os.environ.get(key) for key in THREAD_ENV}
    for key in THREAD_ENV:
        os.environ[key] = str(threads)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


@contextmanager
def execution_context(plan, devices, gpu_lock=None):
    if plan is None:
        yield
        return
    from threadpoolctl import threadpool_limits
    token = _ACTIVE.set(dict(plan=plan, devices=devices, gpu_lock=gpu_lock))
    try:
        with thread_environment(plan['threads_per_worker']), threadpool_limits(plan['threads_per_worker']):
            yield
    finally:
        _ACTIVE.reset(token)


def gpu_parameters(name, device, index):
    if name == 'xgboost':
        return dict(device=f'cuda:{index}', tree_method='hist')
    if name == 'catboost':
        return dict(task_type='GPU', devices=str(index))
    return dict(device_type=device, gpu_device_id=index, deterministic=False, force_col_wise=False)


def watch_parent():
    parent = multiprocessing.parent_process()
    if parent is not None:
        def parent_exited():
            from multiprocessing.connection import wait
            wait([parent.sentinel])
            os._exit(1)
        threading.Thread(target=parent_exited, daemon=True).start()


def _isolated_gpu_call(operation, *args):
    # One fresh CUDA context; release it before the caller releases its GPU slot.
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context('spawn'),
                             initializer=watch_parent) as pool:
        try:
            return pool.submit(operation, *args).result()
        except BrokenProcessPool as error:
            raise RuntimeError('GPU subprocess terminated abruptly; requesting CPU fallback') from error


def _fit_estimator(factory, settings, X, y, options):
    return factory(**settings).fit(X, y, **options)


def accelerator_error(error):
    # Never turn arbitrary data/parameter/model failures into successful CPU fits.
    message = str(error).lower()
    return any(fragment in message for fragment in (
        'cuda', 'gpu', 'opencl', 'clget', 'out of memory', 'bad_alloc', 'no device'))


def probe_device(name, backend, index, threads):
    """Tiny capability fit, never flight data; detect XGBoost's silent CPU fallback."""
    import numpy as np
    X = np.asarray([[i, i % 3] for i in range(12)], dtype=float)
    y = np.arange(12) % 3
    if name == 'xgboost':
        from xgboost import XGBClassifier
        model = XGBClassifier(n_estimators=1, max_depth=1, n_jobs=threads,
                              **gpu_parameters(name, backend, index))
    elif name == 'catboost':
        from catboost import CatBoostClassifier
        model = CatBoostClassifier(iterations=1, depth=1, thread_count=threads,
            loss_function='MultiClass', allow_writing_files=False, verbose=False,
            **gpu_parameters(name, backend, index))
    else:
        from lightgbm import LGBMClassifier
        model = LGBMClassifier(n_estimators=1, num_leaves=2, min_child_samples=1,
            verbosity=-1, n_jobs=threads, **gpu_parameters(name, backend, index))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        model.fit(X, y)
    if name == 'xgboost':
        actual = json.loads(model.get_booster().save_config())['learner']['generic_param']['device']
        if not actual.startswith('cuda'):
            raise RuntimeError('GPU probe fell back to CPU')


def resolve_devices(models, plan):
    devices = {}
    if plan is None:
        return devices
    for model in models:
        name = model['name']
        result = dict(device='cpu', reason='CPU requested' if plan['accelerator'] == 'cpu' else 'CPU-only model')
        if name in GPU_MODELS and plan['accelerator'] == 'auto':
            backend = plan.get('lightgbm_gpu_backend', 'cuda') if name == 'lightgbm' else 'cuda'
            try:
                probe = _isolated_gpu_call if plan.get('isolate_gpu_fits') else lambda operation, *args: operation(*args)
                probe(probe_device, name, backend, plan.get('gpu_device', 0), plan['threads_per_worker'])
            except Exception as error:
                if not accelerator_error(error):
                    raise
                result = dict(device='cpu', reason=f'{type(error).__name__}: {error}; accelerator unavailable')
            else:
                result = dict(device=backend, reason='Capability fit succeeded')
        devices[name] = result
    return devices


def fit_booster(name, factory, parameters, X, y, *, sample_weight=None, fit_options=None):
    """Train optionally on GPU, record actual backend, leave CPU inference settings."""
    context = current_execution()
    parameters = dict(parameters)
    device = 'cpu'
    index = 0
    lock = None
    if context is not None:
        parameters['thread_count' if name == 'catboost' else 'n_jobs'] = context['plan']['threads_per_worker']
        device = context['devices'][name]['device']
        index = context['plan'].get('gpu_device', 0)
        lock = context['gpu_lock']
    runtime = dict(device=device, fallback=False, fit_attempts=1)
    if context is not None and name in context['devices']:
        runtime['reason'] = context['devices'][name].get('reason', 'Execution backend selected')
    options = dict(fit_options or {})
    if sample_weight is not None:
        options['sample_weight'] = sample_weight
    settings = dict(parameters)
    if device != 'cpu':
        settings.update(gpu_parameters(name, device, index))
        if name == 'catboost' and context is not None:
            for key in ('gpu_cat_features_storage', 'gpu_ram_part'):
                value = context['plan'].get(f'catboost_{key}')
                if value is not None:
                    settings[key] = value
    with lock if device != 'cpu' and lock is not None else nullcontext():
        try:
            if device != 'cpu' and context is not None and context['plan'].get('isolate_gpu_fits'):
                estimator = _isolated_gpu_call(_fit_estimator, factory, settings, X, y, options)
            else:
                estimator = factory(**settings).fit(X, y, **options)
            if device != 'cpu' and name == 'xgboost':
                actual = json.loads(estimator.get_booster().save_config())['learner']['generic_param']['device']
                if not actual.startswith('cuda'):
                    raise RuntimeError('GPU training fell back to CPU')
        except Exception as error:
            if device == 'cpu' or not accelerator_error(error):
                raise
            callback = _RETRY.get()
            if callback is not None:
                callback()
            runtime.update(device='cpu', fallback=True, fit_attempts=2,
                           reason=f'{type(error).__name__}: {error}')
            # Discard partial estimator before starting the CPU attempt.
            estimator = factory(**parameters).fit(X, y, **options)
    if name == 'xgboost':
        estimator.set_params(device='cpu', n_jobs=1)
    elif name == 'lightgbm' and context is not None:
        estimator.set_params(device_type='cpu', n_jobs=1)
        # Prediction passes num_threads explicitly; avoid native reset_parameter
        # after tiny fits (LightGBM can free the training dataset internally).
        estimator.booster_.params['num_threads'] = 1
    return estimator, runtime
