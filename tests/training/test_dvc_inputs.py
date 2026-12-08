"""Development-only DVC admission, portable export lineage and resume guards."""
from copy import deepcopy
import builtins
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
import yaml

from laia_flights.checkpoint import TrainingJournal, file_digest, run_identity
from laia_flights.features import load_config
from laia_flights.data import dvc_inputs
from scripts.training import local_finalists, run_experiments
from scripts.training.finalist_contract import validate_bundle
from tests.training.test_training_resume import inputs  # noqa: F401


def write_pointer(repository):
    directory = repository / dvc_inputs.OUTPUT
    files = sorted(directory.iterdir(), key=lambda path: path.name)
    entries = [dict(md5=hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest(),
                    relpath=path.name) for path in files]
    checksum = hashlib.md5(json.dumps(entries, sort_keys=True).encode(),
                           usedforsecurity=False).hexdigest() + '.dir'
    (repository / dvc_inputs.POINTER).write_text(yaml.safe_dump(dict(outs=[
        dict(md5=checksum, size=sum(path.stat().st_size for path in files),
             nfiles=len(files), hash='md5', path='bts')])))


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    repository = tmp_path / 'repository'
    directory = repository / dvc_inputs.OUTPUT
    directory.mkdir(parents=True)
    archives = {}
    for partition in dvc_inputs.PARTITIONS:
        path = directory / f'flights-{partition}.zip'
        stream = io.StringIO(newline='')
        fields = ['FL_DATE', 'OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST', 'CRS_DEP_TIME',
                  'CRS_ARR_TIME', 'CRS_ELAPSED_TIME', 'DISTANCE', 'ARR_DELAY', 'CANCELLED', 'DIVERTED']
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for delay in (0, 25, 70):
            for repeat in range(2):
                writer.writerow(dict(FL_DATE=partition + '-01', OP_UNIQUE_CARRIER='AA',
                    ORIGIN='JFK', DEST='LAX', CRS_DEP_TIME=800, CRS_ARR_TIME=1100,
                    CRS_ELAPSED_TIME=180, DISTANCE=100 + delay * 10 + repeat,
                    ARR_DELAY=delay, CANCELLED=0, DIVERTED=0))
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('flights.csv', stream.getvalue())
        archives[partition] = dict(partition=partition, filename=path.name,
                                   sha256=file_digest(path), bytes=path.stat().st_size)
    (directory / 'manifest.json').write_text(json.dumps(dict(archives=archives)))
    write_pointer(repository)
    calls = []

    def command(root, *arguments):
        assert root == repository
        calls.append(arguments)
        return dvc_inputs.DVC_VERSION if arguments == ('--version',) else '{}'

    monkeypatch.setattr(dvc_inputs, '_dvc', command)
    return repository, calls


def test_dvc_inputs_verify_all_development_bytes_and_fetch_only_explicitly(snapshot):
    repository, calls = snapshot
    paths, provenance = dvc_inputs.development_inputs(repository)
    assert len(paths) == 21 and provenance['pointer'] == 'data/raw/bts.dvc'
    assert calls == [('--version',), ('status', '--json', 'data/raw/bts.dvc')]
    dvc_inputs.verify_recorded_inputs(paths, provenance)
    calls.clear()
    assert dvc_inputs.development_inputs(repository, pull=True) == (paths, provenance)
    assert calls == [('--version',), ('pull', 'data/raw/bts.dvc'),
                     ('status', '--json', 'data/raw/bts.dvc')]


@pytest.mark.parametrize('change,match', [
    ('q4', 'exactly January'),
    ('traversal', 'filename/identity'),
    ('archive', 'checksum/size'),
    ('pointer', 'directory bytes'),
    ('manifest', 'directory bytes'),
    ('extra', 'unexpected files'),
    ('symlink', 'symbolic links'),
])
def test_dvc_inputs_fail_closed_on_unreviewed_or_unsafe_data(snapshot, change, match):
    repository, _ = snapshot
    directory = repository / dvc_inputs.OUTPUT
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    first = directory / manifest['archives']['2022-01']['filename']
    if change == 'q4':
        manifest['archives']['2023-10'] = manifest['archives'].pop('2023-09')
        manifest_path.write_text(json.dumps(manifest))
    elif change == 'traversal':
        manifest['archives']['2022-01']['filename'] = '../elsewhere.zip'
        manifest_path.write_text(json.dumps(manifest))
    elif change == 'archive':
        first.write_bytes(b'changed archive')
    elif change == 'pointer':
        path = repository / dvc_inputs.POINTER
        content = yaml.safe_load(path.read_text())
        content['outs'][0]['md5'] = '0' * 32 + '.dir'
        path.write_text(yaml.safe_dump(content))
    elif change == 'manifest':
        manifest['note'] = 'not in the reviewed snapshot'
        manifest_path.write_text(json.dumps(manifest))
    elif change == 'extra':
        (directory / 'unreviewed.zip').write_bytes(b'extra')
    else:
        other = repository / 'elsewhere.zip'
        first.rename(other)
        first.symlink_to(other)
    with pytest.raises(ValueError, match=match):
        dvc_inputs.development_inputs(repository)


