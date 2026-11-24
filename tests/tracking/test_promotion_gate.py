"""Deployment warns, without blocking, when the staged model scored below the deployed one."""
import json
from types import SimpleNamespace

import pytest

from scripts.tracking.mlflow_tracking import approve_production, compare_with_production
from tests.tracking.test_mlflow_pipeline import release_files

MODEL = 'flight-delay-model'
POPULATION = 'p' * 64


class MlflowError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.error_code = code


class Registry:
    """Holds the staged version 2 and, optionally, the deployed version 1 behind the `production` alias."""
    def __init__(self, staged_score, deployed_score=None, deployed=True, population=POPULATION,
                 deployed_population=POPULATION):
        self.runs = {'staged': {'q4_selection.macro_f1': staged_score}}
        self.versions = {'2': SimpleNamespace(name=MODEL, version='2', run_id='staged',
                                              tags={'laia.q4_population_sha256': population})}
        self.alias = None
        if deployed:
            metrics = {} if deployed_score is None else {'q4_selection.macro_f1': deployed_score}
            self.runs['deployed'] = metrics
            self.versions['1'] = SimpleNamespace(name=MODEL, version='1', run_id='deployed',
                                                 tags={'laia.q4_population_sha256': deployed_population})
            self.alias = '1'

    def get_model_version(self, name, version):
        return self.versions[version]

    def get_model_version_by_alias(self, name, alias):
        assert alias == 'production'
        if self.alias is None:
            raise MlflowError('RESOURCE_DOES_NOT_EXIST')
        return self.versions[self.alias]

    def get_run(self, run_id):
        return SimpleNamespace(data=SimpleNamespace(metrics=self.runs[run_id]))


def reference():
    return {'run_id': 'staged', 'model_name': MODEL, 'model_version': '2'}


def test_better_or_equal_staged_model_raises_no_warning():
    assert compare_with_production(Registry(0.40, 0.35), reference()) is None
    assert compare_with_production(Registry(0.35, 0.35), reference()) is None


def test_worse_staged_model_is_described_for_the_warning():
    message = compare_with_production(Registry(0.30, 0.35), reference())
    assert '0.3000' in message and '0.3500' in message and 'version 2' in message and 'version 1' in message


def test_frozen_finalist_uses_test_metric_for_advisory_comparison():
    client = Registry(0.3, 0.4)
    client.runs['staged'] = {'test.macro_f1': 0.3}
    client.runs['deployed'] = {'test.macro_f1': 0.4}
    message = compare_with_production(client, reference())
    assert '0.3000' in message and '0.4000' in message


def test_first_deployment_has_nothing_to_compare():
    assert compare_with_production(Registry(0.30, deployed=False), reference()) is None


def test_redeploying_the_deployed_version_is_not_compared():
    client = Registry(0.30, 0.35)
    client.alias = '2'
    assert compare_with_production(client, reference()) is None


def test_deployed_model_without_the_metric_cannot_be_compared():
    assert 'no q4_selection.macro_f1' in compare_with_production(Registry(0.40, deployed_score=None), reference())


def test_staged_model_without_the_metric_cannot_be_compared():
    client = Registry(0.40, 0.35)
    client.runs['staged'] = {}
    assert 'no q4_selection.macro_f1' in compare_with_production(client, reference())


def test_different_q4_population_cannot_be_compared():
    message = compare_with_production(Registry(0.30, 0.35, deployed_population='x' * 64), reference())
    assert 'different Q4 population' in message


def test_unexpected_registry_error_is_not_treated_as_a_first_deployment():
    client = Registry(0.40, 0.35)
    client.get_model_version_by_alias = lambda *args: (_ for _ in ()).throw(MlflowError('INTERNAL_ERROR'))
    with pytest.raises(MlflowError):
        compare_with_production(client, reference())


