"""Compact encodings, genuine fold-local class balance and frozen seed handoff."""
from copy import deepcopy
import csv
import json
from pathlib import Path

from jsonschema import ValidationError
import numpy as np
import pytest

from laia_flights import training
from laia_flights.features import load_config
from laia_flights.features.ablation import conflict
from laia_flights.training import compact
from laia_flights.training.compact_data import sample_training, window_dataset
from laia_flights.training.configuration import validate_experiment_config, fit_research
from scripts.training import local_finalists
from scripts.training.finalist_contract import validate_bundle


KERNEL_OPTIONS = {'sigma_time': 60, 'sigma_duration': 20, 'm': 10}


def configuration():
    return json.loads(Path('configs/training/compact.json').read_text())


def test_natural_history_is_opt_in_in_compact_recipe_identity():
    config = configuration()
    features = load_config()
    recipe = compact.recipes(config, features)[0]
    baseline = compact.make_spec(
        config, features, "lightgbm", recipe, "natural",
        compact.parameters(config, "lightgbm")[0],
    )
    assert not any(name.startswith("historical_") for name in baseline["derived_features"])

    config["compact_search"]["natural_history_features"] = {
        **KERNEL_OPTIONS,
        "airport_source_sha256": "a" * 64,
    }
    enhanced = compact.make_spec(
        config, features, "lightgbm", recipe, "natural",
        compact.parameters(config, "lightgbm")[0],
    )
    names = set(enhanced["derived_features"])
    assert "historical_p_on_time" in names
    assert {
        "historical_p_on_time",
        "historical_p_moderate_delay",
        "historical_p_severe_delay",
    } <= names
    assert not any("count" in name or "unavailable" in name for name in names)
    assert enhanced["configuration"] is not baseline["configuration"]
    compact.verify_spec(enhanced, config, features)


def test_compact_plan_counts_both_matched_history_members():
    config = configuration()
    features = load_config()
    base_plan = compact.plan(config, features)
    config['compact_search']['natural_history_features'] = {
        'sigma_time': 60,
        'sigma_duration': 20,
        'm': 10,
    }

    with pytest.raises(ValueError, match='explicit resource caps'):
        compact.plan(config, features)

    config['resources']['max_fits'] = base_plan['total_fits_upper_bound'] * 2
    history_plan = compact.plan(config, features)
    assert history_plan['history_predictor_fit_multiplier'] == 2
    assert history_plan['total_fits_upper_bound'] == base_plan['total_fits_upper_bound'] * 2


def matched_history_spec():
    experiment = configuration()
    experiment['compact_search']['natural_history_features'] = {
        'sigma_time': 60,
        'sigma_duration': 20,
        'm': 10,
    }
    features = load_config()
    recipe = compact.recipes(experiment, features)[0]
    return compact.make_spec(
        experiment, features, 'lightgbm', recipe, 'natural',
        compact.parameters(experiment, 'lightgbm')[0],
    )


def test_matched_history_predictor_routes_rows_and_strips_history_from_base():
    from laia_flights.models.predictor import FlightPredictor, MatchedHistoryPredictor
    from laia_flights.training.compact_data import _base_history_feature_config

    spec = matched_history_spec()
    history_config = spec['configuration']
    base_config = _base_history_feature_config(history_config)
    cold = {'FL_DATE': '2022-01-01', 'OP_UNIQUE_CARRIER': 'AA'}
    known = {
        **cold,
        'HISTORY_P_ON_TIME': 0.6,
        'HISTORY_P_MODERATE_DELAY': 0.3,
        'HISTORY_P_SEVERE_DELAY': 0.1,
    }

    class FixedPredictor(FlightPredictor):
        def __init__(self, config, prediction):
            super().__init__(config, object())
            self.prediction = prediction
            self.received = None

        def predict(self, records):
            self.received = records
            return [self.prediction] * len(records)

        def predict_proba(self, records):
            self.received = records
            row = [0.8, 0.1, 0.1] if self.prediction == 'base' else [0.6, 0.3, 0.1]
            return np.tile(row, (len(records), 1))

    base = FixedPredictor(base_config, 'base')
    history = FixedPredictor(history_config, 'history')
    predictor = MatchedHistoryPredictor(history_config, base, history)

    assert predictor.predict([cold, known]) == ['base', 'history']
    assert base.received == [cold, cold]
    assert history.received == [known]
    np.testing.assert_allclose(
        predictor.predict_proba([cold, known]),
        [[0.8, 0.1, 0.1], [0.6, 0.3, 0.1]],
    )


@pytest.mark.parametrize('history_values', [
    {'HISTORY_P_ON_TIME': 0.6},
    {
        'HISTORY_P_ON_TIME': 0.6,
        'HISTORY_P_MODERATE_DELAY': 0.3,
        'HISTORY_P_SEVERE_DELAY': 0.2,
    },
])
def test_matched_history_predictor_rejects_partial_or_unnormalized_probabilities(history_values):
    from laia_flights.models.predictor import FlightPredictor, MatchedHistoryPredictor
    from laia_flights.training.compact_data import _base_history_feature_config

    config = matched_history_spec()['configuration']
    base = FlightPredictor(_base_history_feature_config(config), object())
    history = FlightPredictor(config, object())
    predictor = MatchedHistoryPredictor(config, base, history)

    with pytest.raises(ValueError, match='History probabilities'):
        predictor.predict([{'FL_DATE': '2022-01-01', **history_values}])


def test_fit_budget_trains_matched_members_and_falls_back_without_all_classes(monkeypatch):
    from laia_flights.models.predictor import FlightPredictor, MatchedHistoryPredictor

    spec = matched_history_spec()
    classes = spec['configuration']['classes']
    rows = [
        {'FL_DATE': '2022-01-01', 'OP_UNIQUE_CARRIER': 'AA'},
        {
            'FL_DATE': '2022-01-02',
            'OP_UNIQUE_CARRIER': 'AA',
            'HISTORY_P_ON_TIME': 0.6,
            'HISTORY_P_MODERATE_DELAY': 0.3,
            'HISTORY_P_SEVERE_DELAY': 0.1,
        },
        {
            'FL_DATE': '2022-01-03',
            'OP_UNIQUE_CARRIER': 'AA',
            'HISTORY_P_ON_TIME': 0.2,
            'HISTORY_P_MODERATE_DELAY': 0.5,
            'HISTORY_P_SEVERE_DELAY': 0.3,
        },
        {
            'FL_DATE': '2022-01-04',
            'OP_UNIQUE_CARRIER': 'AA',
            'HISTORY_P_ON_TIME': 0.1,
            'HISTORY_P_MODERATE_DELAY': 0.2,
            'HISTORY_P_SEVERE_DELAY': 0.7,
        },
    ]
    labels = [*classes[:3], classes[0]]
    calls = []

    def fake_fit(records, targets, settings):
        calls.append((records, targets, settings['configuration']))
        return FlightPredictor(settings['configuration'], object())

    monkeypatch.setattr(training, 'fit_research', fake_fit)
    budget = training.FitBudget({'max_fits': 2}, {})
    predictor = budget.fit(rows, labels, spec)

    assert isinstance(predictor, MatchedHistoryPredictor)
    assert budget.fits == 2
    assert [len(call[0]) for call in calls] == [4, 3]
    assert all(not any(key.startswith('HISTORY_') for key in row) for row in calls[0][0])
    assert predictor.history_model_status == 'trained'
    assert predictor.history_training_n == 3

    calls.clear()
    budget = training.FitBudget({'max_fits': 1}, {})
    predictor = budget.fit(rows, [classes[0], classes[1], classes[0], classes[0]], spec)
    assert isinstance(predictor, MatchedHistoryPredictor)
    assert budget.fits == 1
    assert len(calls) == 1
    assert predictor.history_model_status == 'insufficient_class_coverage'
    assert predictor.history_predictor is None


