"""Joint candidates retain exhaustive coverage and freeze one cross-seed choice."""
from copy import deepcopy
import csv
import json
from pathlib import Path

import pytest

from laia_flights import training
from laia_flights.features import load_config
from laia_flights.training.configuration import validate_experiment_config
from scripts.training import local_finalists


def joint_config():
    config = json.loads(Path('configs/training/ablations/exhaustive.json').read_text())
    config['resources']['execution']['enabled'] = False
    config['models'] = [dict(name='tree', parameters={'min_samples_leaf': 1},
        search=dict(enabled=True, param_grid={'max_depth': [1, 3]}))]
    config['features']['derived_ablation']['candidates'] = [
        dict(name='distance', source='DISTANCE', extract='identity', encoding='numeric')]
    config['resources'].update(max_runs=1000, max_fits=10000)
    return config


def test_joint_plan_has_all_subsets_projections_and_parameters_without_inner_fits():
    config = joint_config()
    config['features']['derived_ablation']['candidates'].append(
        dict(name='duration', source='CRS_ELAPSED_TIME', extract='identity', encoding='numeric'))
    before = deepcopy(config)
    normalized, specs, fits = local_finalists.local_plan(config, load_config())
    assert len(specs) == 3 * 5 * 2
    assert fits == 3 * 5 * 2 * 5 * 5 + 5 == 755
    assert len({spec['name'] for spec in specs}) == len(specs)
    for subset in [{'distance'}, {'duration'}, {'distance', 'duration'}]:
        actual = {(s['representation']['kind'], s['representation']['scope'],
                   s['model']['parameters']['max_depth'])
                  for s in specs if set(s['derived_features']) == subset}
        assert actual == {(kind, scope, depth)
                          for kind, scope in [('none', 'numeric'), ('pca', 'numeric'), ('pca', 'all'),
                                              ('lda', 'numeric'), ('lda', 'all')]
                          for depth in [1, 3]}
    assert all(s['model']['search'] == dict(enabled=False, param_grid={}) for s in specs)
    assert config == before
    same_specs, plan = training.experiment_plan(normalized, load_config())
    assert [s['name'] for s in same_specs] == [s['name'] for s in specs]
    assert plan['inner_fold_fits'] == plan['final_search_fits_upper_bound'] == 0
    assert plan['fold_fits'] == 750 and plan['refits'] == 5
    assert plan['total_fits_upper_bound'] == fits
    assert plan['selection_score_not_independent_test'] is True
    config['validation']['inner_folds'] = 99
    _, same, unchanged_fits = local_finalists.local_plan(config, load_config())
    assert unchanged_fits == fits and [s['name'] for s in same] == [s['name'] for s in specs]


def test_full_joint_search_is_counted_before_subset_expansion(monkeypatch):
    import laia_flights.training.configuration as module
    config = json.loads(Path('configs/training/ablations/exhaustive.json').read_text())
    config['resources']['execution']['enabled'] = False
    monkeypatch.setattr(module, 'feature_subsets', lambda *args: pytest.fail('Expanded full catalog'))
    with pytest.raises(ValueError, match=(
            '591871 valid feature subsets, 177561300 seed/candidate runs; '
            '887806500 fold fits plus 15 fixed final refits')):
        local_finalists.local_plan(config, load_config())


def test_source_set_joint_grids_are_expanded_once_and_nested_is_unchanged():
    config = joint_config()
    config['features'].pop('derived_ablation')
    config['features'].update(source_sets=[['DISTANCE'], ['CRS_ELAPSED_TIME']],
                              date_encodings=['numeric'], clock_encodings=['numeric'])
    config['representations'] = [dict(kind='none', scope='numeric')]
    _, joint, fits = local_finalists.local_plan(config, load_config())
    assert len(joint) == 4 and fits == 4 * 25 + 5
    config['validation']['search_protocol'] = 'nested'
    config['resources']['checkpoint']['enabled'] = False
    _, nested, nested_fits = local_finalists.local_plan(config, load_config())
    assert len(nested) == 2 and nested_fits == 2 * 25 * 7 + 5 * 7
    assert all(spec['model']['search']['enabled'] for spec in nested)
    assert not any('search_protocol' in spec for spec in nested)


