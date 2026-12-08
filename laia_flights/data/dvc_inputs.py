"""Admit development-only DVC inputs and validate portable frozen-run lineage."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from laia_flights.checkpoint import file_digest

REPOSITORY = Path(__file__).resolve().parents[2]
POINTER = 'data/raw/bts.dvc'
OUTPUT = 'data/raw/bts'
DVC_VERSION = '3.67.1'
PARTITIONS = tuple(f'{year}-{month:02d}' for year in (2022, 2023)
                   for month in range(1, 13 if year == 2022 else 10))


def _local_path(root, relative):
    path = root
    for part in Path(relative).parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f'DVC development inputs cannot contain symbolic links: {relative}')
    return path


def _regular_file(root, relative):
    path = _local_path(root, relative)
    if not path.is_file():
        raise ValueError(f'Missing DVC development input: {relative}; restore explicitly with --dvc-pull')
    return path


def _dvc(repository, *arguments):
    try:
        result = subprocess.run(['dvc', *arguments], cwd=repository, check=False,
                                capture_output=True, text=True)
    except FileNotFoundError as error:
        raise RuntimeError('DVC is required for --dvc-data; install requirements-dvc.txt') from error
    if result.returncode:
        raise RuntimeError(f'DVC {arguments[0]} failed (exit {result.returncode}); '
                           'check the local DVC client, snapshot and remote access')
    return result.stdout.strip()


def _snapshot(repository):
    # YAML is optional for explicit --data runs and never imported by serving.
    import yaml

    pointer = _regular_file(repository, POINTER)
    try:
        content = yaml.safe_load(pointer.read_text())
    except yaml.YAMLError as error:
        raise ValueError('Invalid development DVC pointer YAML') from error
    outs = content.get('outs') if isinstance(content, dict) else None
    if not isinstance(outs, list) or len(outs) != 1 or not isinstance(outs[0], dict):
        raise ValueError('Development DVC pointer must contain exactly one directory output')
    out = outs[0]
    if (out.get('path') != 'bts' or out.get('hash') != 'md5' or
            not isinstance(out.get('md5'), str) or not re.fullmatch(r'[a-f0-9]{32}\.dir', out['md5']) or
            out.get('nfiles') != 22 or type(out.get('size')) is not int or out['size'] < 1):
        raise ValueError('Invalid development DVC directory pointer')
    manifest_path = _regular_file(repository, OUTPUT + '/manifest.json')
    manifest = json.loads(manifest_path.read_text())
    entries = manifest.get('archives') if isinstance(manifest, dict) else None
    if not isinstance(entries, dict) or set(entries) != set(PARTITIONS):
        raise ValueError('DVC development manifest must contain exactly January 2022-September 2023')
    archives = []
    paths = []
    directory_entries = []
    for partition in PARTITIONS:
        entry = entries[partition]
        if not isinstance(entry, dict):
            raise ValueError(f'Invalid DVC archive entry: {partition}')
        name = entry.get('filename')
        if (not isinstance(name, str) or not name or Path(name).name != name or
                '/' in name or '\\' in name or not name.endswith('.zip') or
                entry.get('partition') != partition or
                not isinstance(entry.get('sha256'), str) or
                not re.fullmatch('[a-f0-9]{64}', entry['sha256']) or
                type(entry.get('bytes')) is not int or entry['bytes'] < 1):
            raise ValueError(f'Invalid DVC archive filename/identity: {partition}')
        path = _regular_file(repository, OUTPUT + '/' + name)
        if path.stat().st_size != entry['bytes'] or file_digest(path) != entry['sha256']:
            raise ValueError(f'DVC development archive checksum/size mismatch: {partition}')
        paths.append(path)
        archives.append(dict(partition=partition, name=name, sha256=entry['sha256'], bytes=entry['bytes']))
    if len(set(paths)) != len(PARTITIONS):
        raise ValueError('DVC development manifest repeats an archive')
    files = [manifest_path, *paths]
    if set((repository / OUTPUT).iterdir()) != set(files):
        raise ValueError('DVC development directory contains unversioned or unexpected files')
    # DVC directory objects hash sorted JSON entries with MD5s of exact file bytes.
    for path in sorted(files, key=lambda value: value.name):
        checksum = hashlib.md5(usedforsecurity=False)
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                checksum.update(block)
        directory_entries.append(dict(md5=checksum.hexdigest(), relpath=path.name))
    directory_md5 = hashlib.md5(json.dumps(directory_entries, sort_keys=True).encode(),
                               usedforsecurity=False).hexdigest() + '.dir'
    if (directory_md5 != out['md5'] or
            sum(path.stat().st_size for path in files) != out['size']):
        raise ValueError('DVC development directory bytes differ from the reviewed pointer')
    return paths, dict(kind='dvc', pointer=POINTER, pointer_sha256=file_digest(pointer),
                       output=OUTPUT, md5=out['md5'], manifest_sha256=file_digest(manifest_path),
                       dvc_version=DVC_VERSION, archives=archives)


def development_inputs(repository=REPOSITORY, *, pull=False):
    """Verify local bytes; a separately requested pull is the only network action."""
    repository = Path(repository).resolve(strict=True)
    _regular_file(repository, POINTER)
    _local_path(repository, OUTPUT)
    if _dvc(repository, '--version') != DVC_VERSION:
        raise ValueError(f'DVC {DVC_VERSION} is required for --dvc-data')
    if pull:
        _dvc(repository, 'pull', POINTER)
    status = json.loads(_dvc(repository, 'status', '--json', POINTER))
    if status != {}:
        raise ValueError('DVC development data is missing or modified; restore explicitly with --dvc-pull')
    return _snapshot(repository)


def validate_provenance(value, archives):
    """Check portable lineage without requiring DVC or development data in CI/VM."""
    if (not isinstance(value, dict) or
            set(value) != {'kind', 'pointer', 'pointer_sha256', 'output', 'md5',
                           'manifest_sha256', 'dvc_version', 'archives'} or
            value['kind'] != 'dvc' or value['pointer'] != POINTER or value['output'] != OUTPUT or
            value['dvc_version'] != DVC_VERSION or
            any(not isinstance(value[key], str) or not re.fullmatch('[a-f0-9]{64}', value[key])
                for key in ('pointer_sha256', 'manifest_sha256')) or
            not isinstance(value['md5'], str) or not re.fullmatch(r'[a-f0-9]{32}\.dir', value['md5'])):
        raise ValueError('Invalid DVC development provenance')
    entries = value['archives']
    if not isinstance(entries, list) or len(entries) != len(PARTITIONS):
        raise ValueError('DVC provenance must cover all 21 development archives')
    for partition, entry in zip(PARTITIONS, entries):
        if (not isinstance(entry, dict) or set(entry) != {'partition', 'name', 'sha256', 'bytes'} or
                entry['partition'] != partition or not isinstance(entry['name'], str) or
                Path(entry['name']).name != entry['name'] or '/' in entry['name'] or '\\' in entry['name'] or
                not entry['name'].endswith('.zip') or type(entry['bytes']) is not int or entry['bytes'] < 1 or
                not isinstance(entry['sha256'], str) or not re.fullmatch('[a-f0-9]{64}', entry['sha256'])):
            raise ValueError('Invalid DVC development archive provenance')
    expected = [dict(name=entry['name'], sha256=entry['sha256']) for entry in entries]
    if len({entry['name'] for entry in entries}) != len(PARTITIONS) or archives != expected:
        raise ValueError('DVC provenance differs from exported development archives')


def verify_recorded_inputs(paths, provenance):
    """Recheck the original pointer and bytes at run boundaries, including resume."""
    if not paths:
        raise ValueError('DVC provenance requires development archives')
    paths = [Path(path).absolute() for path in paths]
    root = paths[0].parent.parents[2]
    current_paths, current = _snapshot(root)
    validate_provenance(provenance, [dict(name=Path(path).name, sha256=file_digest(path)) for path in paths])
    if current_paths != paths or current != provenance:
        raise ValueError('DVC development provenance changed during execution or before resume')