def test_rolling_history_configuration_requires_natural_history():
    config = configuration()
    config['compact_search']['rolling_holdout_history'] = True
    with pytest.raises(ValueError, match='requires natural_history_features'):
        validate_experiment_config(config)
    config['compact_search']['natural_history_features'] = {
        **KERNEL_OPTIONS,
        'airport_source_sha256': 'a' * 64,
    }
    assert validate_experiment_config(config)['compact_search']['rolling_holdout_history'] is True
    config['compact_search']['rolling_holdout_history'] = 'true'
    with pytest.raises(ValidationError):
        validate_experiment_config(config)


@pytest.fixture
def compact_inputs(tmp_path):
    config = configuration()
    config['models'] = [dict(name='tree', parameters={})]
    config['compact_search']['parameter_grids'] = {'tree': {'max_depth': [2, 4]}}
    config['compact_search']['windows'] = [
        dict(train_start='2022-01-01', train_end='2022-04-01', validation_start='2022-04-01', validation_end='2022-05-01'),
        dict(train_start='2022-03-01', train_end='2022-06-01', validation_start='2022-06-01', validation_end='2022-07-01')]
    config['compact_search'].update(window_train_limit=36, window_validation_limit=40, final_train_limit=60)
    config['validation']['max_per_split'] = 40
    config['resources']['execution']['enabled'] = False
    config['resources'].update(max_runs=1000, max_fits=1000)
    rows = [dict(FL_DATE=f'{month}-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK', DEST='LAX',
        CRS_DEP_TIME=800 + repeat, CRS_ARR_TIME=1100 + repeat, CRS_ELAPSED_TIME=180,
        DISTANCE=100 + label * 500 + repeat + int(month[-2:]) * 2,
        ARR_DELAY=delay, CANCELLED=0, DIVERTED=0)
        for month in ['2022-01','2022-02','2022-03','2022-04','2022-05','2022-06','2023-02']
        for label, (delay, count) in enumerate([(0, 24), (25, 8), (70, 4)]) for repeat in range(count)]
    path = tmp_path / 'flights.csv'
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    return config, path, tmp_path / 'run'


def test_catalog_keeps_all_information_with_48_distinct_grouped_encodings():
    values = compact.recipes(configuration(), load_config())
    assert len(values) == len({tuple(f['name'] for f in r['features']) for r in values}) == 48
    for recipe in values:
        fields = recipe['features']
        assert {f['source'] for f in fields} == {'FL_DATE','CRS_DEP_TIME','CRS_ARR_TIME',
            'OP_UNIQUE_CARRIER','ORIGIN','DEST','DISTANCE','CRS_ELAPSED_TIME'}
        assert not any(f['extract'] == 'year' for f in fields)
        assert not any(conflict(a,b) for i,a in enumerate(fields) for b in fields[i+1:])
        assert len([f for f in fields if f['extract'] == 'identity']) == 5
        assert all(f['encoding'] == recipe['calendar'] for f in fields if f['source'] == 'FL_DATE')


def test_plan_counts_975_cpu_and_gpu_fallback_budget():
    raw = configuration()
    assert local_finalists.local_plan(raw, load_config())[2] == 1625
    raw['resources']['execution']['accelerator'] = 'cpu'
    config = validate_experiment_config(raw)
    _, result = training.experiment_plan(config, load_config())
    assert result['stages'] == dict(screen=864, tune=96, final=15)
    assert result['total_fits_upper_bound'] == 975 and result['seed_candidate_runs'] == 495
    assert result['final_validation_evaluations'] == 15
    raw['resources']['max_fits'] = 974
    with pytest.raises(ValueError, match='Compact plan'): local_finalists.local_plan(raw, load_config())
    raw['resources']['execution']['accelerator'] = 'auto'
    raw['resources']['max_fits'] = 1625
    assert local_finalists.local_plan(raw, load_config())[2] == 1625


@pytest.mark.parametrize('mutate', [
    lambda c: c['compact_search']['fixed_encoding'].pop('arrival'),
    lambda c: c['compact_search']['fixed_encoding'].update(calendar='year'),
    lambda c: c['compact_search'].update(shortlist=2),
    lambda c: c['features'].update(clock_encodings=['numeric']),
])
def test_fixed_encoding_rejects_incomplete_or_inconsistent_declarations(mutate):
    config = configuration()
    config['compact_search']['fixed_encoding'] = dict.fromkeys(
        ('calendar', 'departure', 'arrival'), 'categorical')
    config['compact_search']['shortlist'] = 1
    config['features'].update(date_encodings=['categorical'], clock_encodings=['categorical'])
    mutate(config)
    with pytest.raises((ValueError, ValidationError)):
        validate_experiment_config(config)


@pytest.mark.parametrize('mutate', [
    lambda c: c['representations'].append(dict(kind='lda',scope='all',components=2)),
    lambda c: c['compact_search'].update(imbalance_policies=[]),
    lambda c: c['compact_search']['windows'][0].update(train_end='2022-08-01'),
    lambda c: c['compact_search']['windows'][0].update(validation_end='2023-02-01'),
    lambda c: c['compact_search']['parameter_grids']['forest'].update(class_weight=['balanced']),
    lambda c: c['validation'].update(seeds=[42]),
    lambda c: c['features'].update(drop_sources=['DISTANCE']),
])
def test_configuration_rejects_leakage_projection_and_policy_overrides(mutate):
    config = configuration(); mutate(config)
    with pytest.raises((ValueError, ValidationError)): validate_experiment_config(config)


