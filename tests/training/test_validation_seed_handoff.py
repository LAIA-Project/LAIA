"""Select artifacts locally; VM tests exactly one frozen candidate per family."""
from copy import deepcopy
import csv
import json
from pathlib import Path

import pytest
from laia_flights import training
from laia_flights.features import load_config
from scripts.training import local_finalists, frozen_delivery
from scripts.training.finalist_contract import validate_bundle
from scripts.training.seed_policy import METRICS, selected_member
from tests.training import test_training_resume, test_staged_search, test_notebook_finalists

inputs = test_training_resume.inputs
release_inputs = test_notebook_finalists.release_inputs


def scores(value):
    return {key:value for key in METRICS}


@pytest.fixture
def selected_bundle(inputs, monkeypatch):
    config,path,output=inputs
    test_staged_search.tiny(config)
    config['models']=[dict(name=name,parameters={}) for name in ['tree','mdc','gaussian_nb']]
    config['features']['derived_ablation']['candidates']=[dict(name='distance',source='DISTANCE',extract='identity',encoding='numeric')]
    config['staged_search'].update(screen_candidates=5,promote_candidates=2,shortlist=1,parameter_trials=2,
        batch_size=1,minimum_trials=1,feature_neighbors=1,confirm_candidates=1)
    best={'tree':45,'mdc':44,'gaussian_nb':46}
    def validation(predictor,rows,labels):
        assert all('2023-01-01'<=row['FL_DATE']<'2023-10-01' for row in rows)
        spec=predictor.config['experiment']
        return scores(.8 if spec['classifier_seed']==best[spec['model']['name']] else .6)
    monkeypatch.setattr(local_finalists,'evaluate',validation)
    monkeypatch.setattr(local_finalists,'metric_scores',lambda value:value)
    manifest=local_finalists.export_finalists([path],output,config,load_config())
    q4=path.parent/'q4.csv'
    with path.open() as stream:rows=list(csv.DictReader(stream))[:6]
    rows=[dict(row,FL_DATE=f'2023-{month}-01') for month in ['10','11','12'] for row in rows]
    with q4.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    return config,path,output,manifest,best,q4


def test_metric_tie_breaks_and_invalid_scores():
    members=[dict(seed=seed,sha256=f'{seed:064x}',scores=scores(.8)) for seed in [46,45,44,43,42]]
    members[-1]['scores']['delay_precision']=.7
    members[-2]['scores']['severe_recall']=.7
    members[0]['scores']['macro_f1']=.79
    assert selected_member({'members':members})['seed']==44
    members[0]['scores']['accuracy']=float('nan')
    with pytest.raises(ValueError,match='validation metrics'):selected_member({'members':members})


def test_local_keeps_all_runs_and_thin_bundle_has_three_weights(selected_bundle):
    config,_,output,manifest,best,_=selected_bundle
    assert manifest['version']==3 and manifest['artifact_scope']=='all_members'
    assert 'deployment_seed' not in manifest
    assert len(list((output/'blobs').iterdir()))==15
    thin=output/manifest['vm_bundle_path']
    compact=json.loads((thin/'manifest.json').read_text())
    assert compact['artifact_scope']=='selected_only'
    assert len(list((thin/'blobs').iterdir()))==3
    for item in compact['finalists']:
        assert len(item['members'])==5
        assert item['selected_member']['seed']==best[item['model']]
        assert item['scores']['macro_f1']==pytest.approx(.64)
        assert item['validation_std']['macro_f1']>0
    validate_bundle(manifest,output/'blobs',config,load_config())
    validate_bundle(compact,thin/'blobs',config,load_config())
    for name in ['selection.json','validation.json']:assert (thin/name).read_bytes()==(output/name).read_bytes()
    index=json.loads((output/'vm-candidates/index.json').read_text())
    assert index['candidates']==3 and (output/index['path']).is_file()


