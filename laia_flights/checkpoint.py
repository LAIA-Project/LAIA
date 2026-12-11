"""Atomic, single-writer joint-search checkpoints containing JSON task results."""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

from laia_flights.cache import runtime_identity

_ACTIVE = ContextVar('laia_training_journal', default=None)


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def file_digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def run_identity(paths, experiment, features, *, data_provenance=None,
                 history_timezones=None, history_store_path=None, paired_baseline_path=None):
    paths = tuple(paths)
    root = Path(__file__).resolve().parents[1]
    sources = [*sorted((root / 'laia_flights').rglob('*.py')),
               *sorted((root / 'scripts/training').glob('*.py'))]
    libraries = {}
    for package in ['xgboost-cpu', 'xgboost', 'lightgbm', 'jsonschema']:
        try:
            libraries[package] = version(package)
        except PackageNotFoundError:
            libraries[package] = 'unavailable'
    extra = {}
    if data_provenance is not None:
        from laia_flights.data.dvc_inputs import verify_recorded_inputs
        verify_recorded_inputs(paths, data_provenance)
        extra['data_provenance'] = data_provenance
    if experiment['validation'].get('search_protocol') in {'staged', 'compact'}:
        from laia_flights.training.baselines import catalog_path
        extra['baseline_catalog_sha256'] = file_digest(catalog_path(experiment))
    natural = experiment.get('compact_search', {}).get('natural_history_features')
    if history_store_path is not None and natural is None:
        raise ValueError('A history store requires compact natural_history_features')
    if paired_baseline_path is not None:
        if natural is None:
            raise ValueError('A paired baseline requires natural_history_features')
        directory = Path(paired_baseline_path)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError('A regular baseline bundle directory is required')
        names = ('manifest.json', 'paired_population.json', 'pairing_provenance.json', 'validation_population.json')
        extra['paired_baseline'] = {}
        for name in names:
            path = directory / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f'Baseline evidence is missing or unsafe: {name}')
            extra['paired_baseline'][name] = file_digest(path)
    if natural is not None and history_timezones is None:
        raise ValueError('Natural-history checkpoints require a pinned airport mapping')
    if history_timezones is not None:
        from laia_flights.data.airport_timezones import AirportTimezones
        from laia_flights.features import with_profile
        from laia_flights.training.history_store import history_store_identity, open_history_store
        if not isinstance(history_timezones, AirportTimezones):
            raise ValueError('History checkpoints require an AirportTimezones mapping')
        if natural is not None and history_timezones.sha256 != natural['airport_source_sha256']:
            raise ValueError('History airport source does not match experiment configuration')
        sampler_features = with_profile(features, 'cyclical_with_arrival')
        if history_store_path is None:
            extra['history'] = dict(
                identity=history_store_identity(paths, sampler_features, history_timezones),
                storage='rebuilt',
            )
        else:
            store, metadata = open_history_store(paths, history_store_path, sampler_features, history_timezones)
            with store:
                extra['history'] = dict(storage='verified_snapshot', **metadata)
        extra['history']['holdout_cutoff'] = (
            'scheduled_departure' if experiment.get('compact_search', {}).get('rolling_holdout_history', False)
            else 'fit_boundary')
    return dict(version=1, experiment=experiment, features=features, **extra,
        archives=[dict(path=str(Path(path).resolve()), sha256=file_digest(path)) for path in paths],
        runtime=runtime_identity(), extra_libraries=libraries,
        sources={path.relative_to(root).as_posix(): file_digest(path) for path in sources})


