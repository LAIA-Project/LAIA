"""Verify the checked-in experiment and frozen artifacts without loading data or predictors."""
from copy import deepcopy
import json
from pathlib import Path
import re

from laia_flights.features import fingerprint, load_config
from laia_flights.training import sha256
from laia_flights.training.configuration import model_parameter_grid
from scripts.training.local_finalists import local_plan


def validate_bundle(manifest, blobs, experiment, features):
    if manifest.get('experiment') != experiment:
        raise ValueError('Manifest differs from the reviewed training configuration')
    config, specs, _ = local_plan(experiment, features)
    allowed = {spec['name']: spec for spec in specs}
    seeds = config['validation']['seeds']
    finalists = manifest['finalists']
    if (manifest['version'] != 2 or manifest['seeds'] != seeds
            or manifest['deployment_seed'] != seeds[0] or manifest['splits'] != features['splits']
            or manifest['feature_contract_sha256'] != fingerprint(features)
            or sorted(f['model'] for f in finalists) != sorted(m['name'] for m in config['models'])):
        raise ValueError('Invalid multi-seed notebook finalist manifest')
    for finalist in finalists:
        spec = allowed.get(finalist['recipe'])
        if spec is None or spec['model']['name'] != finalist['model']:
            raise ValueError('Finalist recipe is outside the configured model and feature grid')
        if [member['seed'] for member in finalist['members']] != seeds:
            raise ValueError('Incomplete or inconsistent finalist seeds')
        for member in finalist['members']:
            effective = deepcopy(spec)
            expected = effective.pop('configuration')
            parameters = member['parameters']
            if not any(parameters == option for option in model_parameter_grid(spec['model'])):
                raise ValueError('Finalist parameters are outside the configured search grid')
            effective['model']['parameters'] = parameters
            effective.update(classifier_seed=member['seed'], final_refit_seed=member['seed'])
            expected['experiment'] = effective
            if member['configuration'] != expected:
                raise ValueError('Exported pipeline configuration differs from the configured recipe')
            digest = member['sha256']
            if (not re.fullmatch('[a-f0-9]{64}', digest) or (blobs / digest).is_symlink()
                    or sha256(blobs / digest) != digest):
                raise ValueError('Finalist checksum mismatch')


if __name__ == '__main__':
    bundle = Path('configs/finalists')
    validate_bundle(json.loads((bundle / 'manifest.json').read_text()), bundle / 'blobs',
                    json.loads(Path('configs/training/notebook.json').read_text()), load_config())
