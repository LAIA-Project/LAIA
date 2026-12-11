"""Publish an immutable selected-only VM bundle; preserve the complete local run."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import tempfile

from laia_flights.checkpoint import atomic_json, digest, file_digest
from scripts.training.seed_policy import BEST_VALIDATION


def _copy(source, destination, expected):
    if source.is_symlink() or destination.is_symlink():
        raise ValueError('VM bundle files cannot be symbolic links')
    if file_digest(source) != expected:
        raise ValueError('VM bundle source checksum mismatch')
    if destination.exists() and file_digest(destination) == expected:
        return
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            temporary = Path(stream.name)
            with source.open('rb') as original:
                shutil.copyfileobj(original, stream)
            stream.flush()
            os.fsync(stream.fileno())
        if file_digest(temporary) != expected:
            raise ValueError('VM bundle copy checksum mismatch')
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def publish_vm_bundle(manifest, output, experiment, features):
    from scripts.training.finalist_contract import (
        population_evidence_files, require_standalone_bundle, validate_bundle,
    )
    require_standalone_bundle(experiment)
    thin = deepcopy(manifest)
    thin.pop('vm_bundle_path', None)
    thin.pop('learning_curve_sha256', None)
    thin['artifact_scope'] = 'selected_only'
    if thin.get('version') != 3 or thin.get('seed_policy') != BEST_VALIDATION:
        raise ValueError('Selected-only bundles require the validation seed policy')
    relative = 'vm-candidates/' + digest(thin)
    root = Path(output)
    directory = root / relative
    for path in [root / 'vm-candidates', directory, directory / 'blobs']:
        if path.is_symlink():
            raise ValueError('VM bundle directories cannot be symbolic links')
        path.mkdir(parents=True, exist_ok=True)
    hashes = {item['selected_member']['sha256'] for item in thin['finalists']}
    for value in hashes:
        _copy(root / 'blobs' / value, directory / 'blobs' / value, value)
    if {path.name for path in (directory / 'blobs').iterdir()} != hashes:
        raise ValueError('Selected-only bundle contains unexpected model files')
    _copy(root / 'validation.json', directory / 'validation.json', thin['validation_sha256'])
    if 'selection_sha256' in thin:
        _copy(root / 'selection.json', directory / 'selection.json', thin['selection_sha256'])
    for name, value in thin.get('population_evidence', {}).items():
        if name not in population_evidence_files(False):
            raise ValueError('Unexpected VM population evidence file')
        _copy(root / name, directory / name, value)
    atomic_json(directory / 'manifest.json', thin)
    validate_bundle(thin, directory / 'blobs', experiment, features)
    atomic_json(root / 'vm-candidates/index.json', dict(path=relative + '/manifest.json',
        manifest_sha256=file_digest(directory / 'manifest.json'), candidates=len(thin['finalists'])))
    return relative
