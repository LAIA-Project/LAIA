"""Bounded staged selection, legal catalogs, leakage boundaries and frozen export."""
from copy import deepcopy
import json
from pathlib import Path
import random

import pytest
from laia_flights import training
from laia_flights.features import load_config
from laia_flights.features.ablation import candidate_features, conflict, sample_feature_pairs
from laia_flights.models.registry import LEGACY_MODEL_NAMES
from laia_flights.training.baselines import load_baselines, parameter_candidates, allowed_parameters
from laia_flights.training.configuration import validate_experiment_config
from laia_flights.training.staged import plan, make_spec, verify_spec, neighbors
from scripts.training import local_finalists
from tests.training import test_training_resume

inputs = test_training_resume.inputs


def tiny(config):
    raw = json.loads(Path('configs/training/ablations/staged.json').read_text())
    config.clear()
    config.update(raw)
    config['models'] = [dict(name='tree', parameters={})]
    config['resources']['execution']['enabled'] = False
    config['resources'].update(max_runs=1000, max_fits=1000)
    config['features']['derived_ablation']['candidates'] = [
        dict(name=name, source=source, extract='identity', encoding='numeric')
        for name, source in [('distance','DISTANCE'), ('duration','CRS_ELAPSED_TIME')]]
    config['staged_search'].update(screen_candidates=10, promote_candidates=3, shortlist=2,
        parameter_trials=4, minimum_trials=2, batch_size=2, patience_batches=1,
        feature_neighbors=2, confirm_candidates=2, sample_limits=dict(screen=100, search=100))
    config['validation']['max_per_split'] = 100
    return config


def test_all_baselines_have_provenance_and_legal_unique_parameter_trials():
    catalog = load_baselines()
    assert set(catalog['models']) == LEGACY_MODEL_NAMES and 'logistic' in catalog['models']
    for name, entry in catalog['models'].items():
        assert entry['sources'] and entry['provenance']
        trials = parameter_candidates(entry, 40, random.Random(42))
        assert len({json.dumps(params, sort_keys=True) for params in trials}) == len(trials)
        assert entry['parameters'] not in trials
        assert all(allowed_parameters(entry, params) for params in trials)
        if name in {'mdc', 'mahalanobis'}:
            assert trials == []


def test_default_plan_counts_stage_fits_and_five_final_seeds_without_enumeration(monkeypatch):
    config = validate_experiment_config(json.loads(Path('configs/training/ablations/staged.json').read_text()))
    monkeypatch.setattr('laia_flights.features.ablation.feature_subsets', lambda *args: pytest.fail('Enumerated powerset'))
    settings, result = training.experiment_plan(config, load_config())
    assert settings == []
    assert result['stages'] == dict(screen=1500,promote=450,tune=1800,recheck=450,confirm=135,final=15)
    assert result['total_fits_upper_bound'] == 4350 and result['seed_candidate_runs'] == 2442
    assert result['final_validation_evaluations'] == 15
    assert result['final_seeds'] == [42,43,44,45,46]
    assert [model['name'] for model in config['models']] == ['forest','xgboost','lightgbm']


def test_pair_sampling_is_balanced_unique_compatible_and_reproducible():
    config = json.loads(Path('configs/training/ablations/staged.json').read_text())
    catalog = candidate_features(config['features'], load_config())
    left = sample_feature_pairs(catalog, config['representations'], 500, random.Random(42))
    assert left == sample_feature_pairs(catalog, config['representations'],500,random.Random(42))
    assert len({json.dumps(pair,sort_keys=True) for pair in left}) == 500
    for representation in config['representations']:
        assert sum(rep == representation for _,rep in left) == 100
    for subset, _ in left:
        assert subset and not any(conflict(a,b) for i,a in enumerate(subset) for b in subset[i+1:])