def test_vm_loads_only_selected_artifacts_and_publishes_exact_winner(selected_bundle,monkeypatch):
    config,_,output,manifest,best,q4=selected_bundle
    thin=output/manifest['vm_bundle_path'];compact=json.loads((thin/'manifest.json').read_text())
    load=frozen_delivery.joblib.load;loaded=[]
    def checked_load(path):
        loaded.append(Path(path).name)
        assert Path(path).name in {item['selected_member']['sha256'] for item in compact['finalists']}
        return load(path)
    monkeypatch.setattr(frozen_delivery.joblib,'load',checked_load)
    monkeypatch.setattr(training,'fit_research',lambda *args:pytest.fail('VM attempted training'))
    report=frozen_delivery.test_frozen(compact,thin/'blobs',[q4],output/'vm-run',load_config(),config)
    assert len(loaded)==3 and report['seed_policy']=='best_validation'
    assert report['q4_aggregation']=='selected_artifact'
    assert all(len(value['seeds'])==1 for value in report['results'].values())
    item=next(f for f in compact['finalists'] if f['model']==report['model'])
    assert report['deployment_seed']==best[report['model']]
    assert report['predictor_sha256']==item['selected_member']['sha256']
    assert training.sha256(output/'vm-run/predictor.joblib')==report['predictor_sha256']
    assert json.loads((output/'vm-run/feature_config.json').read_text())==next(m['configuration'] for m in item['members'] if m['seed']==report['deployment_seed'])


def test_verifier_rejects_nonwinning_seed_even_with_matching_audit_file(selected_bundle):
    config,_,output,manifest,_,_=selected_bundle
    bad=deepcopy(manifest)
    item=bad['finalists'][0];other=next(m for m in item['members'] if m['seed']!=item['selected_member']['seed'])
    item['selected_member']={key:other[key] for key in ['seed','sha256']}
    (output/'validation.json').write_text(json.dumps(bad['finalists']))
    bad['validation_sha256']=training.sha256(output/'validation.json')
    with pytest.raises(ValueError,match='not the validation-seed winner'):
        validate_bundle(bad,output/'blobs',config,load_config())


def test_selected_only_requires_selected_blob_and_rejects_extra_weights(selected_bundle):
    config,_,output,manifest,_,_=selected_bundle
    thin=output/manifest['vm_bundle_path'];compact=json.loads((thin/'manifest.json').read_text())
    selected=compact['finalists'][0]['selected_member']['sha256']
    (thin/'blobs'/selected).write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='checksum'):validate_bundle(compact,thin/'blobs',config,load_config())
    (thin/'blobs'/selected).write_bytes((output/'blobs'/selected).read_bytes())
    (thin/'blobs'/'unexpected-model').write_bytes(b'extra')
    with pytest.raises(ValueError,match='unexpected'):validate_bundle(compact,thin/'blobs',config,load_config())


def test_completed_resume_reuses_full_and_selected_only_bundle(selected_bundle,monkeypatch):
    config,path,output,manifest,_,_=selected_bundle
    thin=output/manifest['vm_bundle_path']
    missing=thin/'blobs'/manifest['finalists'][0]['selected_member']['sha256']
    missing.unlink()  # only this fixture's copied candidate; complete local run remains intact
    monkeypatch.setattr(training,'fit_research',lambda *args:pytest.fail('Repeated fit'))
    monkeypatch.setattr(local_finalists,'evaluate',lambda *args:pytest.fail('Repeated validation'))
    resumed=local_finalists.export_finalists([path],output,config,load_config(),resume=True)
    assert resumed['finalists']==manifest['finalists'] and resumed['vm_bundle_path']==manifest['vm_bundle_path']
    assert missing.is_file()


def test_mlflow_metadata_uses_each_candidates_seed_and_all_validation_runs(selected_bundle,monkeypatch):
    config,_,output,manifest,best,q4=selected_bundle
    thin=output/manifest['vm_bundle_path'];compact=json.loads((thin/'manifest.json').read_text())
    report=frozen_delivery.test_frozen(compact,thin/'blobs',[q4],output/'vm-run',load_config(),config)
    class Client:
        def __init__(self):self.metrics={};self.tags={}
        def log_metric(self,run,key,value):self.metrics[(run,key)]=value
        def set_tag(self,run,key,value):self.tags[(run,key)]=value
        def log_artifact(self,*args):pass
        def set_terminated(self,*args,**kwargs):pass
        def set_model_version_tag(self,*args):pass
    class Tracker:
        def __init__(self):self.client=Client();self.params={};self.published=None
        def start(self,name,params):self.params[name]=params;return name
        def failed(self,run):pytest.fail('Tracking failed')
        def publish(self,run,directory,name):
            self.published=(run,training.sha256(directory/'predictor.joblib'))
            return dict(model_name=name,model_version='1',run_id=run)
    tracker=Tracker()
    frozen_delivery.track_results(tracker,report,output/'vm-run','flight')
    for name,seed in best.items():
        assert tracker.params[name]['deployment_seed']==seed
        assert tracker.params[name]['selection']=='validation_seed_then_q4'
        assert (name,'q4_selected.macro_f1') in tracker.client.metrics
        assert (name,'q4_mean.macro_f1') not in tracker.client.metrics
        for member in next(f for f in compact['finalists'] if f['model']==name)['members']:
            assert (name,f"validation_seed_{member['seed']}.macro_f1") in tracker.client.metrics
    assert tracker.published==(report['model'],report['predictor_sha256'])


