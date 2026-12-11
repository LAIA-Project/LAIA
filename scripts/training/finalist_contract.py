"""Verify the checked-in experiment and frozen artifacts without loading data or predictors."""
from copy import deepcopy
import json
from pathlib import Path
import re

from laia_flights.features import fingerprint, load_config
from laia_flights.training import sha256
from laia_flights.training.configuration import model_parameter_grid
from scripts.training.local_finalists import local_plan
from scripts.training.seed_policy import BEST_VALIDATION, LEGACY, RULE, policy, selection_record, validation_std, validate_scores


def population_evidence_files(history_aware):
    names = ('paired_population.json', 'pairing_provenance.json', 'validation_population.json')
    if history_aware:
        names += ('validation_history.json', 'baseline_manifest.json',
                  'baseline_population.json', 'pairing_verification.json')
    return names


def require_standalone_bundle(experiment):
    if experiment.get('compact_search', {}).get('natural_history_features') is not None:
        raise ValueError('History-aware deployment requires production seeding and serving integration')


def _read_audit(root, name, expected):
    path = root / name
    if (path.is_symlink() or not path.is_file() or not isinstance(expected, str)
            or sha256(path) != expected):
        raise ValueError(f'Population audit checksum mismatch: {name}')
    return json.loads(path.read_text())


def load_paired_baseline(directory, features):
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir() or (directory / 'manifest.json').is_symlink():
        raise ValueError('A regular baseline bundle directory is required')
    manifest = json.loads((directory / 'manifest.json').read_text())
    experiment = manifest['experiment']
    if (experiment.get('compact_search', {}).get('natural_history_features') is not None
            or manifest.get('artifact_scope') not in {None, 'all_members'}
            or 'population_evidence' not in manifest):
        raise ValueError('Pairing requires a complete time-aware baseline bundle')
    validate_bundle(manifest, directory / 'blobs', experiment, features)
    return manifest, _read_audit(directory, 'paired_population.json',
                                 manifest['population_evidence']['paired_population.json'])


def _validate_population_contract(manifest, root, config, features, specs):
    from laia_flights.checkpoint import digest
    from laia_flights.features import with_profile
    from laia_flights.training.compact_data import (
        _history_feature_config, paired_model_recipes, paired_protocol,
        paired_provenance, verify_paired_populations,
    )
    natural = config.get('compact_search', {}).get('natural_history_features')
    contract = manifest.get('population_evidence')
    if not isinstance(contract, dict) or set(contract) != set(population_evidence_files(natural is not None)):
        raise ValueError('Missing or invalid population audit contract')
    audit = {name: _read_audit(root, name, value) for name, value in contract.items()}
    population = audit['paired_population.json']
    provenance = audit['pairing_provenance.json']
    if (population.get('protocol_sha256') != digest(paired_protocol(config))
            or population.get('provenance_sha256') != digest(paired_provenance(provenance))
            or population.get('selected_models') != paired_model_recipes(specs)
            or provenance.get('features') != features
            or local_plan(provenance['experiment'], features)[0] != config
            or population.get('validation') != audit['validation_population.json']
            or [(Path(item['path']).name, item['sha256']) for item in provenance['archives']] !=
               [(item['name'], item['sha256']) for item in manifest['archives']]):
        raise ValueError('Population audit differs from model, run or validation provenance')
    if natural is None:
        if population.get('arm') != 'baseline':
            raise ValueError('Population audit has the wrong baseline arm')
    else:
        if (manifest.get('history_mode') != 'offline_research'
                or manifest.get('artifact_scope') == 'selected_only' or 'vm_bundle_path' in manifest):
            raise ValueError('History-aware artifacts are research-only until serving and seeding are implemented')
        baseline = audit['baseline_population.json']
        baseline_manifest = audit['baseline_manifest.json']
        expected = provenance.get('paired_baseline', {})
        if (expected.get('manifest.json') != contract['baseline_manifest.json']
                or expected.get('paired_population.json') != contract['baseline_population.json']
                or baseline_manifest.get('population_evidence', {}).get('paired_population.json') !=
                   contract['baseline_population.json']
                or paired_protocol(local_plan(baseline_manifest['experiment'], features)[0]) != paired_protocol(config)
                or audit['pairing_verification.json'] != verify_paired_populations(baseline, population)):
            raise ValueError('Baseline pairing verification differs from the frozen run')
        history = audit['validation_history.json']
        if (history.get('population') != population['validation']
                or history.get('cutoff') != 'scheduled_departure'
                or history.get('availability_source') != 'simulated actual arrival'
                or history.get('history_end') != features['splits']['validation']['end']
                or history.get('sigma_time') != natural['sigma_time']
                or history.get('sigma_duration') != natural['sigma_duration']
                or history.get('m') != natural['m']
                or history.get('airport_source_sha256') != natural['airport_source_sha256']
                or history.get('feature_config_sha256') !=
                   digest(_history_feature_config(with_profile(features, 'cyclical_with_arrival')))):
            raise ValueError('Rolling validation history contract mismatch')
    return population