def test_staged_export_fits_only_2022_and_reads_validation_after_selection(inputs, monkeypatch):
    config,path,output = inputs
    tiny(config)
    fit = training.fit_research
    sample = local_finalists.development_sample
    calls = []
    def checked_fit(rows, labels, spec):
        assert all(row['FL_DATE'].startswith('2022-') for row in rows)
        calls.append((spec['name'], spec['classifier_seed'], tuple(row['FL_DATE'] for row in rows)))
        return fit(rows,labels,spec)
    def checked_sample(*args, **kwargs):
        if kwargs.get('included_splits') == ('validation',):
            assert (output/'selection.json').is_file()
        return sample(*args,**kwargs)
    monkeypatch.setattr(training,'fit_research',checked_fit)
    monkeypatch.setattr(local_finalists,'development_sample',checked_sample)
    manifest = local_finalists.export_finalists([path],output,config,load_config())
    assert [member['seed'] for member in manifest['finalists'][0]['members']] == [42,43,44,45,46]
    assert len({values[2] for values in calls[-5:]}) == 1  # fixed final population
    evidence=json.loads((output/'selection.json').read_text())
    assert evidence['held_out_validation_used'] is False
    assert set(evidence['stages']) == {'tree'}
    assert len(calls) <= plan(validate_experiment_config(config),load_config())['total_fits_upper_bound']
    import sqlite3
    connection=sqlite3.connect(output/'checkpoint.sqlite3')
    payloads=[json.loads(row[0]) for row in connection.execute("select payload from tasks where stage='fold'")]
    assert payloads and all('gaussian_diagnostics' not in row['result']['report'] for row in payloads)
    connection.close()
    monkeypatch.setattr(training,'fit_research',lambda *a: pytest.fail('Repeated completed fit'))
    resumed=local_finalists.export_finalists([path],output,config,load_config(),resume=True)
    assert resumed['finalists'] == manifest['finalists']
    from scripts.training.finalist_contract import validate_bundle
    validate_bundle(resumed,output/'blobs',config,load_config())
    (output/'selection.json').write_text('{}')
    with pytest.raises(ValueError,match='selection evidence'):
        validate_bundle(resumed,output/'blobs',config,load_config())


def test_staged_interruption_resumes_and_preserves_verified_tasks(inputs, monkeypatch):
    config,path,output=inputs
    tiny(config)
    fit=training.fit_research
    calls=[]
    def interrupted(*args):
        if len(calls)==2:raise KeyboardInterrupt()
        calls.append(1)
        return fit(*args)
    monkeypatch.setattr(training,'fit_research',interrupted)
    with pytest.raises(KeyboardInterrupt):local_finalists.export_finalists([path],output,config,load_config())
    monkeypatch.setattr(training,'fit_research',fit)
    local_finalists.export_finalists([path],output,config,load_config(),resume=True)
    state=json.loads((output/'run_state.json').read_text())
    assert state['reused_tasks'] >= 2 and state['status']=='complete'


def test_staged_rejects_bad_budgets_overrides_and_seed_changes(inputs):
    config=tiny(inputs[0])
    for mutate in [lambda c:c['validation'].update(seeds=[42]),
                   lambda c:c['staged_search'].update(shortlist=20),
                   lambda c:c['models'][0].update(parameters={'max_depth':3})]:
        bad=deepcopy(config);mutate(bad)
        with pytest.raises(ValueError):validate_experiment_config(bad)
    config['resources']['max_fits']=1
    with pytest.raises(ValueError,match='Staged plan'):local_finalists.local_plan(config,load_config())


def test_neighbor_generation_and_export_validation_keep_exclusion_rules():
    config=validate_experiment_config(json.loads(Path('configs/training/ablations/staged.json').read_text()))
    features=load_config();catalog=candidate_features(config['features'],features)
    subset=[next(f for f in catalog if f['name']==name) for name in ['cyclic_departure_time','distance']]
    parameters=load_baselines()['models']['forest']['parameters']
    spec=make_spec(config,features,'forest',subset,config['representations'][0],parameters)
    for value in neighbors(spec,config,features,catalog,32,random.Random(4)):
        verify_spec(value,config,features)
    bad=deepcopy(spec);bad['model']['parameters']['max_depth']=999
    with pytest.raises(ValueError,match='outside'):verify_spec(bad,config,features)


def test_small_pair_catalog_matches_full_oracle():
    from laia_flights.features.ablation import feature_subsets
    config=json.loads(Path('configs/training/ablations/staged.json').read_text())
    catalog=candidate_features(config['features'],load_config())[:3]
    reps=config['representations']
    expected={json.dumps([subset,rep],sort_keys=True) for subset in feature_subsets(catalog) for rep in reps}
    actual=sample_feature_pairs(catalog,reps,len(expected),random.Random(42))
    assert {json.dumps(pair,sort_keys=True) for pair in actual}==expected


