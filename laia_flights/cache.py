"""Bounded, process-local training intermediates; never load disk cache files.

Only payloads produced inside this cache are deserialized. Independent copies
prevent a classifier or caller from mutating a later candidate's cached state.
Serving defaults to no cache; exported estimators retain all fitted transforms.
"""
from collections import Counter, OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import pickle
import sys

_ACTIVE = ContextVar('laia_training_cache', default=None)
_FIT = ContextVar('laia_training_fit_identity', default=None)


def current_cache():
    return _ACTIVE.get()


def runtime_identity():
    root = Path(__file__).resolve().parent
    sources = ['cache.py', 'features/__init__.py', 'training/configuration.py',
               'training/representations.py', 'models/predictor.py', 'models/registry.py',
               'models/catboost.py']
    libraries = {}
    for package in ['numpy', 'scipy', 'scikit-learn', 'joblib', 'pandas', 'catboost',
                    'imbalanced-learn', 'xgboost-cpu', 'xgboost', 'lightgbm']:
        try:
            libraries[package] = version(package)
        except PackageNotFoundError:
            libraries[package] = 'unavailable'
    return dict(protocol=1, python=list(sys.version_info[:3]), libraries=libraries,
                sources={name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                         for name in sources})


class TrainingCache:
    """LRU bounded by stored serialized payload bytes and entry count, not RSS."""
    def __init__(self, max_bytes, max_entries):
        if type(max_bytes) is not int or type(max_entries) is not int or min(max_bytes, max_entries) < 1:
            raise ValueError('Cache max_bytes and max_entries must be positive integers')
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self.identity = runtime_identity()
        self._entries = OrderedDict()
        self.bytes = 0
        self.counts = Counter()

    def key(self, *parts):
        raw = json.dumps([self.identity, *parts], sort_keys=True, allow_nan=False,
                         separators=(',', ':')).encode()
        return hashlib.sha256(raw).hexdigest()

    def fitted_identity(self, state):
        # Also defend transform reuse against caller mutation of a fitted copy.
        return hashlib.sha256(pickle.dumps(state, protocol=5)).hexdigest()

    def get(self, stage, key):
        slot = (stage, key)
        if slot not in self._entries:
            self.counts[stage + '_misses'] += 1
            return False, None
        self._entries.move_to_end(slot)
        self.counts[stage + '_hits'] += 1
        return True, pickle.loads(self._entries[slot])

    def put(self, stage, key, value):
        payload = pickle.dumps(value, protocol=5)
        if len(payload) > self.max_bytes:
            self.counts['oversized_skips'] += 1
            return
        slot = (stage, key)
        if slot in self._entries:
            self.bytes -= len(self._entries.pop(slot))
        while self._entries and (self.bytes + len(payload) > self.max_bytes or
                                 len(self._entries) >= self.max_entries):
            _, old = self._entries.popitem(last=False)
            self.bytes -= len(old)
            self.counts['evictions'] += 1
        self._entries[slot] = payload
        self.bytes += len(payload)

    def extract(self, records, config, extractor):
        # Model-specific experiment metadata never changes deterministic features.
        contract = {name: value for name, value in config.items() if name != 'experiment'}
        try:
            key = self.key(extractor.__module__, extractor.__qualname__, contract, records)
        except (TypeError, ValueError):
            # Preserve the extractor's own validation/errors for non-JSON inputs.
            self.counts['extraction_bypasses'] += 1
            return extractor(records, config)
        hit, value = self.get('extraction', key)
        if hit:
            return value
        value = self._extract_features(records, config, extractor)
        self.put('extraction', key, value)
        return value

    def _extract_features(self, records, config, extractor):
        from laia_flights.features import extract_rows, feature_rows, validate_batch
        if extractor not in (extract_rows, feature_rows) or not isinstance(records, list):
            return extractor(records, config)
        # Preserve the full profile's validation (including extra-field policy
        # and row diagnostics) before reusing any per-feature computation.
        if extractor is feature_rows:
            normalized = validate_batch(records, config)
        else:
            normalized = []
            size = config['max_batch_size']
            for start in range(0, len(records), size):
                normalized.extend(validate_batch(records[start:start + size], config))
        result = [{} for _ in normalized]
        contract = {name: value for name, value in config.items()
                    if name not in {'experiment', 'profiles', 'active_profile'}}
        for feature in config['profiles'][config['active_profile']]:
            source = feature['source']
            inputs = [{source: row[source]} for row in normalized]
            key = self.key(extractor.__module__, extractor.__qualname__, contract, feature, inputs)
            hit, column = self.get('extraction_atoms', key)
            if not hit:
                single = dict(config, active_profile='cache_atom', profiles={'cache_atom': [feature]})
                column = extractor(inputs, single)
                self.put('extraction_atoms', key, column)
            for row, values in zip(result, column):
                row.update(values)
        return result

    def statistics(self):
        return dict(self.counts, stored_bytes=self.bytes, entries=len(self._entries),
                    max_bytes=self.max_bytes, max_entries=self.max_entries,
                    scope='run', identity=self.key('runtime'))


def cache_from_resources(resources):
    options = resources.get('cache', {})
    return (TrainingCache(options['max_bytes'], options['max_entries'])
            if options.get('enabled', False) else None)


@contextmanager
def training_cache(cache):
    token = _ACTIVE.set(cache)
    try:
        yield cache
    finally:
        _ACTIVE.reset(token)


@contextmanager
def training_fit(records, labels, settings):
    cache = current_cache()
    key = None
    if cache is not None:
        contract = {name: value for name, value in settings['configuration'].items()
                    if name != 'experiment'}
        try:
            # Bind the full ordered train population, even if a selected feature
            # matrix happens to be identical on a different chronological fold.
            identity = ['train', contract, records, list(labels), settings.get('classifier_seed')]
            if settings.get('cache_identity') is not None:
                identity.append(settings['cache_identity'])
            key = cache.key(*identity)
        except (TypeError, ValueError):
            cache.counts['preprocessing_bypasses'] += 1
    token = _FIT.set(key)
    try:
        yield
    finally:
        _FIT.reset(token)


def fit_identity():
    return _FIT.get()