def test_dvc_status_and_client_failures_do_not_fall_back(snapshot, monkeypatch):
    repository, _ = snapshot
    monkeypatch.setattr(dvc_inputs, '_dvc', lambda root, *args:
                        dvc_inputs.DVC_VERSION if args == ('--version',) else '{"data/raw/bts.dvc": ["modified"]}')
    with pytest.raises(ValueError, match='missing or modified'):
        dvc_inputs.development_inputs(repository)
    monkeypatch.setattr(dvc_inputs, '_dvc', lambda *args: '3.0.0')
    with pytest.raises(ValueError, match='3.67.1'):
        dvc_inputs.development_inputs(repository)


def test_dvc_cli_failures_are_explicit_and_do_not_leak_command_output(tmp_path, monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError('dvc')
    monkeypatch.setattr(subprocess, 'run', missing)
    with pytest.raises(RuntimeError, match='requirements-dvc.txt'):
        dvc_inputs._dvc(tmp_path, '--version')
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs:
                        subprocess.CompletedProcess(args, 1, '', 'private connection details'))
    with pytest.raises(RuntimeError, match='DVC pull failed') as failure:
        dvc_inputs._dvc(tmp_path, 'pull', dvc_inputs.POINTER)
    assert 'private' not in str(failure.value)


def test_dvc_pointer_changes_invalidate_resume_even_for_identical_archives(snapshot, tmp_path):
    repository, _ = snapshot
    paths, provenance = dvc_inputs.development_inputs(repository)
    config = json.loads(Path('configs/training/compact.json').read_text())
    first = run_identity(paths, config, load_config(), data_provenance=provenance)
    output = tmp_path / 'journal'
    with TrainingJournal(output, first):
        pass
    pointer = repository / dvc_inputs.POINTER
    pointer.write_text(pointer.read_text() + '# new reviewed pointer bytes\n')
    with pytest.raises(ValueError, match='provenance changed'):
        run_identity(paths, config, load_config(), data_provenance=provenance)
    _, changed = dvc_inputs.development_inputs(repository)
    second = run_identity(paths, config, load_config(), data_provenance=changed)
    assert first['archives'] == second['archives'] and first != second
    with pytest.raises(ValueError, match='Resume identity mismatch'):
        with TrainingJournal(output, second, resume=True):
            pass


def test_dvc_cli_defaults_to_verified_inputs_and_dry_run_never_fetches(snapshot, monkeypatch, tmp_path):
    repository, _ = snapshot
    paths, provenance = dvc_inputs.development_inputs(repository)
    calls = []
    def resolve(*, pull=False):
        calls.append(pull)
        return paths, provenance
    monkeypatch.setattr(dvc_inputs, 'development_inputs', resolve)
    def export(files, output, config, features, **options):
        assert files == paths and options == dict(data_provenance=provenance)
        return dict(finalists=[])
    monkeypatch.setattr(local_finalists, 'export_finalists', export)
    arguments = ['run_experiments', '--experiment', 'configs/training/temporal-large.json',
                 '--output', str(tmp_path / 'run')]
    monkeypatch.setattr(sys, 'argv', [*arguments, '--dry-run'])
    assert run_experiments.main() == 0 and not calls
    monkeypatch.setattr(sys, 'argv', arguments)
    assert run_experiments.main() == 0 and calls == [False]
    monkeypatch.setattr(sys, 'argv', [*arguments, '--dvc-pull'])
    assert run_experiments.main() == 0 and calls == [False, True]
    monkeypatch.setattr(sys, 'argv', [*arguments, '--dvc-data'])
    assert run_experiments.main() == 0 and calls == [False, True, False]
    monkeypatch.setattr(sys, 'argv', [*arguments, '--dvc-data', '--data', 'unreviewed.csv'])
    with pytest.raises(SystemExit) as failure:
        run_experiments.main()
    assert failure.value.code == 2 and calls == [False, True, False]
    monkeypatch.setattr(sys, 'argv', [*arguments, '--dvc-pull', '--data', 'unreviewed.csv'])
    with pytest.raises(SystemExit) as failure:
        run_experiments.main()
    assert failure.value.code == 2