@pytest.mark.parametrize('change', ['period', 'seeds', 'export_models'])
def test_joint_protocol_rejects_incompatible_population_or_export_settings(change):
    config = joint_config()
    if change == 'period':
        config['validation']['period'] = 'pooled_development'
    elif change == 'seeds':
        config['validation']['seeds'] = [1, 2, 3, 4]
    else:
        config['export_models'] = False
    with pytest.raises(ValueError, match='Joint search requires'):
        validate_experiment_config(config)


@pytest.fixture
def joint_bundle(tmp_path, monkeypatch):
    config = joint_config()
    config['resources']['max_fits'] = 255  # Exact: 10 candidates * 25 folds + 5 refits.
    path = tmp_path / 'development.csv'
    rows = [dict(FL_DATE=f'{month}-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK', DEST='LAX',
                 CRS_DEP_TIME=800, CRS_ARR_TIME=1100, CRS_ELAPSED_TIME=180,
                 DISTANCE=100 + 500 * label + replicate * 3, ARR_DELAY=delay,
                 CANCELLED=0, DIVERTED=0)
            for month in ['2022-01', '2022-02', '2022-03', '2022-04', '2022-05', '2022-06', '2023-02']
            for label, delay in enumerate([0, 25, 70]) for replicate in range(2)]
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    fits, validation_parameters = [], []
    fit, tune, evaluate = training.fit_research, training.tune_parameters, local_finalists.evaluate

    def fixed_fit(records, labels, spec):
        assert all(record['FL_DATE'].startswith('2022-') for record in records)
        assert spec['search_protocol'] == 'joint'
        assert spec['model']['search'] == dict(enabled=False, param_grid={})
        fits.append(deepcopy(spec))
        return fit(records, labels, spec)

    def no_inner_search(records, labels, spec, folds, budget):
        assert not spec['model']['search']['enabled']
        return tune(records, labels, spec, folds, budget)

    def independent_validation(predictor, records, labels):
        assert len(fits) >= 251  # All candidate/seed/fold scores exist before selection.
        assert all('2023-01-01' <= row['FL_DATE'] < '2023-10-01' for row in records)
        validation_parameters.append(predictor.config['experiment']['model']['parameters'])
        return evaluate(predictor, records, labels)

    monkeypatch.setattr(training, 'fit_research', fixed_fit)
    monkeypatch.setattr(training, 'tune_parameters', no_inner_search)
    monkeypatch.setattr(local_finalists, 'evaluate', independent_validation)
    output = tmp_path / 'bundle'
    manifest = local_finalists.export_finalists([path], output, config, load_config())
    assert len(fits) == 255
    assert {spec['classifier_seed'] for spec in fits} == set(config['validation']['seeds'])
    assert validation_parameters == [{'min_samples_leaf': 1, 'max_depth': 3}] * 5
    return config, output, manifest