def test_reservoirs_are_unique_balanced_and_holdouts_remain_natural(compact_inputs, monkeypatch):
    config,path,_ = compact_inputs
    from laia_flights.training import compact_data
    original = compact_data.severity
    def checked(row):
        assert row['FL_DATE'].startswith('2022-')
        return original(row)
    monkeypatch.setattr(compact_data,'severity',checked)
    p = sample_training([path],load_config(),config['compact_search'])
    assert p == sample_training([path],load_config(),config['compact_search'])
    assert p['counts']['withheld_validation_rows'] == 36
    for window in p['windows']:
        from collections import Counter
        counts = Counter(x['label'] for x in window['balanced'])
        assert set(counts.values()) == {12}
        assert len({json.dumps(x,sort_keys=True) for x in window['balanced']}) == 36
        assert Counter(x['label'] for x in window['holdout'])['on_time'] > Counter(x['label'] for x in window['holdout'])['severe_delay']
    for policy in compact.POLICIES:
        rows,labels,folds = window_dataset(p,policy)
        for train,valid in folds:
            assert max(rows[i]['FL_DATE'] for i in train) < min(rows[i]['FL_DATE'] for i in valid)
            assert len(train) == 36 and len(valid) == 36
    assert p['final']['class_quota'] == 20


def test_weights_use_only_supplied_training_labels(compact_inputs, monkeypatch):
    config,path,_ = compact_inputs
    p = sample_training([path],load_config(),config['compact_search'])
    items=p['windows'][0]['natural'];rows=[x['record'] for x in items];labels=[x['label'] for x in items]
    from sklearn.tree import DecisionTreeClassifier
    fit = DecisionTreeClassifier.fit
    captured=[]
    def checked(self,X,y,sample_weight=None,**kwargs):
        captured.append(sample_weight)
        return fit(self,X,y,sample_weight=sample_weight,**kwargs)
    monkeypatch.setattr(DecisionTreeClassifier,'fit',checked)
    spec=compact.make_spec(config,load_config(),'tree',compact.recipes(config,load_config())[0],
                           'class_weighted',dict(max_depth=2))
    fit_research(rows,labels,spec)
    from sklearn.utils.class_weight import compute_sample_weight
    np.testing.assert_array_equal(captured[0],compute_sample_weight('balanced',labels))
    assert captured[0][labels.index('severe_delay')] > captured[0][labels.index('on_time')]


@pytest.mark.parametrize('family',['xgboost','lightgbm'])
def test_booster_adapters_preserve_row_weights_and_encoded_class_order(monkeypatch,family):
    from laia_flights.models.registry import make_classifier
    seen=[]
    def fit(name,factory,parameters,X,y,*,sample_weight=None):
        seen.append((name,y,sample_weight));return object(),dict(device='cpu')
    monkeypatch.setattr('laia_flights.training.execution.fit_booster',fit)
    model=make_classifier(family,dict(n_estimators=2))
    weights=np.array([1.,2.,3.]);model.fit(np.array([[0],[1],[2]]),['on_time','moderate_delay','severe_delay'],sample_weight=weights)
    np.testing.assert_array_equal(seen[0][1],[1,0,2]);np.testing.assert_array_equal(seen[0][2],weights)


def test_compact_export_freezes_before_validation_keeps_five_and_resumes(compact_inputs,monkeypatch):
    config,path,out=compact_inputs
    fit=training.fit_research;calls=[];sample=local_finalists.development_sample
    def checked(rows,labels,spec):
        assert all(x['FL_DATE'].startswith('2022-') for x in rows)
        calls.append((spec['imbalance_policy'],len(rows),spec['classifier_seed']))
        return fit(rows,labels,spec)
    def heldout(*a,**kw):
        assert (out/'selection.json').exists()
        return sample(*a,**kw)
    monkeypatch.setattr(training,'fit_research',checked)
    monkeypatch.setattr(local_finalists,'development_sample',heldout)
    manifest=local_finalists.export_finalists([path],out,config,load_config())
    assert {x[0] for x in calls} == set(compact.POLICIES)
    assert len(calls) <= local_finalists.local_plan(config,load_config())[2]
    assert [x[2] for x in calls[-5:]] == [42,43,44,45,46]
    finalist=manifest['finalists'][0]
    assert len(finalist['members']) == 5
    assert all(x['validation_metrics']['support']['severe_delay'] == 4 for x in finalist['members'])
    assert len(list((out/'blobs').iterdir())) == 5
    thin=out/manifest['vm_bundle_path'];assert len(list((thin/'blobs').iterdir())) == 1
    validate_bundle(manifest,out/'blobs',config,load_config())
    validate_bundle(json.loads((thin/'manifest.json').read_text()),thin/'blobs',config,load_config())
    monkeypatch.setattr(training,'fit_research',lambda *a:pytest.fail('Repeated completed fit'))
    resumed=local_finalists.export_finalists([path],out,config,load_config(),resume=True)
    assert resumed == manifest
    bad=deepcopy(manifest);bad['finalists'][0]['members'][0]['configuration']['experiment']['imbalance_policy']='natural-bogus'
    with pytest.raises(ValueError):validate_bundle(bad,out/'blobs',config,load_config())