def test_cli_turns_worse_scores_and_failures_into_warnings_without_failing(tmp_path, monkeypatch, capsys):
    import sys
    from scripts.tracking import mlflow_tracking
    candidate, _, _ = release_files(tmp_path)
    candidate['training']['mlflow']['model_version'] = '2'
    (tmp_path / 'candidate.json').write_text(json.dumps(candidate))
    monkeypatch.setattr(sys, 'argv', ['mlflow_tracking', 'warn-regression', '--candidate', str(tmp_path / 'candidate.json')])
    monkeypatch.setattr(mlflow_tracking, 'client_from_env', lambda: Registry(0.30, 0.35))
    mlflow_tracking.main()
    assert capsys.readouterr().out.startswith('::warning title=Staged model not better than deployed model::')
    monkeypatch.setattr(mlflow_tracking, 'client_from_env', lambda: Registry(0.40, 0.35))
    mlflow_tracking.main()
    assert '::warning' not in capsys.readouterr().out

    def unreachable():
        raise ConnectionError('secret-host')
    monkeypatch.setattr(mlflow_tracking, 'client_from_env', unreachable)
    mlflow_tracking.main()
    out = capsys.readouterr().out
    assert out.startswith('::warning') and 'ConnectionError' in out and 'secret-host' not in out


def test_production_alias_moves_only_for_the_exact_admitted_release(tmp_path):
    candidate, _, version = release_files(tmp_path)
    calls = []
    client = SimpleNamespace(get_model_version=lambda *args: version,
        set_model_version_tag=lambda *args: calls.append(('tag', args)),
        set_registered_model_alias=lambda *args: calls.append(('alias', args)))
    approve_production(client, tmp_path / 'candidate.json', tmp_path / 'staging.json', candidate['source']['repository'])
    assert calls[-1] == ('alias', (MODEL, 'production', '1'))
    version.tags['laia.predictor_sha256'] = 'wrong'
    calls.clear()
    with pytest.raises(ValueError, match='does not match'):
        approve_production(client, tmp_path / 'candidate.json', tmp_path / 'staging.json',
                           candidate['source']['repository'])
    assert not calls


def test_published_version_carries_the_q4_population_fingerprint(tmp_path, monkeypatch):
    import hashlib
    import sys
    import types
    exceptions = types.ModuleType('mlflow.exceptions')
    exceptions.MlflowException = MlflowError
    monkeypatch.setitem(sys.modules, 'mlflow', types.ModuleType('mlflow'))
    monkeypatch.setitem(sys.modules, 'mlflow.exceptions', exceptions)
    from scripts.tracking.mlflow_tracking import Tracking
    population = {'rows': 10, 'classes': {'on_time': 8}}
    for name, text in (('predictor.joblib', 'model'), ('feature_config.json', '{}'),
                       ('report.json', json.dumps({'q4_selection': {'population': population}}))):
        (tmp_path / name).write_text(text)
    created = {}
    client = SimpleNamespace(
        get_experiment_by_name=lambda name: SimpleNamespace(experiment_id='1'),
        log_artifact=lambda *args: None, create_registered_model=lambda name: None,
        create_model_version=lambda name, source, run_id, tags: created.update(tags) or
        SimpleNamespace(status='READY', version=3))
    Tracking(client, 'exp', 's' * 40, 'r1-1').publish('run', tmp_path, MODEL)
    expected = hashlib.sha256(json.dumps(population, sort_keys=True).encode()).hexdigest()
    assert created['laia.q4_population_sha256'] == expected


def test_main_push_warns_before_rollout_and_never_blocks_the_deployment():
    import yaml
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    steps = yaml.load((root / '.github/workflows/4_deployment.yml').read_text(),
                      Loader=yaml.BaseLoader)['jobs']['deploy']['steps']
    names = [step['name'] for step in steps]
    warn = steps[names.index('Warn if the staged model is worse than the deployed model')]
    assert names.index(warn['name']) < names.index('Roll out exact image digest')
    assert warn['continue-on-error'] == 'true' and 'warn-regression' in warn['run']
    record = steps[names.index('Record deployed model version in MLflow')]
    assert record['continue-on-error'] == 'true' and 'approve-production' in record['run']
    for gate in ('rollout', 'monitoring_verify'):
        assert f"steps.{gate}.outcome == 'success'" in record['if']
    assert names.index('Roll out exact image digest') < names.index(record['name'])
    final = steps[names.index('Fail if deployment or monitoring failed')]
    assert 'record' not in final['if'] and 'warn' not in final['if']