def test_joint_export_preserves_fixed_parameters_and_complete_cv_results(joint_bundle, tmp_path, monkeypatch):
    import joblib
    from laia_flights.serving.api import create_app
    from scripts.training.finalist_contract import validate_bundle
    config, output, manifest = joint_bundle
    validate_bundle(manifest, output / 'blobs', config, load_config())
    assert manifest['experiment'] == config
    cache_report = json.loads((output / 'cache.json').read_text())
    assert cache_report['scope'] == 'run' and cache_report['prepared_hits'] > 0
    assert cache_report['stored_bytes'] <= config['resources']['cache']['max_bytes']
    trials = json.loads((output / 'training.json').read_text())
    assert len(trials) == 10
    assert all(len(seeds) == 5 and all(len(seed['folds']) == 5 for seed in seeds)
               for seeds in trials.values())
    members = manifest['finalists'][0]['members']
    assert len(members) == 5
    assert all(member['parameters'] == members[0]['parameters'] for member in members)
    predictor = joblib.load(output / 'blobs' / members[0]['sha256'])  # Fresh test-owned fit.
    request = [dict(DISTANCE=100), dict(DISTANCE=600), dict(DISTANCE=1100)]
    response = create_app(predictor).test_client().post('/classify', json={'instances': request})
    assert response.status_code == 200 and response.json['classifications'] == list(predictor.predict(request))
    changed = deepcopy(manifest)
    changed['finalists'][0]['members'][1]['parameters']['max_depth'] = 1
    with pytest.raises(ValueError, match='parameters are outside'):
        validate_bundle(changed, output / 'blobs', config, load_config())
    # VM-side inference validates the same fixed-candidate contract and may not fit.
    from scripts.training.frozen_delivery import test_frozen
    with (tmp_path / 'development.csv').open() as stream:
        reference = list(csv.DictReader(stream))[:6]
    q4 = tmp_path / 'synthetic-q4.csv'
    with q4.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(reference[0]))
        writer.writeheader()
        writer.writerows(dict(row, FL_DATE=f'2023-{month}-01')
                         for month in ['10', '11', '12'] for row in reference)
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('VM attempted training'))
    report = test_frozen(manifest, output / 'blobs', [q4], tmp_path / 'vm-test', load_config(), config)
    assert report['model'] == 'tree' and report['population']['rows'] == 18
    assert len(report['results']['tree']['seeds']) == 5
    assert report['predictor_sha256'] == members[0]['sha256']


def test_joint_cli_routes_to_frozen_export_without_normalizing_manifest(tmp_path, monkeypatch):
    from scripts.training import run_experiments
    config = joint_config()
    config_path = tmp_path / 'experiment.json'
    config_path.write_text(json.dumps(config))
    output = tmp_path / 'bundle'
    called = []

    def export(paths, destination, experiment, features):
        assert experiment == config  # No classifier_seed/final_refit_seed defaults injected.
        called.append((paths, destination))
        return dict(finalists=[])

    monkeypatch.setattr(local_finalists, 'export_finalists', export)
    monkeypatch.setattr(run_experiments, 'run_training', lambda *a, **k: pytest.fail('Legacy trainer used'))
    monkeypatch.setattr('sys.argv', ['run_experiments', '--experiment', str(config_path),
        '--data', str(tmp_path / 'unused.csv'), '--output', str(output)])
    assert run_experiments.main() == 0
    assert called == [([tmp_path / 'unused.csv'], output)]


def test_joint_cli_dry_run_counts_fixed_candidates(tmp_path, monkeypatch, capsys):
    from scripts.training import run_experiments
    path = tmp_path / 'experiment.json'
    path.write_text(json.dumps(joint_config()))
    monkeypatch.setattr('sys.argv', ['run_experiments', '--experiment', str(path), '--dry-run'])
    assert run_experiments.main() == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan['search_protocol'] == 'joint'
    assert plan['inner_fold_fits'] == plan['final_search_fits_upper_bound'] == 0
    assert plan['total_fits_upper_bound'] == 255


def test_joint_protocol_does_not_use_legacy_global_winner_export(tmp_path):
    with pytest.raises(ValueError, match='Joint search uses local_finalists'):
        training.run_training([], tmp_path / 'unused', joint_config(), load_config())


def test_joint_cli_rejects_tracking_before_export_or_network_setup(tmp_path, monkeypatch):
    from scripts.training import run_experiments
    path = tmp_path / 'experiment.json'
    path.write_text(json.dumps(joint_config()))
    monkeypatch.setattr(local_finalists, 'export_finalists', lambda *args: pytest.fail('Export attempted'))
    monkeypatch.setattr('sys.argv', ['run_experiments', '--experiment', str(path),
        '--data', str(tmp_path / 'unused.csv'), '--output', str(tmp_path / 'unused'), '--track'])
    with pytest.raises(SystemExit) as result:
        run_experiments.main()
    assert result.value.code == 2