def atomic_json(path, value):
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                prefix=path.name + '.tmp-', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        if hasattr(os, 'O_DIRECTORY'):
            descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class TrainingJournal:
    def __init__(self, output, identity, *, resume=False):
        self.output = Path(output)
        self.identity = identity
        self.resume = resume
        self.connection = None
        self.lock = None
        self.populations = {}
        self.counts = Counter()
        self.complete = False
        self.session = None

    def __enter__(self):
        if self.output.is_symlink():
            raise ValueError('Checkpoint output cannot be a symbolic link')
        if self.resume:
            if not self.output.is_dir() or not (self.output / 'checkpoint.sqlite3').is_file():
                raise ValueError('Resume requires an existing checkpointed run')
        else:
            self.output.mkdir(parents=True, exist_ok=False)
        for name in ['checkpoint.sqlite3', 'run.lock', 'blobs', 'staging']:
            if (self.output / name).is_symlink():
                raise ValueError('Checkpoint paths cannot be symbolic links')
        try:
            self.lock = (self.output / 'run.lock').open('a+b')
            if os.name == 'nt':
                import msvcrt
                self.lock.write(b'0')
                self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.connection = sqlite3.connect(self.output / 'checkpoint.sqlite3')
            self.connection.execute('PRAGMA journal_mode=WAL')
            self.connection.execute('PRAGMA synchronous=FULL')
            self.connection.executescript('''
                CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS tasks (
                    key TEXT PRIMARY KEY, stage TEXT NOT NULL, status TEXT NOT NULL,
                    payload TEXT, checksum TEXT, attempts INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY, started TEXT NOT NULL, status TEXT NOT NULL, statistics TEXT);
            ''')
            existing = self.connection.execute("SELECT value FROM metadata WHERE name='identity'").fetchone()
            if self.resume:
                if existing is None or existing[0] != canonical(self.identity):
                    raise ValueError('Resume identity mismatch: data/configuration/code/runtime changed')
                if self.connection.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                    raise ValueError('Checkpoint database integrity verification failed')
            else:
                self.connection.execute("INSERT INTO metadata VALUES ('identity', ?)", (canonical(self.identity),))
            self.connection.commit()
            self.session = self.connection.execute(
                "INSERT INTO sessions(started,status) VALUES (?,'running')",
                (datetime.now(timezone.utc).isoformat(),)).lastrowid
            self.connection.commit()
            (self.output / 'blobs').mkdir(exist_ok=True)
            (self.output / 'staging').mkdir(exist_ok=True)
            self._state('running')
            return self
        except BaseException:
            self._close()
            raise

    def _close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        if self.lock is not None:
            self.lock.close()  # OS lock is released even after process termination.
            self.lock = None

    def __exit__(self, kind, value, traceback):
        try:
            self._state('interrupted' if kind is not None else 'complete' if self.complete else 'incomplete')
        finally:
            self._close()

    def _state(self, status):
        statistics = self.statistics()
        with self.connection:
            self.connection.execute('UPDATE sessions SET status=?,statistics=? WHERE id=?',
                                    (status, canonical(statistics), self.session))
        atomic_json(self.output / 'run_state.json', dict(status=status,
            recorded_at=datetime.now(timezone.utc).isoformat(), run_identity=digest(self.identity),
            **statistics))

    def statistics(self):
        complete, attempts = self.connection.execute(
            "SELECT SUM(status='complete'), SUM(attempts) FROM tasks").fetchone()
        return dict(self.counts, completed_task_records=int(complete or 0),
                    task_attempts_started=int(attempts or 0))

    def population(self, seed, rows, labels, validation, counts, *, scope=None):
        identity = digest([rows, labels, validation, counts])
        name = f'population:{seed}' if scope is None else f'population:{scope}:{seed}'
        existing = self.connection.execute('SELECT value FROM metadata WHERE name=?', (name,)).fetchone()
        if existing is not None and existing[0] != identity:
            raise ValueError('Resume sampled population mismatch')
        with self.connection:
            self.connection.execute('INSERT OR IGNORE INTO metadata VALUES (?, ?)', (name, identity))
        self.populations[seed] = identity

    def fold_payload(self, spec, number, train, valid):
        seed = spec['classifier_seed']
        return dict(candidate=digest(spec), seed=seed, fold=number,
                    population=self.populations[seed], train=digest(train), valid=digest(valid))

    def lookup(self, stage, payload, verify=None):
        key = digest([stage, payload])
        saved = self.connection.execute(
            'SELECT status,payload,checksum FROM tasks WHERE key=?', (key,)).fetchone()
        if saved is not None and saved[0] == 'complete':
            try:
                if hashlib.sha256(saved[1].encode()).hexdigest() != saved[2]:
                    raise ValueError('Task checksum mismatch')
                envelope = json.loads(saved[1])
                if envelope['key'] != key or envelope['stage'] != stage or not isinstance(envelope['result'], dict):
                    raise ValueError('Task envelope mismatch')
                result = envelope['result']
                if verify is not None and not verify(result):
                    raise ValueError('Task artifact verification failed')
            except (ValueError, KeyError, TypeError, OSError):
                self.counts['invalidated_tasks'] += 1
            else:
                self.counts['reused_tasks'] += 1
                return True, result
        elif saved is not None:
            self.counts['retried_unfinished_tasks'] += 1
        return False, None

    def start(self, stage, payload):
        key = digest([stage, payload])
        with self.connection:
            self.connection.execute('''INSERT INTO tasks(key,stage,status,attempts) VALUES (?,?,'running',1)
                ON CONFLICT(key) DO UPDATE SET status='running',attempts=attempts+1''', (key, stage))

    def finish(self, stage, payload, result):
        key = digest([stage, payload])
        encoded = canonical(dict(key=key, stage=stage, result=result))
        with self.connection:
            self.connection.execute("UPDATE tasks SET status='complete',payload=?,checksum=? WHERE key=?",
                (encoded, hashlib.sha256(encoded.encode()).hexdigest(), key))
        self.counts['computed_tasks'] += 1
        return result

    def task(self, stage, payload, operation, verify=None):
        found, result = self.lookup(stage, payload, verify)
        if found:
            return result
        self.start(stage, payload)
        return self.finish(stage, payload, operation())

    def valid_model(self, member):
        value = member.get('sha256', '')
        if not isinstance(value, str) or re.fullmatch('[a-f0-9]{64}', value) is None:
            return False
        path = self.output / 'blobs' / value
        return path.is_file() and not path.is_symlink() and file_digest(path) == value

    def publish_model(self, path):
        value = file_digest(path)
        destination = self.output / 'blobs' / value
        if destination.is_symlink():
            raise ValueError('Model blob cannot be a symbolic link')
        with Path(path).open('rb') as stream:
            os.fsync(stream.fileno())
        os.replace(path, destination)
        return value


def current_journal():
    return _ACTIVE.get()


@contextmanager
def journal_context(journal):
    token = _ACTIVE.set(journal)
    try:
        yield journal
    finally:
        _ACTIVE.reset(token)