def test_plateau_stops_parameter_batches_with_minimum_trial_floor(inputs, monkeypatch):
    from laia_flights.checkpoint import journal_context
    from laia_flights.training.staged import select
    from laia_flights.checkpoint import TrainingJournal
    from laia_flights.data import development_sample
    from laia_flights.features import with_profile
    config,path,output=inputs
    tiny(config)
    config['staged_search'].update(parameter_trials=40,minimum_trials=30,batch_size=10,patience_batches=3)
    config=validate_experiment_config(config)
    samples,_=development_sample([path],with_profile(load_config(),'cyclical_with_arrival'),max_per_split=100,included_splits=('train',))
    rows,labels=local_finalists.unpack(samples['train'])
    scores=dict(macro_f1=.5,delay_precision=.5,severe_recall=.5)
    monkeypatch.setattr(training,'evaluate_procedure',lambda *args,**kwargs:dict(status='evaluated',scores=scores,folds=[]))
    budget=training.FitBudget({'max_fits':10000},{})
    with TrainingJournal(output,{'test':'plateau'}) as journal,journal_context(journal):
        _,_,evidence=select(rows,labels,config,load_config(),journal,budget,None,{})
    trials=evidence['stages']['tree']['tuning']
    assert trials and all(value['stop']=='plateau' and value['completed_trials']==30 for value in trials)


def test_baseline_changes_reject_resume_before_work(inputs, monkeypatch):
    from laia_flights.training import baselines
    config,path,output=inputs
    tiny(config)
    local_finalists.export_finalists([path],output,config,load_config())
    copied=path.parent/'changed-baselines.json'
    catalog=json.loads(baselines.CATALOG.read_text())
    catalog['models']['tree']['provenance']+=' Changed provenance.'
    copied.write_text(json.dumps(catalog))
    monkeypatch.setattr(baselines,'CATALOG',copied)
    monkeypatch.setattr(training,'fit_research',lambda *a:pytest.fail('Resumed incompatible catalog'))
    with pytest.raises(ValueError,match='identity mismatch'):
        local_finalists.export_finalists([path],output,config,load_config(),resume=True)


def test_parameterless_models_skip_tuning_and_logistic_can_be_selected(inputs):
    config=tiny(inputs[0])
    config['models']=[dict(name='mdc',parameters={}),dict(name='mahalanobis',parameters={}),dict(name='logistic',parameters={})]
    normalized=validate_experiment_config(config)
    result=plan(normalized,load_config())
    assert result['stages']['tune']==2*4*3  # only logistic; two survivors, four trials


def test_staged_parallel_export_and_completed_resume(inputs, monkeypatch):
    from laia_flights.training import execution
    config,path,output=inputs
    tiny(config)
    config['staged_search'].update(screen_candidates=5,promote_candidates=2,shortlist=1,confirm_candidates=1,
        parameter_trials=2,minimum_trials=1,batch_size=1,feature_neighbors=1)
    config['resources']['execution'].update(enabled=True,max_workers=2,cpu_budget=2,
        memory_budget_bytes=4*1024**3,parent_memory_bytes=1024**3,worker_memory_bytes=1024**3)
    monkeypatch.setattr(execution,'cpu_capacity',lambda:2)
    monkeypatch.setattr(execution,'available_memory',lambda:4*1024**3)
    manifest=local_finalists.export_finalists([path],output,config,load_config())
    evidence=json.loads((output/'selection.json').read_text())
    assert any(value['worker_pids'] for value in evidence['execution'])
    assert all(value['maximum_in_flight']<=2 for value in evidence['execution'])
    local_finalists.export_finalists([path],output,config,load_config(),resume=True)
    state=json.loads((output/'run_state.json').read_text())
    assert state.get('classifier_fits_started',0)==0
    assert len(manifest['finalists'][0]['members'])==5


def test_staged_gpu_fallback_allowance_is_admitted_before_loading_data():
    config=json.loads(Path('configs/training/ablations/staged.json').read_text())
    config['resources']['execution']['accelerator']='auto'
    with pytest.raises(ValueError,match='7250 fits'):
        local_finalists.local_plan(config,load_config())
    config['resources']['max_fits']=7250
    _,result=training.experiment_plan(config,load_config())
    assert result['base_fits_upper_bound']==4350
    assert result['accelerator_retry_fits_upper_bound']==2900
    assert result['total_fits_upper_bound']==7250


def test_missing_validation_dates_fail_before_any_fit(inputs, monkeypatch):
    config,path,output=inputs
    tiny(config)
    lines=path.read_text().splitlines()
    path.write_text('\n'.join(line for line in lines if not line.startswith('2023-'))+'\n')
    monkeypatch.setattr(training,'fit_research',lambda *args:pytest.fail('Fitted with missing validation inputs'))
    with pytest.raises(ValueError,match='validation-period input dates'):
        local_finalists.export_finalists([path],output,config,load_config())