def test_explicit_data_override_has_no_dvc_lineage_or_access(monkeypatch, tmp_path):
    def forbidden(**kwargs):
        pytest.fail('Explicit local data must not access DVC')
    monkeypatch.setattr(dvc_inputs, 'development_inputs', forbidden)
    observed = {}
    def export(files, output, config, features, **options):
        observed.update(files=files, options=options)
        return dict(finalists=[])
    monkeypatch.setattr(local_finalists, 'export_finalists', export)
    monkeypatch.setattr(sys, 'argv', ['run_experiments', '--experiment',
        'configs/training/temporal-large.json', '--data', 'synthetic.csv',
        '--output', str(tmp_path / 'run')])
    assert run_experiments.main() == 0
    assert observed == dict(files=[Path('synthetic.csv')], options={})


def test_default_dvc_mismatch_fails_without_training_or_local_fallback(monkeypatch, tmp_path):
    def mismatch(**kwargs):
        raise ValueError('DVC development directory bytes differ')
    monkeypatch.setattr(dvc_inputs, 'development_inputs', mismatch)
    monkeypatch.setattr(local_finalists, 'export_finalists',
                        lambda *args, **kwargs: pytest.fail('Must not start training'))
    monkeypatch.setattr(sys, 'argv', ['run_experiments', '--experiment',
        'configs/training/temporal-large.json', '--output', str(tmp_path / 'run')])
    with pytest.raises(SystemExit) as failure:
        run_experiments.main()
    assert failure.value.code == 2
    assert not (tmp_path / 'run').exists()


def test_dvc_directory_digest_matches_real_pinned_client(snapshot, monkeypatch):
    pytest.importorskip('dvc')
    repository, _ = snapshot
    executable = str(Path(sys.executable).parent / ('dvc.exe' if os.name == 'nt' else 'dvc'))
    monkeypatch.undo()
    monkeypatch.setenv('DVC_NO_ANALYTICS', '1')
    subprocess.run([executable, 'init', '--no-scm'], cwd=repository, check=True, capture_output=True)
    subprocess.run([executable, 'config', 'core.analytics', 'false'], cwd=repository,
                   check=True, capture_output=True)
    subprocess.run([executable, 'add', dvc_inputs.OUTPUT], cwd=repository, check=True, capture_output=True)
    monkeypatch.setenv('PATH', str(Path(sys.executable).parent) + os.pathsep + os.environ.get('PATH', ''))
    paths, _ = dvc_inputs.development_inputs(repository)
    assert len(paths) == 21


@pytest.mark.parametrize('selected', [False, True])
def test_dvc_provenance_survives_export_and_preparation(snapshot, inputs, tmp_path, selected, monkeypatch):  # noqa: F811
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    repository, _ = snapshot
    paths, provenance = dvc_inputs.development_inputs(repository)
    config, _, output = inputs
    if selected:
        from tests.training.test_compact_search import compact_inputs
        config, _, output = compact_inputs.__wrapped__(tmp_path)
    manifest = local_finalists.export_finalists(paths, output, config, load_config(),
                                                data_provenance=provenance)
    assert manifest['data_provenance'] == provenance
    if selected:
        thin = output / manifest['vm_bundle_path']
        assert json.loads((thin / 'manifest.json').read_text())['data_provenance'] == provenance
    prepared = prepare_bundle(tmp_path, str(output.relative_to(tmp_path) / 'manifest.json'),
                              tmp_path / 'prepared', load_config())
    assert prepared['data_provenance'] == provenance
    original_import = builtins.__import__
    def without_optional_client(name, *args, **kwargs):
        if name.split('.')[0] in {'yaml', 'dvc', 'dvc_data'}:
            pytest.fail('CI/Delivery lineage verification must not import optional DVC dependencies')
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as context:
        context.setattr(builtins, '__import__', without_optional_client)
        validate_bundle(prepared, tmp_path / 'prepared/blobs', config, load_config())
    modified = deepcopy(manifest)
    modified['data_provenance']['archives'][0]['sha256'] = '0' * 64
    with pytest.raises(ValueError, match='differs from exported'):
        validate_bundle(modified, output / 'blobs', config, load_config())
