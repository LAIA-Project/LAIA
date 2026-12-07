"""Spawned fold workers; only the parent reads/writes the checkpoint ledger."""
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import multiprocessing
import os
import time
import threading

from laia_flights.cache import cache_from_resources, training_cache
from laia_flights.training.execution import execution_context, thread_environment

_WORKER = None


def _initialize(rows, labels, validation, resources, plan, devices, gpu_lock):
    global _WORKER
    # Exit even during native fits when a killed parent releases its writer lock.
    parent = multiprocessing.parent_process()
    if parent is not None:
        def parent_exited():
            from multiprocessing.connection import wait as wait_handle
            wait_handle([parent.sentinel])
            os._exit(1)
        threading.Thread(target=parent_exited, daemon=True).start()
    # No journal or journal connection is sent to children (spawn, never fork).
    _WORKER = (rows, labels, validation, resources, plan, devices, gpu_lock,
               cache_from_resources(resources))


def _fold(spec, number, train, valid):
    from laia_flights.training import FitBudget, _evaluate_fold
    rows, labels, validation, resources, plan, devices, gpu_lock, cache = _WORKER
    before = cache.statistics() if cache is not None else {}
    with execution_context(plan, devices, gpu_lock), training_cache(cache):
        budget = FitBudget(dict(resources, max_fits=2), dict(max_fits=2))
        outcome = _evaluate_fold(rows, labels, spec, validation, budget, number, train, valid)
    after = cache.statistics() if cache is not None else {}
    counters = {key: value - before.get(key, 0) for key, value in after.items()
                if isinstance(value, int) and key not in {'stored_bytes', 'entries', 'max_bytes', 'max_entries'}}
    return dict(outcome=outcome, fits=budget.fits, pid=os.getpid(), cache=counters)


def evaluate_seed(rows, labels, settings, seed, validation, resources, plan, devices, journal, budget, *, folds_override=None):
    from laia_flights.training import mean_scores
    from laia_flights.training.evaluation import chronological_folds
    import numpy as np
    # Re-admit after sampling and retained parent populations, before spawning.
    from laia_flights.training.execution import execution_plan
    plan = execution_plan(resources)
    folds = (folds_override if folds_override is not None else
             chronological_folds(rows, labels, settings[0]['configuration']['classes'], validation['folds'],
                                 allow_single=settings[0].get('search_protocol') == 'staged'))
    results = {spec['name']: {} for spec in settings}
    iterator = iter((dict(spec, classifier_seed=seed), number, train, valid)
                    for spec in settings for number, (train, valid) in enumerate(folds, 1))
    context = multiprocessing.get_context('spawn')
    lock = context.BoundedSemaphore(1)  # One GPU fit at a time across all workers.
    pending = {}
    worker_pids = set()
    cache_counts = {}
    maximum = 0
    exhausted = False
    reserved = 0
    started = time.monotonic()

    def accept(spec, number, payload, response, allowance):
        nonlocal reserved
        reserved -= allowance
        budget.fits += response['fits']
        journal.counts['classifier_fits_started'] += response['fits']
        worker_pids.add(response['pid'])
        for key, value in response['cache'].items():
            cache_counts[key] = cache_counts.get(key, 0) + value
        journal.finish('fold', payload, response['outcome'])
        results[spec['name']][number] = response['outcome']

    with thread_environment(plan['threads_per_worker']):
        executor = ProcessPoolExecutor(max_workers=plan['workers'], mp_context=context,
            initializer=_initialize,
            initargs=(rows, labels, validation, resources, plan, devices, lock))
        try:
            while pending or not exhausted:
                budget.check()
                while len(pending) < plan['workers'] and not exhausted:
                    try:
                        spec, number, train, valid = next(iterator)
                    except StopIteration:
                        exhausted = True
                        break
                    payload = journal.fold_payload(spec, number, train, valid)
                    found, result = journal.lookup('fold', payload, verify=lambda value:
                        value.get('status') in {'evaluated', 'failed'} and value.get('report', {}).get('fold') == number)
                    if found:
                        results[spec['name']][number] = result
                        continue
                    allowance = 2 if devices.get(spec['model']['name'], {}).get('device', 'cpu') != 'cpu' else 1
                    if budget.fits + reserved + allowance > budget.limit:
                        raise TimeoutError('Training exhausted configured max_fits before dispatch')
                    journal.start('fold', payload)
                    reserved += allowance
                    future = executor.submit(_fold, spec, number, train, valid)
                    pending[future] = spec, number, payload, allowance
                    maximum = max(maximum, len(pending))
                if not pending:
                    continue
                done, _ = wait(pending, timeout=0.1, return_when=FIRST_COMPLETED)
                for future in done:
                    spec, number, payload, allowance = pending.pop(future)
                    accept(spec, number, payload, future.result(), allowance)
        except BaseException:
            # Settle submitted work and persist successful results before releasing
            # the writer lock. No child is allowed to outlive the parent journal.
            for future in pending:
                future.cancel()
            executor.shutdown(wait=True, cancel_futures=True)
            for future, (spec, number, payload, allowance) in pending.items():
                if not future.cancelled() and future.exception() is None:
                    accept(spec, number, payload, future.result(), allowance)
            raise
        else:
            executor.shutdown(wait=True)
    reports = {}
    for spec in settings:
        ordered = [results[spec['name']][number] for number in range(1, len(folds) + 1)]
        failed = next((index for index, result in enumerate(ordered) if result['status'] != 'evaluated'), None)
        if failed is not None:
            reports[spec['name']] = dict(status='failed', reason=ordered[failed]['reason'],
                folds=[result['report'] for result in ordered[:failed + 1]])
        else:
            scores = mean_scores([result['report']['scores'] for result in ordered])
            reports[spec['name']] = dict(status='evaluated', folds=[r['report'] for r in ordered], scores=scores,
                fold_std={key: float(np.std([r['report']['scores'][key] for r in ordered])) for key in scores})
    return reports, dict(worker_pids=sorted(worker_pids), maximum_in_flight=maximum,
        worker_cache_counter_deltas=cache_counts, elapsed_seconds=time.monotonic() - started)