def test_explicit_contract_cli_checks_thin_bundle_without_loading_models(selected_bundle,monkeypatch):
    from scripts.training import finalist_contract
    config,_,output,manifest,_,_=selected_bundle
    thin=output/manifest['vm_bundle_path'];experiment=output/'reviewed-experiment.json'
    experiment.write_text(json.dumps(config))
    monkeypatch.setattr('joblib.load',lambda *args:pytest.fail('Verifier deserialized a model'))
    monkeypatch.setattr('sys.argv',['finalist_contract','--manifest',str(thin/'manifest.json'),
        '--blobs',str(thin/'blobs'),'--experiment',str(experiment)])
    assert finalist_contract.main()==0


@pytest.mark.parametrize('full', [False, True])
def test_prepare_reviewed_bundle_preserves_frozen_seeds_and_audit(selected_bundle, monkeypatch, full):
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    config, _, output, manifest, best, q4 = selected_bundle
    source = output if full else output / manifest['vm_bundle_path']
    source_hash = training.sha256(source / 'manifest.json')
    prepared = output.parent / 'prepared'
    with monkeypatch.context() as preparation:
        preparation.setattr('joblib.load', lambda *args: pytest.fail('Preparation deserialized a model'))
        result = prepare_bundle(output.parent, (source / 'manifest.json').relative_to(output.parent),
                                prepared, load_config())
    assert result['experiment'] == json.loads((prepared / 'experiment.json').read_text()) == config
    assert result['finalists'] == manifest['finalists']
    assert result['artifact_scope'] == 'selected_only'
    assert len(list((prepared / 'blobs').iterdir())) == len(best)
    assert training.sha256(source / 'manifest.json') == source_hash
    for name in ['validation.json', 'selection.json']:
        assert (prepared / name).read_bytes() == (source / name).read_bytes()
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('VM attempted training'))
    report = frozen_delivery.test_frozen(result, prepared / 'blobs', [q4],
                                         output.parent / 'prepared-q4', load_config(), config)
    assert all(value['seeds'][0]['seed'] == best[family] for family, value in report['results'].items())
    assert all(len(value['seeds']) == 1 for value in report['results'].values())
    with pytest.raises(ValueError, match='new directory'):
        prepare_bundle(output.parent, (source / 'manifest.json').relative_to(output.parent),
                       prepared, load_config())


def test_prepare_legacy_bundle_keeps_legacy_seed_policy(tmp_path, monkeypatch, release_inputs):
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    monkeypatch.setattr('joblib.load', lambda *args: pytest.fail('Preparation deserialized a model'))
    source = release_inputs[5]
    bundle = release_inputs[4]
    assert source['version'] == 2
    result = prepare_bundle(tmp_path, bundle.relative_to(tmp_path) / 'manifest.json',
                            tmp_path / 'prepared', release_inputs[0])
    assert result == source
    assert {path.name for path in (tmp_path / 'prepared/blobs').iterdir()} == {
        member['sha256'] for finalist in source['finalists'] for member in finalist['members']}


def test_reviewed_bundle_paths_reject_traversal_and_symlinks(tmp_path):
    from scripts.training.prepare_frozen_bundle import repository_file
    outside = tmp_path / 'outside.json'
    outside.write_text('{}')
    repository = tmp_path / 'checkout'
    repository.mkdir()
    (repository / 'linked').symlink_to(tmp_path, target_is_directory=True)
    for relative in [outside, Path('../outside.json'), Path('linked/outside.json')]:
        with pytest.raises(ValueError, match='checkout|symbolic links'):
            repository_file(repository, relative)


def test_prepare_rejects_invalid_audit_before_creating_output(selected_bundle):
    from scripts.training.prepare_frozen_bundle import prepare_bundle
    _, _, output, manifest, _, _ = selected_bundle
    source = output / manifest['vm_bundle_path']
    (source / 'validation.json').write_text('[]')
    prepared = output.parent / 'invalid-prepared'
    with pytest.raises(ValueError, match='Validation audit'):
        prepare_bundle(output.parent, (source / 'manifest.json').relative_to(output.parent),
                       prepared, load_config())
    assert not prepared.exists()