def test_paired_history_research_export_validates_evidence_and_resumes(compact_inputs, monkeypatch):
    from laia_flights.data.airport_timezones import AirportTimezones
    from laia_flights.training.compact_data import validation_population_evidence
    from laia_flights.training.configuration import validate_experiment_config

    experiment, path, output = compact_inputs
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for number, row in enumerate(rows, 1):
        departure = int(row['CRS_DEP_TIME'])
        departure_minutes = departure // 100 * 60 + departure % 100
        arrival_minutes = (departure_minutes - 60) % 1440
        arrival = f'{arrival_minutes // 60:02d}{arrival_minutes % 60:02d}'
        row.update(OP_CARRIER_FL_NUM=str(number), DEP_DELAY='0',
                   ACTUAL_ELAPSED_TIME='120', ARR_TIME=arrival)
    validation_rows = [row for row in rows if row['FL_DATE'].startswith('2023-')]
    for index, row in enumerate(validation_rows):
        row['FL_DATE'] = f'2023-02-{1 + index // 2:02d}'
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    zones = AirportTimezones(sha256='a' * 64, zones={'JFK': 'America/New_York', 'LAX': 'America/Los_Angeles'})
    experiment['features'].update(date_encodings=['numeric'], clock_encodings=['numeric', 'cyclic'])
    experiment['compact_search'].update(
        fixed_encoding=dict(calendar='numeric', departure='numeric', arrival='cyclic'),
        shortlist=1, imbalance_policies=['class_weighted'],
        parameter_grids={'tree': {'max_depth': [6]}},
        rolling_holdout_history=True,
        natural_history_features=dict(**KERNEL_OPTIONS, airport_source_sha256=zones.sha256))
    config = validate_experiment_config(experiment)
    features = load_config()
    baseline_experiment = deepcopy(experiment)
    baseline_experiment['compact_search'].pop('natural_history_features')
    baseline_experiment['compact_search'].pop('rolling_holdout_history')
    baseline_output = output.parent / 'baseline'
    baseline_manifest = local_finalists.export_finalists(
        [path], baseline_output, baseline_experiment, features, history_timezones=zones)
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    prepared_output = output.parent / 'prepared-baseline'
    prepared = prepare_bundle(output.parent, Path('baseline/manifest.json'), prepared_output, features)
    validate_bundle(prepared, prepared_output / 'blobs', baseline_experiment, features)
    with pytest.raises(ValueError, match='complete time-aware baseline'):
        local_finalists.export_finalists(
            [path], output, experiment, features, history_timezones=zones,
            paired_baseline_path=baseline_output / baseline_manifest['vm_bundle_path'])
    changed = deepcopy(experiment)
    changed['compact_search']['sampling_seed'] += 1
    with pytest.raises(ValueError, match='experiment protocol mismatch'):
        local_finalists.export_finalists(
            [path], output, changed, features, history_timezones=zones, paired_baseline_path=baseline_output)
    archive = path.read_bytes()
    path.write_bytes(archive + b'\n')
    with pytest.raises(ValueError, match='source/runtime provenance mismatch'):
        local_finalists.export_finalists(
            [path], output, experiment, features, history_timezones=zones, paired_baseline_path=baseline_output)
    path.write_bytes(archive)
    assert not output.exists()
    from laia_flights.training import compact_data
    sample_training = compact_data.sample_training

    def mismatched_population(*args, **kwargs):
        sampled = sample_training(*args, **kwargs)
        sampled['windows'][0]['holdout'][0]['record']['DISTANCE'] += 1
        return sampled

    mismatched_output = output.parent / 'mismatched'
    with monkeypatch.context() as context:
        context.setattr(compact_data, 'sample_training', mismatched_population)
        with pytest.raises(ValueError, match='Paired population mismatch: windows'):
            local_finalists.export_finalists(
                [path], mismatched_output, experiment, features,
                history_timezones=zones, paired_baseline_path=baseline_output)
    assert not list((mismatched_output / 'blobs').iterdir())
    sample = local_finalists.development_sample
    baseline = []

    def after_selection(*args, **kwargs):
        assert (output / 'selection.json').is_file()
        values, counts = sample(*args, **kwargs)
        baseline.extend(deepcopy(values['validation']))
        return values, counts

    evaluated = []
    evaluate = local_finalists.evaluate

    def checked(predictor, records, labels):
        assert all(record['FL_DATE'].startswith('2023-') for record in records)
        assert all(
            not any(key.startswith('HISTORY_') for key in record)
            or {key for key in record if key.startswith('HISTORY_')} == set(
                ('HISTORY_P_ON_TIME', 'HISTORY_P_MODERATE_DELAY', 'HISTORY_P_SEVERE_DELAY'))
            for record in records
        )
        assert all('OP_CARRIER_FL_NUM' not in record for record in records)
        evaluated.append(records)
        return evaluate(predictor, records, labels)

    monkeypatch.setattr(local_finalists, 'development_sample', after_selection)
    monkeypatch.setattr(local_finalists, 'evaluate', checked)
    manifest = local_finalists.export_finalists(
        [path], output, experiment, features, history_timezones=zones, paired_baseline_path=baseline_output)
    assert len(evaluated) == len(experiment['validation']['seeds'])
    assert len(manifest['finalists'][0]['members']) == len(evaluated)
    population = json.loads((output / 'validation_population.json').read_text())
    history = json.loads((output / 'validation_history.json').read_text())
    paired = json.loads((output / 'paired_population.json').read_text())
    assert paired['arm'] == 'history'
    assert paired['validation'] == population
    assert len(paired['windows']) == len(config['compact_search']['windows'])
    assert population == history['population'] == validation_population_evidence(baseline)
    assert history['cutoff'] == 'scheduled_departure'
    assert all(not any(key.startswith('HISTORY_') for key in item['record']) for item in baseline)
    assert manifest['history_mode'] == 'offline_research'
    assert not (output / 'vm-candidates').exists()
    validate_bundle(manifest, output / 'blobs', experiment, features)
    _check_history_seed_activation(path, output, features, zones, baseline_output, monkeypatch)
    from scripts.training.vm_bundle import publish_vm_bundle
    with pytest.raises(ValueError, match='production seeding'):
        publish_vm_bundle(manifest, output, experiment, features)
    with pytest.raises(ValueError, match='production seeding'):
        prepare_bundle(output.parent, output.relative_to(output.parent) / 'manifest.json',
                       output.parent / 'blocked-preparation', features)
    from scripts.training.frozen_delivery import test_frozen
    with pytest.raises(ValueError, match='production seeding'):
        test_frozen(manifest, output / 'blobs', [output.parent / 'unread-q4.zip'],
                    output.parent / 'blocked-delivery', features, experiment)
    assert not (output.parent / 'blocked-preparation').exists()
    assert not (output.parent / 'blocked-delivery').exists()
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('Repeated completed fit'))
    assert local_finalists.export_finalists(
        [path], output, experiment, features, history_timezones=zones,
        paired_baseline_path=baseline_output, resume=True) == manifest
    original = (output / 'validation_history.json').read_bytes()
    (output / 'validation_history.json').write_bytes(original + b' ')
    with pytest.raises(ValueError, match='Population audit checksum'):
        validate_bundle(manifest, output / 'blobs', experiment, features)
    (output / 'validation_history.json').write_bytes(original)
    for name, field, value, message in (
            ('validation_history.json', 'cutoff', 'fit_boundary', 'Rolling validation history'),
            ('pairing_verification.json', 'status', 'unverified', 'Baseline pairing verification'),
            ('pairing_provenance.json', 'features', {}, 'Population audit differs')):
        audit_path = output / name
        original_audit = audit_path.read_bytes()
        audit = json.loads(original_audit)
        audit[field] = value
        audit_path.write_text(json.dumps(audit))
        bad = deepcopy(manifest)
        bad['population_evidence'][name] = training.sha256(audit_path)
        with pytest.raises(ValueError, match=message):
            validate_bundle(bad, output / 'blobs', experiment, features)
        audit_path.write_bytes(original_audit)
    baseline_manifest = json.loads((baseline_output / 'manifest.json').read_text())
    baseline_manifest['source_dirty'] = not baseline_manifest['source_dirty']
    (baseline_output / 'manifest.json').write_text(json.dumps(baseline_manifest))
    with pytest.raises(ValueError, match='Resume identity mismatch'):
        local_finalists.export_finalists(
            [path], output, experiment, features, history_timezones=zones,
            paired_baseline_path=baseline_output, resume=True)
    with pytest.raises(ValueError, match='validated paired baseline'):
        local_finalists.export_finalists([path], output.parent / 'still-guarded', experiment, features,
                                        history_timezones=zones)
    assert not (output.parent / 'still-guarded').exists()


