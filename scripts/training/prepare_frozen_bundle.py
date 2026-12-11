"""Verify a reviewed checkout bundle and stage its exact VM candidates."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from laia_flights.checkpoint import atomic_json, file_digest
from laia_flights.features import load_config
from scripts.training.finalist_contract import validate_bundle
from scripts.training.seed_policy import BEST_VALIDATION, vm_members
from scripts.training.vm_bundle import _copy


def repository_file(repository, relative):
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Frozen bundle paths must stay inside the reviewed checkout')
    root = Path(repository).resolve(strict=True)
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError('Frozen bundle paths cannot contain symbolic links')
    if not path.is_file():
        raise ValueError(f'Frozen bundle file is missing: {relative}')
    return path


def prepare_bundle(repository, relative_manifest, output=None, features=None):
    repository = Path(repository).resolve(strict=True)
    source = repository_file(repository, relative_manifest)
    manifest = json.loads(source.read_text())
    if not isinstance(manifest, dict) or not isinstance(manifest.get('experiment'), dict):
        raise ValueError('Frozen bundle must carry its reviewed experiment configuration')
    experiment = manifest['experiment']
    from scripts.training.finalist_contract import population_evidence_files, require_standalone_bundle
    require_standalone_bundle(experiment)
    features = load_config(repository / 'configs/flight_features.json') if features is None else features
    directory = source.parent
    audits = []
    if manifest.get('seed_policy') == BEST_VALIDATION:
        audits.append('validation.json')
    if experiment.get('validation', {}).get('search_protocol') in {'staged', 'compact'}:
        audits.append('selection.json')
    if 'population_evidence' in manifest:
        audits.extend(population_evidence_files(False))
    for name in audits:
        repository_file(repository, (directory / name).relative_to(repository))
    for finalist in manifest['finalists']:
        for member in finalist['members']:
            if (manifest.get('artifact_scope') != 'selected_only' or
                    member['seed'] == finalist['selected_member']['seed']):
                repository_file(repository, (directory / 'blobs' / member['sha256']).relative_to(repository))
    if 'learning_curve_sha256' in manifest:
        repository_file(repository, (directory / 'learning_curve.json').relative_to(repository))
        curve = json.loads((directory / 'learning_curve.json').read_text())
        for groups in curve['sizes'].values():
            for group in groups.values():
                for member in group['members']:
                    relative = directory.relative_to(repository) / member['artifact_path']
                    repository_file(repository, relative)
    validate_bundle(manifest, directory / 'blobs', experiment, features)
    if output is None:
        return manifest

    output = Path(output)
    if output.exists() or output.is_symlink() or any(parent.is_symlink() for parent in output.parents):
        raise ValueError('Prepared bundle output must be a new directory without symbolic links')
    prepared = deepcopy(manifest)
    prepared.pop('vm_bundle_path', None)
    if prepared.get('seed_policy') == BEST_VALIDATION:
        prepared['artifact_scope'] = 'selected_only'
        prepared.pop('learning_curve_sha256', None)
    output.mkdir(parents=True)
    (output / 'blobs').mkdir()
    for digest in {member['sha256'] for finalist in prepared['finalists']
                   for member in vm_members(prepared, finalist)}:
        _copy(directory / 'blobs' / digest, output / 'blobs' / digest, digest)
    for name in audits:
        expected = (prepared['population_evidence'][name] if name in population_evidence_files(False)
                    else prepared[name.removesuffix('.json') + '_sha256'])
        _copy(directory / name, output / name, expected)
    atomic_json(output / 'experiment.json', experiment)
    atomic_json(output / 'manifest.json', prepared)
    validate_bundle(prepared, output / 'blobs', experiment, features)
    return prepared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path('.'))
    parser.add_argument('--manifest', type=Path, default=Path('configs/finalists/manifest.json'))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--output', type=Path)
    args = parser.parse_args()
    manifest = prepare_bundle(args.repository, args.manifest, args.output)
    print(json.dumps(dict(models=[item['model'] for item in manifest['finalists']],
                          seed_policy=manifest.get('seed_policy', 'all_seeds_mean'),
                          manifest_sha256=(file_digest(args.output / 'manifest.json') if args.output else
                                           file_digest(repository_file(args.repository, args.manifest))))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