def validate_bundle(manifest, blobs, experiment, features):
    if manifest.get('experiment') != experiment:
        raise ValueError('Manifest differs from the reviewed training configuration')
    if 'data_provenance' in manifest:
        from laia_flights.data.dvc_inputs import validate_provenance
        validate_provenance(manifest['data_provenance'], manifest.get('archives'))
    config, specs, _ = local_plan(experiment, features)
    if config['validation'].get('search_protocol') in {'staged', 'compact'}:
        protocol = config['validation']['search_protocol']
        if protocol == 'compact':
            from laia_flights.training.compact import verify_spec
        else:
            from laia_flights.training.staged import verify_spec
        from laia_flights.training.baselines import load_baselines
        from laia_flights.checkpoint import digest
        selection_path = blobs.parent / 'selection.json'
        if selection_path.is_symlink() or sha256(selection_path) != manifest.get('selection_sha256'):
            raise ValueError('Staged selection evidence checksum mismatch')
        selection = json.loads(selection_path.read_text())
        baselines = load_baselines(config)
        if (selection.get('protocol') != protocol or selection.get('policy') != config['compact_search' if protocol == 'compact' else 'staged_search'] or
                selection.get('baseline_catalog_sha256') != digest(baselines) or
                selection.get('held_out_validation_used') is not False):
            raise ValueError('Invalid staged selection provenance')
        specs = selection['winners']
        if sorted(spec['model']['name'] for spec in specs) != sorted(m['name'] for m in config['models']):
            raise ValueError('Incomplete staged winners')
        for spec in specs:
            verify_spec(spec, config, features, baselines)
            if selection['stages'][spec['model']['name']]['selected'] != spec['name']:
                raise ValueError('Staged winner differs from selection evidence')
        fixed = config.get('compact_search', {}).get('fixed_encoding')
        if config.get('temporal_study') is not None or fixed:
            from laia_flights.training.compact import (
                make_spec, parameters as compact_parameters, policies_for_model, recipes,
            )
            for family in (model['name'] for model in config['models']):
                trace = selection['stages'][family]
                if fixed:
                    promoted = trace.get('retained_baselines', [])
                    parents = [make_spec(config, features, family, recipes(config, features)[0],
                                         imbalance, baselines['models'][family]['parameters'])
                               for imbalance in policies_for_model(config, family)]
                    parents = [dict(name=parent['name'], encoding_recipe=parent['encoding_recipe'],
                                    imbalance_policy=parent['imbalance_policy'],
                                    parameters=parent['model']['parameters']) for parent in parents]
                    fields = ('name', 'encoding_recipe', 'imbalance_policy', 'parameters')
                    if (trace.get('screen') != [] or 'promoted' in trace or
                            len(promoted) != len(parents) or
                            {digest({key: value[key] for key in fields}) for value in promoted} !=
                            {digest({key: value[key] for key in fields}) for value in parents}):
                        raise ValueError('Fixed encoding must retain every declared baseline without screening')
                    count = len(parents)
                else:
                    promoted = trace.get('promoted', [])
                    count = config['compact_search']['shortlist']
                if not fixed and (len(promoted) != count or
                        len({digest(value['encoding_recipe']) for value in promoted}) != count or
                        any(value.get('status') != 'evaluated' for value in promoted)):
                    raise ValueError('Temporal finalists must match the configured encoding-diverse shortlist')
                tuning = trace.get('tuning', [])
                expected = compact_parameters(config, family)
                if len(tuning) != count * len(expected):
                    raise ValueError('Each temporal finalist must have all configured tuning settings')
                for parent in promoted:
                    trials = [value for value in tuning
                              if value['encoding_recipe'] == parent['encoding_recipe'] and
                              value['imbalance_policy'] == parent['imbalance_policy']]
                    if (len(trials) != len(expected) or {digest(value['parameters']) for value in trials} !=
                            {digest(value) for value in expected}):
                        raise ValueError('Temporal finalist tuning grid is incomplete or changed')
    population_audit = None
    if ('population_evidence' in manifest
            or config.get('compact_search', {}).get('natural_history_features') is not None):
        population_audit = _validate_population_contract(manifest, blobs.parent, config, features, specs)
    allowed = {spec['name']: spec for spec in specs}
    seeds = config['validation']['seeds']
    finalists = manifest['finalists']
    selected = policy(config) == BEST_VALIDATION
    if selected:
        if (manifest.get('version') != 3 or manifest.get('seed_policy') != BEST_VALIDATION or
                manifest.get('artifact_scope') not in {'all_members', 'selected_only'} or
                manifest.get('seed_selection_rule') != RULE or 'deployment_seed' in manifest or
                manifest.get('validation_sampling_seed') != config.get('compact_search', config.get('staged_search', {}))['sampling_seed']):
            raise ValueError('Invalid validation-seed handoff policy')
        validation_path = blobs.parent / 'validation.json'
        if (validation_path.is_symlink() or sha256(validation_path) != manifest.get('validation_sha256') or
                json.loads(validation_path.read_text()) != finalists):
            raise ValueError('Validation audit evidence checksum/content mismatch')
    if config.get('temporal_study') is not None:
        if manifest.get('artifact_scope') == 'all_members':
            curve_path = blobs.parent / 'learning_curve.json'
            if curve_path.is_symlink() or sha256(curve_path) != manifest.get('learning_curve_sha256'):
                raise ValueError('Learning-curve report checksum mismatch')
            curve = json.loads(curve_path.read_text())
            study = config['temporal_study']
            if (curve.get('protocol') != 'temporal_large_learning_curve' or
                    curve.get('size_caps') != study['learning_curve_sizes'] or
                    curve.get('seeds') != study['learning_curve_seeds'] or
                    curve.get('frozen_selection', {}).get('period') != '2022_only' or
                    curve.get('frozen_selection', {}).get('held_out_validation_used') is not False or
                    curve.get('evaluation_population', {}).get('n') != study['validation_sample_size']):
                raise ValueError('Learning-curve report provenance differs from the frozen temporal protocol')
            export_hashes = set()
            for size in study['learning_curve_sizes']:
                groups = curve.get('sizes', {}).get(str(size), {})
                if set(groups) != {model['name'] for model in config['models']}:
                    raise ValueError('Learning-curve report is missing a family or size')
                for family, group in groups.items():
                    members = group.get('members', [])
                    if ([member.get('seed') for member in members] != study['learning_curve_seeds'] or
                            any(member.get('training_n', size + 1) > size for member in members)):
                        raise ValueError('Learning-curve member seeds or training cap are invalid')
                    if len(members) != len(study['learning_curve_seeds']):
                        raise ValueError('Learning-curve member count is incomplete')
                    for member in members:
                        relative = Path(member.get('artifact_path', ''))
                        if relative.is_absolute() or '..' in relative.parts:
                            raise ValueError('Learning-curve artifact path is invalid')
                        artifact = blobs.parent / relative
                        if (artifact.is_symlink() or not artifact.is_file() or
                                sha256(artifact) != member.get('sha256') or
                                member.get('validation_metrics', {}).get('support') !=
                                curve['evaluation_population'].get('class_counts')):
                            raise ValueError('Learning-curve artifact or evaluation support is invalid')
                        if size == study['export_size'] and relative.parts[0] != 'blobs':
                            raise ValueError('Only the predesignated export size may enter the model bundle')
                        if size != study['export_size'] and relative.parts[0] != 'diagnostics':
                            raise ValueError('Non-export-size models must remain in local diagnostics')
                        if size == study['export_size']:
                            export_hashes.add(member['sha256'])
            if {path.name for path in blobs.iterdir()} != export_hashes:
                raise ValueError('Full temporal bundle must contain exactly the predesignated export-size artifacts')
        elif manifest.get('learning_curve_sha256') is not None:
            raise ValueError('Selected-only VM bundles must not claim local learning-curve diagnostics')
    if not selected and (manifest.get('version') != 2 or manifest.get('deployment_seed') != seeds[0] or
                         manifest.get('seed_policy', LEGACY) != LEGACY or 'artifact_scope' in manifest):
        raise ValueError('Invalid legacy seed handoff policy')
    if (manifest['seeds'] != seeds or manifest['splits'] != features['splits']
            or manifest['feature_contract_sha256'] != fingerprint(features)
            or sorted(f['model'] for f in finalists) != sorted(m['name'] for m in config['models'])):
        raise ValueError('Invalid multi-seed notebook finalist manifest')
    for finalist in finalists:
        spec = allowed.get(finalist['recipe'])
        if spec is None or spec['model']['name'] != finalist['model']:
            raise ValueError('Finalist recipe is outside the configured model and feature grid')
        if [member['seed'] for member in finalist['members']] != seeds:
            raise ValueError('Incomplete or inconsistent finalist seeds')
        if selected:
            validate_scores(finalist['members'])
            if finalist.get('selected_member') != selection_record(finalist):
                raise ValueError('Selected member is not the validation-seed winner')
            if finalist.get('validation_std') != validation_std(finalist):
                raise ValueError('Invalid all-seed validation summary')
            from laia_flights.training import mean_scores
            if finalist['scores'] != mean_scores([m['scores'] for m in finalist['members']]):
                raise ValueError('Invalid all-seed validation mean')
        for member in finalist['members']:
            if config['validation'].get('search_protocol') == 'compact':
                from laia_flights.training.evaluation import metric_scores
                metrics = member.get('validation_metrics', {})
                if (metrics.get('class_order') != features['classes'] or metric_scores(metrics) != member['scores'] or
                        set(member.get('training_class_counts', {})) != set(features['classes']) or
                        sum(member['training_class_counts'].values()) != member.get('training_n')):
                    raise ValueError('Invalid compact per-class audit evidence')
                counts = member['training_class_counts']
                if population_audit is not None:
                    group = (population_audit['learning_curve'][str(config['temporal_study']['export_size'])]
                             if config.get('temporal_study') else population_audit['final'])
                    population = group['balanced' if spec['imbalance_policy'] == 'class_balanced' else 'natural']
                    if (population['n'] != member['training_n'] or population['class_counts'] != counts
                            or metrics.get('support') != population_audit['validation']['class_counts']):
                        raise ValueError('Model training/validation counts differ from pairing evidence')
                if (any(type(n) is not int or n < 1 for n in counts.values()) or
                        member['training_n'] > config['compact_search']['final_train_limit'] or
                        spec['imbalance_policy'] == 'class_balanced' and len(set(counts.values())) != 1):
                    raise ValueError('Invalid compact training class balance/counts')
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
            required = not selected or manifest['artifact_scope'] == 'all_members' or member['seed'] == finalist['selected_member']['seed']
            if (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest) or
                    required and ((blobs / digest).is_symlink() or not (blobs / digest).is_file() or sha256(blobs / digest) != digest)):
                raise ValueError('Finalist checksum mismatch')
    if selected and manifest['artifact_scope'] == 'selected_only':
        expected_hashes = {item['selected_member']['sha256'] for item in finalists}
        if {path.name for path in blobs.iterdir()} != expected_hashes:
            raise ValueError('Selected-only bundle contains unexpected model files')


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=Path('configs/finalists/manifest.json'))
    parser.add_argument('--blobs', type=Path, default=Path('configs/finalists/blobs'))
    parser.add_argument('--experiment', type=Path, default=Path('configs/training/notebook.json'))
    parser.add_argument('--features', type=Path, default=Path('configs/flight_features.json'))
    args = parser.parse_args()
    validate_bundle(json.loads(args.manifest.read_text()), args.blobs,
                    json.loads(args.experiment.read_text()), load_config(args.features))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