def _check_history_seed_activation(path, bundle, features, zones, baseline_bundle, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import sys
    from laia_flights.checkpoint import file_digest
    from laia_flights.features import with_profile
    from laia_flights.features.historical_rates import Flight
    from laia_flights.features.history_events import HistoryEventStore
    from laia_flights.monitoring.identity import flight_key
    from laia_flights.training.history_store import build_history_store
    from scripts.training import history_seed

    root = bundle.parent
    source = root / 'source-history.sqlite3'
    original = build_history_store([path], source, with_profile(features, 'cyclical_with_arrival'), zones)
    seed = root / 'seed.sqlite3'
    built = history_seed.build_history_seed([path], seed, source, bundle, 'tree', features, zones)
    assert built['metadata']['source'] == original
    repeated = history_seed.build_history_seed(
        [path], root / 'repeated-seed.sqlite3', source, bundle, 'tree', features, zones)
    assert repeated['metadata'] == built['metadata']
    assert repeated['sha256'] == built['sha256']
    with pytest.raises(FileExistsError):
        history_seed.build_history_seed([path], seed, source, bundle, 'tree', features, zones)
    original_bytes = path.read_bytes()
    path.write_bytes(original_bytes + b'\n')
    with pytest.raises(ValueError, match='current inputs or provenance'):
        history_seed.build_history_seed(
            [path], root / 'rejected-seed.sqlite3', source, bundle, 'tree', features, zones)
    path.write_bytes(original_bytes)
    assert not (root / 'rejected-seed.sqlite3').exists()
    stamp = datetime(2023, 1, 1, tzinfo=timezone.utc)
    live_path = root / 'live.sqlite3'
    activated = history_seed.activate_history_seed(
        seed, live_path, bundle, 'tree', features,
        expected_sha256=built['sha256'], activated_at=stamp, namespace='live')
    assert activated['metadata']['availability_policy'] == 'seed_activation'
    live = HistoryEventStore(live_path, namespace='live')
    receipts = live.replay()
    assert len(receipts) == original['record_count']
    assert all(row['available_at'] == '2023-01-01T00:00:00.000000Z' for row in receipts)
    assert all(row['outcome_at'] is None for row in receipts)
    assert all(json.loads(row['provenance'])['simulated_available_at'].startswith('2022-') for row in receipts)
    target = Flight('future-target', 'JFK', 'LAX', stamp + timedelta(days=1), 180)
    values = live.batch_model_features(
        [(target, stamp), (target, stamp + timedelta(microseconds=1))],
        sigma_time=60, sigma_duration=20, m=10)
    assert values[0] == {}
    assert set(values[1]) == {
        'HISTORY_P_ON_TIME', 'HISTORY_P_MODERATE_DELAY', 'HISTORY_P_SEVERE_DELAY',
    }
    assert sum(values[1].values()) == pytest.approx(1)
    first = receipts[0]
    identity = first['flight_identity']
    scheduled = datetime.fromisoformat(first['scheduled_local'])
    flight = Flight(flight_key(identity), identity['ORIGIN'], identity['DEST'], scheduled, 180)
    assert live.record(identity, flight, first['label'], stamp + timedelta(hours=1),
                       event_id='callback-retry', provenance='callback') == 'duplicate'
    another = dict(identity, OP_CARRIER_FL_NUM='99999')
    assert live.record(another, Flight(flight_key(another), flight.origin, flight.destination, scheduled, 180),
                       'on_time', stamp + timedelta(hours=1), event_id='new-callback',
                       provenance='callback') == 'inserted'
    assert history_seed.verify_history_release(
        live, bundle, 'tree', features, expected_seed_sha256=built['sha256']) == activated['metadata']
    with pytest.raises(ValueError, match='expected model/seed'):
        history_seed.verify_history_release(live, bundle, 'tree', features, expected_seed_sha256='0' * 64)
    assert file_digest(seed) == built['sha256']
    for options, message in (
            (dict(expected_sha256='0' * 64, activated_at=stamp), 'checksum mismatch'),
            (dict(expected_sha256=built['sha256'], activated_at=stamp.replace(tzinfo=None)), 'timezone-aware'),
            (dict(expected_sha256=built['sha256'], activated_at=stamp.replace(year=2021)), 'precedes')):
        with pytest.raises(ValueError, match=message):
            history_seed.activate_history_seed(
                seed, root / 'rejected.sqlite3', bundle, 'tree', features, namespace='live', **options)
        assert not (root / 'rejected.sqlite3').exists()
    with pytest.raises(ValueError, match='history-aware'):
        history_seed.activate_history_seed(
            seed, root / 'rejected.sqlite3', baseline_bundle, 'tree', features,
            expected_sha256=built['sha256'], activated_at=stamp, namespace='live')
    with pytest.raises(FileExistsError):
        history_seed.activate_history_seed(
            seed, live_path, bundle, 'tree', features,
            expected_sha256=built['sha256'], activated_at=stamp, namespace='live')
    assert not list(root.glob('.history-activation-*'))
    import sqlite3
    with sqlite3.connect(root / 'repeated-seed.sqlite3') as db:
        db.execute("UPDATE history SET label='on_time'")
    with pytest.raises(ValueError, match='contents failed integrity'):
        history_seed.activate_history_seed(
            root / 'repeated-seed.sqlite3', root / 'rejected.sqlite3', bundle, 'tree', features,
            expected_sha256=file_digest(root / 'repeated-seed.sqlite3'), activated_at=stamp, namespace='live')
    assert not (root / 'rejected.sqlite3').exists()
    with monkeypatch.context() as context:
        context.setattr(history_seed, 'load_airport_timezones', lambda *args, **kwargs: zones)
        context.setattr(sys, 'argv', [
            'history_seed', 'build', '--data', str(path), '--history-store', str(source),
            '--bundle', str(bundle), '--model', 'tree', '--output', str(root / 'cli-seed.sqlite3'),
            '--airport-timezones', 'synthetic.csv', '--airport-source-sha256', zones.sha256])
        assert history_seed.main() == 0
    monkeypatch.setattr(sys, 'argv', [
        'history_seed', 'activate', '--seed', str(seed), '--seed-sha256', built['sha256'],
        '--bundle', str(bundle), '--model', 'tree', '--output', str(root / 'sandbox.sqlite3'),
        '--activated-at', stamp.isoformat(), '--namespace', 'sandbox'])
    assert history_seed.main() == 0
    sandbox = HistoryEventStore(root / 'sandbox.sqlite3', namespace='sandbox')
    assert len(sandbox.replay()) == original['record_count']
    assert len(live.replay()) == original['record_count'] + 2
    import joblib
    from laia_flights.serving.api import create_app
    from laia_flights.serving.history import HistoryServing
    restored = joblib.load(bundle / 'blobs' / built['metadata']['model']['model_sha256'])
    context = HistoryServing(
        {'live': live, 'sandbox': sandbox}, zones,
        model_binding=built['metadata']['model'],
        seed_sha256=dict.fromkeys(('live', 'sandbox'), built['sha256']))
    now = stamp + timedelta(seconds=1)
    request = dict(identity, FL_DATE='2023-01-02', CRS_ARR_TIME=1100,
                   CRS_ELAPSED_TIME=120, DISTANCE=1000)
    inputs = [request, dict(request, OP_CARRIER_FL_NUM='99998'), request]
    enriched, _ = context.enrich(inputs, 'live', restored.config, now)
    client = create_app(restored, history=context, clock=lambda: now).test_client()
    response = client.post('/classify', json=dict(mode='live', instances=inputs))
    assert response.status_code == 200
    assert response.json == {'classifications': list(restored.predict(enriched))}
    assert client.get('/health').json['history_ready'] is True
    from laia_flights.monitoring.store import MonitoringStore, utc_timestamp
    from scripts.monitoring import history_replay
    monitor = MonitoringStore(root / 'replay-monitor.sqlite3')
    monitor.enable_history_outbox()
    producer = create_app(restored, history=context, monitor=monitor, model_version='synthetic',
                          clock=lambda: now).test_client()
    assert producer.post('/classify', json=dict(
        mode='live', request_id='worker-recovery', instances=[request])).status_code == 200
    assert producer.post('/labels', json=dict(
        mode='live', request_id='worker-recovery', labels=['severe_delay'], outcomes=[{}])).status_code == 200
    assert monitor.history_outbox_status()['pending'] == 1
    with monkeypatch.context() as patched:
        patched.setattr(history_replay, 'load_airport_timezones', lambda *args, **kwargs: zones)
        patched.setattr(sys, 'argv', [
            'history_replay', 'replay', '--once', '--monitor-db', str(monitor.path),
            '--live-history', str(live.path), '--sandbox-history', str(sandbox.path),
            '--live-seed-sha256', built['sha256'], '--sandbox-seed-sha256', built['sha256'],
            '--bundle', str(bundle), '--model', 'tree', '--airport-timezones', 'synthetic.csv',
            '--airport-source-sha256', zones.sha256])
        assert history_replay.main() == 0
        from laia_flights.checkpoint import file_digest
        archive, recovery = root / 'backup.zip', root / 'recovered'
        release_args = [
            '--monitor-db', str(monitor.path), '--live-history', str(live.path),
            '--sandbox-history', str(sandbox.path), '--live-seed-sha256', built['sha256'],
            '--sandbox-seed-sha256', built['sha256'], '--bundle', str(bundle), '--model', 'tree',
            '--airport-timezones', 'synthetic.csv', '--airport-source-sha256', zones.sha256]
        patched.setattr(sys, 'argv', ['history_replay', 'backup', *release_args, '--output', str(archive)])
        assert history_replay.main() == 0
        pin_args = ['--backup', str(archive), '--backup-sha256', file_digest(archive)]
        patched.setattr(sys, 'argv', ['history_replay', 'verify-backup', *pin_args])
        assert history_replay.main() == 0
        patched.setattr(sys, 'argv', ['history_replay', 'schema-plan', *pin_args, '--destination', str(recovery)])
        assert history_replay.main() == 0
        assert not recovery.exists()
        patched.setattr(sys, 'argv', ['history_replay', 'restore-backup', *pin_args, '--output', str(recovery)])
        assert history_replay.main() == 0
        recovered_stores = {mode: HistoryEventStore(recovery / f'{mode}.sqlite3', namespace=mode, create=False)
                            for mode in ('live', 'sandbox')}
        recovered_context = HistoryServing(recovered_stores, zones, model_binding=built['metadata']['model'],
                                            seed_sha256=dict.fromkeys(('live', 'sandbox'), built['sha256']))
        expected, _ = context.enrich(inputs, 'live', restored.config, now + timedelta(microseconds=1))
        recovered_client = create_app(
            restored, history=recovered_context, clock=lambda: now + timedelta(microseconds=1)).test_client()
        assert recovered_client.post('/classify', json=dict(mode='live', instances=inputs)).json == {
            'classifications': list(restored.predict(expected))}
        recovered_monitor = MonitoringStore(recovery / 'monitor.sqlite3', create=False)
        assert recovered_monitor.history_outbox_status() == monitor.history_outbox_status()
        assert monitor.history_outbox_status()['applied'] == 1
        assert live.replay()[-1]['available_at'] == utc_timestamp(now)
        from datetime import timezone
        from flask import Flask
        from scripts.monitoring import history_serve
        servers = []

        def capture(app, **options):
            assert options == dict(host='127.0.0.1', port=8002, debug=False, use_reloader=False)
            servers.append(app)

        patched.setattr(Flask, 'run', capture)
        with monkeypatch.context() as guarded:
            guarded.setattr(joblib, 'load', lambda *_args, **_kwargs: pytest.fail(
                'Invalid release reached predictor deserialization'))
            bad_seed = release_args.copy()
            bad_seed[bad_seed.index('--live-seed-sha256') + 1] = '0' * 64
            with pytest.raises(ValueError, match='model/seed release'):
                history_serve.main([
                    '--acknowledge-research-only', '--manifest-sha256', file_digest(bundle / 'manifest.json'),
                    *bad_seed])
            missing_monitor = root / 'missing-runtime-monitor.db'
            missing_args = release_args.copy()
            missing_args[missing_args.index('--monitor-db') + 1] = str(missing_monitor)
            with pytest.raises(ValueError, match='regular file'):
                history_serve.main([
                    '--acknowledge-research-only', '--manifest-sha256', file_digest(bundle / 'manifest.json'),
                    *missing_args])
            assert not missing_monitor.exists() and servers == []
        assert history_serve.main([
            '--acknowledge-research-only', '--manifest-sha256', file_digest(bundle / 'manifest.json'),
            *release_args]) == 0
        assert len(servers) == 1
        from pathlib import Path
        from scripts.monitoring import history_service
        service_args = [
            '--acknowledge-research-only', '--manifest-sha256', file_digest(bundle / 'manifest.json'),
            '--features', str(Path('configs/flight_features.json').resolve()), *release_args]
        service_args[service_args.index('--airport-timezones') + 1] = str(root / 'synthetic.csv')
        service_config = root / 'service.args.json'
        service_config.write_text(json.dumps(service_args))
        service_config.chmod(0o640)
        store_paths = (monitor.path, live.path, sandbox.path)
        before_check = {item: file_digest(item) for item in store_paths}
        with monkeypatch.context() as guarded:
            guarded.setattr(joblib, 'load', lambda *_args, **_kwargs: pytest.fail(
                'Research supervisor check deserialized the predictor'))
            assert history_service.main(['check', '--config', str(service_config)]) == 0
        assert {item: file_digest(item) for item in store_paths} == before_check
        assert history_service.main(['serve', '--config', str(service_config)]) == 0
        assert len(servers) == 2
        current = datetime.now(timezone.utc)
        future = dict(request, FL_DATE=(current + timedelta(days=2)).date().isoformat(),
                      OP_CARRIER_FL_NUM='99997')
        expected, _ = context.enrich([future], 'live', restored.config, current)
        client = servers[-1].test_client()
        assert client.get('/health').json['ready'] is True
        response = client.post('/classify', json=dict(
            mode='live', request_id='research-runtime', instances=[future]))
        assert response.status_code == 200
        assert response.json == {'classifications': list(restored.predict(expected))}
        live_before, sandbox_before = len(live.replay()), len(sandbox.replay())
        assert client.post('/labels', json=dict(
            mode='live', request_id='research-runtime', labels=['severe_delay'], outcomes=[{}])).status_code == 200
        assert monitor.history_outbox_status() == dict(pending=0, blocked=0, applied=2)
        assert len(live.replay()) == live_before + 1 and len(sandbox.replay()) == sandbox_before
        assert client.post('/classify', json=dict(mode='live', instances=[request])).status_code == 400
        receipt_snapshot = root / 'surviving-receipts.sqlite3'
        patched.setattr(sys, 'argv', [
            'history_replay', 'capture-receipts', '--monitor-db', str(monitor.path),
            '--output', str(receipt_snapshot)])
        assert history_replay.main() == 0
        reconciled = root / 'reconciled'
        patched.setattr(sys, 'argv', [
            'history_replay', 'reconcile-receipts', *pin_args, '--receipts', str(receipt_snapshot),
            '--receipts-sha256', file_digest(receipt_snapshot), '--airport-timezones', 'synthetic.csv',
            '--airport-source-sha256', zones.sha256, '--output', str(reconciled)])
        with monkeypatch.context() as guarded:
            guarded.setattr(joblib, 'load', lambda *_args, **_kwargs: pytest.fail(
                'Receipt reconciliation must not deserialize predictors'))
            assert history_replay.main() == 0
        reconciled_stores = {mode: HistoryEventStore(reconciled / f'{mode}.sqlite3', namespace=mode, create=False)
                             for mode in ('live', 'sandbox')}
        for mode, store in reconciled_stores.items():
            assert store.replay() == context.stores[mode].replay()
        marker = json.loads((reconciled / 'reconciliation.json').read_text())
        assert marker['activation_permitted'] is False
        assert marker['post_snapshot_receipts_reconciled'] is False


@pytest.mark.parametrize('baseline_fails', [False, True])
def test_fixed_grid_skips_screening_and_preserves_audited_export_resume(
        compact_inputs, monkeypatch, baseline_fails):
    config, path, out = compact_inputs
    config['features'].update(date_encodings=['categorical'], clock_encodings=['categorical'])
    config['compact_search'].update(
        fixed_encoding=dict.fromkeys(('calendar', 'departure', 'arrival'), 'categorical'),
        shortlist=1, imbalance_policies=['class_weighted'])
    original_evaluate = training.evaluate_procedure
    baseline = compact.load_baselines(config)['models']['tree']['parameters']
    calls = []

    def evaluate(rows, labels, spec, validation, budget, **options):
        calls.append(spec)
        if spec['model']['parameters'] == baseline and baseline_fails:
            return dict(status='failed', reason='synthetic baseline failure', folds=[])
        result = original_evaluate(rows, labels, spec, validation, budget, **options)
        result['scores']['macro_f1'] = .9 if spec['model']['parameters'] == baseline else .4
        return result

    monkeypatch.setattr(training, 'evaluate_procedure', evaluate)
    manifest = local_finalists.export_finalists([path], out, config, load_config())
    assert len(calls) == 3  # One baseline and the two grid settings, never 48 encodings.
    assert all(value['encoding_recipe'] == config['compact_search']['fixed_encoding'] and
               value['imbalance_policy'] == 'class_weighted' for value in calls)
    trace = json.loads((out / 'selection.json').read_text())['stages']['tree']
    assert trace['screen'] == [] and 'promoted' not in trace
    assert len(trace['retained_baselines']) == 1 and len(trace['tuning']) == 2
    winner = json.loads((out / 'selection.json').read_text())['winners'][0]
    assert (winner['model']['parameters'] == baseline) is not baseline_fails
    validate_bundle(manifest, out / 'blobs', config, load_config())
    thin = out / manifest['vm_bundle_path']
    validate_bundle(json.loads((thin / 'manifest.json').read_text()), thin / 'blobs', config, load_config())
    monkeypatch.setattr(training, 'fit_research', lambda *a: pytest.fail('Repeated final fit'))
    assert local_finalists.export_finalists([path], out, config, load_config(), resume=True) == manifest
    changed = deepcopy(config)
    changed['compact_search']['fixed_encoding']['arrival'] = 'numeric'
    changed['features']['clock_encodings'] = ['categorical', 'numeric']
    with pytest.raises(ValueError, match='Resume identity mismatch'):
        local_finalists.export_finalists([path], out, changed, load_config(), resume=True)
    selection = json.loads((out / 'selection.json').read_text())
    for tamper in ('encoding', 'policy', 'grid'):
        bad = deepcopy(selection)
        if tamper == 'grid':
            bad['stages']['tree']['tuning'].pop()
        else:
            parent = bad['stages']['tree']['retained_baselines'][0]
            if tamper == 'encoding':
                parent['encoding_recipe']['calendar'] = 'numeric'
            else:
                parent['imbalance_policy'] = 'natural'
        (out / 'selection.json').write_text(json.dumps(bad))
        bad_manifest = deepcopy(manifest)
        bad_manifest['selection_sha256'] = training.sha256(out / 'selection.json')
        with pytest.raises(ValueError, match='Fixed encoding|tuning settings'):
            validate_bundle(bad_manifest, out / 'blobs', config, load_config())


def test_compact_interruption_retries_only_unfinished_work(compact_inputs,monkeypatch):
    config,path,out=compact_inputs;fit=training.fit_research;calls=[]
    def interrupted(*a):
        if len(calls)==2:raise KeyboardInterrupt()
        calls.append(1);return fit(*a)
    monkeypatch.setattr(training,'fit_research',interrupted)
    with pytest.raises(KeyboardInterrupt):local_finalists.export_finalists([path],out,config,load_config())
    monkeypatch.setattr(training,'fit_research',fit)
    local_finalists.export_finalists([path],out,config,load_config(),resume=True)
    state=json.loads((out/'run_state.json').read_text());assert state['reused_tasks'] >= 2 and state['status']=='complete'


def test_compact_parallel_accepts_fixed_windows(compact_inputs):
    config,path,out=compact_inputs;config['resources']['execution'].update(enabled=True,max_workers=2,cpu_budget=2)
    manifest=local_finalists.export_finalists([path],out,config,load_config())
    assert manifest['seed_policy']=='best_validation'
    report=json.loads((out/'execution.json').read_text())
    assert all(x['maximum_in_flight']<=2 for x in report['seeds'])


def test_three_families_export_fifteen_runs_and_three_candidates(compact_inputs,monkeypatch):
    config,path,out=compact_inputs
    from laia_flights.training import baselines
    catalog=baselines.load_baselines()
    for family in ['forest','xgboost','lightgbm']:
        catalog['models'][family]['parameters']['n_estimators']=2
    monkeypatch.setattr(baselines,'load_baselines',lambda config=None:catalog)
    monkeypatch.setattr(compact,'load_baselines',lambda config=None:catalog)
    config['models']=configuration()['models']
    config['compact_search']['parameter_grids']={
        'forest':{'max_depth':[2]},'xgboost':{'max_depth':[2]},'lightgbm':{'num_leaves':[3]}}
    manifest=local_finalists.export_finalists([path],out,config,load_config())
    assert len(manifest['finalists'])==3
    assert sum(len(f['members'])for f in manifest['finalists'])==15
    thin=out/manifest['vm_bundle_path']
    assert len(list((thin/'blobs').iterdir()))==3
    validate_bundle(json.loads((thin/'manifest.json').read_text()),thin/'blobs',config,load_config())


def test_window_sampler_rejects_missing_validation_dates_and_q4(compact_inputs):
    config,path,_=compact_inputs
    content=path.read_text();path.write_text('\n'.join(line for line in content.splitlines() if not line.startswith('2023-'))+'\n')
    with pytest.raises(ValueError,match='validation-period'):sample_training([path],load_config(),config['compact_search'])
    path.write_text(content.replace('2023-02-01','2023-10-01'))
    with pytest.raises(ValueError,match='Q4'):sample_training([path],load_config(),config['compact_search'])


def test_gpu_cpu_retry_preserves_multiclass_sample_weights():
    from laia_flights.training.execution import execution_context, fit_booster
    calls=[]
    class Estimator:
        def __init__(self,**settings):self.settings=settings
        def fit(self,X,y,*,sample_weight=None):
            calls.append((self.settings['device'],list(sample_weight)))
            if self.settings['device'].startswith('cuda'):raise RuntimeError('CUDA out of memory')
            return self
        def set_params(self,**params):self.settings.update(params);return self
    with execution_context(dict(threads_per_worker=1,gpu_device=0),{'xgboost':dict(device='cuda')}):
        _,runtime=fit_booster('xgboost',Estimator,dict(device='cpu'),[[0],[1],[2]],[0,1,2],sample_weight=[.4,2.,4.])
    assert calls==[('cuda:0',[.4,2.,4.]),('cpu',[.4,2.,4.])]
    assert runtime['fit_attempts']==2 and runtime['fallback'] is True


def test_small_grid_cannot_force_a_regression_against_screened_baselines(compact_inputs,monkeypatch):
    from types import SimpleNamespace
    config,path,_=compact_inputs
    populations=sample_training([path],load_config(),config['compact_search'])
    base=compact.load_baselines()['models']['tree']['parameters']
    def evaluate(rows,labels,spec,validation,budget,**options):
        score=.9 if spec['model']['parameters']==base else .1
        return dict(status='evaluated',folds=[],scores=dict(macro_f1=score,delay_precision=.5,severe_recall=.5))
    monkeypatch.setattr(training,'evaluate_procedure',evaluate)
    journal=SimpleNamespace(population=lambda *a,**kw:None)
    winners,_,selection=compact.select(populations,config,load_config(),journal,SimpleNamespace(fits=0),None,{})
    assert winners[0]['model']['parameters']==base
    compact.verify_spec(winners[0],config,load_config())
    assert len(selection['stages']['tree']['retained_baselines'])==2


@pytest.mark.parametrize('mutate',[
    lambda c:c['features'].update(date_encodings=['numeric']),
    lambda c:c['compact_search'].update(final_train_limit=10),
    lambda c:c['validation'].update(max_per_split=1),
])
def test_compact_rejects_ignored_encoding_choices_and_inadequate_final_caps(mutate):
    config=configuration();mutate(config)
    with pytest.raises(ValueError):validate_experiment_config(config)


def test_default_calendar_windows_observe_holdout_month_only_in_the_past():
    for w in configuration()['compact_search']['windows']:
        assert w['train_end']==w['validation_start']
        month_start=w['validation_start'][:8]+'01'
        assert w['train_start']<=month_start<w['train_end']


def test_baseline_catalog_cannot_double_apply_class_balance(monkeypatch):
    catalog=compact.load_baselines();catalog['models']['forest']['parameters']['class_weight']='balanced'
    monkeypatch.setattr(compact,'load_baselines',lambda config=None:catalog)
    with pytest.raises(ValueError,match='second imbalance'):validate_experiment_config(configuration())


def test_sparse_class_quota_does_not_limit_other_classes_to_reservoir_prefixes():
    from laia_flights.training.compact_data import training_reservoir,add_training,finish_training
    classes=load_config()['classes'];pool=training_reservoir(15,42,classes)
    for label,count in zip(classes,[5,5,2]):
        for i in range(count):add_training(pool,dict(record={'id':i},label=label))
    seen=set()
    for seed in range(50):
        result=finish_training(pool,seed)
        assert len(result['balanced'])==6
        seen.update(x['record']['id'] for x in result['balanced'] if x['label']==classes[0])
    assert seen==set(range(5))
