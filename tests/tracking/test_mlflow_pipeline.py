"""Candidate selection, required policy and exact-release registry admission."""
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import joblib
import pytest

from laia_flights.serving.api import create_app
from laia_flights.features import FROZEN_PROFILE, load_config, with_profile
from scripts.tracking.mlflow_tracking import approve_staging, selection_policy, tracking_uri
from scripts.training.train_candidates import candidate_specs, choose, metric_scores, train_candidates


POLICY = {'mode': 'frozen-logistic-cv', 'folds': 5}


@pytest.mark.parametrize('matching', [True, False])
def test_configurable_release_alias_requires_exact_feature_config_bytes(tmp_path, matching):
    candidate, staged, version = release_files(tmp_path)
    candidate['training']['feature_config_sha256'] = '1' * 64
    version.tags['laia.feature_config_file_sha256'] = ('1' if matching else '2') * 64
    raw = json.dumps(candidate).encode()
    staged['previous_sha256'] = hashlib.sha256(raw).hexdigest()
    (tmp_path / 'candidate.json').write_bytes(raw)
    (tmp_path / 'staging.json').write_text(json.dumps(staged))
    calls = []
    client = SimpleNamespace(get_model_version=lambda *args: version,
        set_model_version_tag=lambda *args: None,
        set_registered_model_alias=lambda *args: calls.append(args))
    if matching:
        approve_staging(client, tmp_path / 'candidate.json', tmp_path / 'staging.json',
                        candidate['source']['repository'])
        assert len(calls) == 1
    else:
        with pytest.raises(ValueError, match='does not match'):
            approve_staging(client, tmp_path / 'candidate.json', tmp_path / 'staging.json',
                            candidate['source']['repository'])
        assert not calls


def test_policy_needs_no_performance_thresholds(monkeypatch):
    assert selection_policy() == POLICY


def test_best_macro_f1_wins_without_minimum_or_baseline_gate():
    assert all(model == 'logistic' for _, model in candidate_specs(POLICY))
    assert candidate_specs(POLICY) == [(FROZEN_PROFILE, 'logistic')]
    with pytest.raises(ValueError, match='frozen'):
        candidate_specs(dict(POLICY, mode='compare'))
    records = [dict(name='no-recall', scores=dict(macro_f1=.1, severe_recall=0, delay_precision=0)),
               dict(name='other', scores=dict(macro_f1=.05, severe_recall=.5, delay_precision=.6))]
    assert choose(records, .8, POLICY)['name'] == 'no-recall'
    with pytest.raises(ValueError, match='No completed'):
        choose([], .8, POLICY)


class Recorder:
    def __init__(self, fail=False):
        self.calls, self.client, self.fail = [], self, fail

    def start(self, name, parameters):
        self.calls.append(('start', name))
        return f'{len(self.calls):032x}'

    def finish(self, run_id, scores, path):
        if self.fail:raise ConnectionError('MLflow unavailable')
        self.calls.append(('finish', run_id))

    def failed(self, run_id):self.calls.append(('failed', run_id))
    def log_artifact(self, *args):self.calls.append(('artifact', args))

    def publish(self, run_id, output, name):
        self.calls.append(('publish', run_id))
        return dict(run_id=run_id, model_name=name, model_version='1')


@pytest.fixture
def training_input(tmp_path, monkeypatch):
    monkeypatch.setenv('LAIA_SOURCE_SHA', 'a' * 40)
    base = dict(FL_DATE='2022-01-01', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK', DEST='LAX',
                CRS_DEP_TIME=800, CRS_ARR_TIME=1400, CRS_ELAPSED_TIME=350, DISTANCE=100,
                ARR_DELAY=0, CANCELLED=0, DIVERTED=0)
    rows = [dict(base, FL_DATE=date, ARR_DELAY=delay, DISTANCE=distance, CRS_DEP_TIME=hour)
            for date in ('2022-01-01', '2022-03-01', '2022-05-01', '2022-07-01', '2023-01-01', '2023-03-01') for _ in range(10)
            for delay, distance, hour in [(0, 100, 800), (30, 1000, 1200), (90, 2500, 2200)]]
    rows.append(dict(base, FL_DATE='2023-12-31', ARR_DELAY='never-open-this-label'))
    path = tmp_path / 'flights.csv'
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=base)
        writer.writeheader();writer.writerows(rows)
    return path, base


def test_selection_publishes_exact_bundle_with_matching_runtime_config(tmp_path, training_input, monkeypatch):
    import scripts.training.train_candidates as trainer
    from sklearn.preprocessing import RobustScaler
    original_fit = trainer.fit_baseline
    fitted_scalings = []

    def record_fit(rows, labels, config, model):
        predictor = original_fit(rows, labels, config, model)
        if model == 'logistic':
            representation = predictor.estimator.steps[0][1]
            assert isinstance(representation.scaler_, RobustScaler)
            fitted_scalings.append(representation.numeric_scaling)
        return predictor

    monkeypatch.setattr(trainer, 'fit_baseline', record_fit)
    path, base = training_input
    tracker = Recorder()
    output = tmp_path / 'run'
    result = train_candidates([path], output, load_config(), POLICY, tracker, 'flight-delay-model', 200)
    assert result['test_evaluated'] is False
    assert result['counts']['protected_test_rows'] == 1
    assert result['model'] == 'logistic'
    assert result['profile'] == FROZEN_PROFILE
    assert result['configuration']['experiment']['numeric_scaling'] == 'robust'
    assert result['hyperparameters']['max_iter'] == 1500
    assert result['hyperparameters']['random_state'] == 42
    assert fitted_scalings == ['robust'] * 6
    assert len(result['folds']) == 5
    assert all(f['train_end'] < f['validation_start'] for f in result['folds'])
    assert result['refit_rows'] == 180
    assert sum(call[0] == 'publish' for call in tracker.calls) == 1
    assert result['scores']['macro_f1'] > result['baseline_macro_f1']
    assert result['predictor_sha256'] == hashlib.sha256((output / 'predictor.joblib').read_bytes()).hexdigest()
    predictor = joblib.load(output / 'predictor.joblib')  # only our own freshly trained fixture
    assert predictor.config == json.loads((output / 'feature_config.json').read_text())
    raw = {k: v for k, v in base.items() if k not in ('ARR_DELAY', 'CANCELLED', 'DIVERTED')}
    del raw['CRS_ARR_TIME']
    response = create_app(predictor).test_client().post('/classify', json={'instances': [raw, raw]})
    assert response.status_code == 200
    assert response.json['classifications'] == list(predictor.predict([raw, raw]))
    from scripts.deployment.prepare_build_context import prepare_context
    context = prepare_context(tmp_path / 'context', output / 'predictor.joblib', config_path=output / 'feature_config.json')
    assert (context / 'configs/flight_features.json').read_bytes() == (output / 'feature_config.json').read_bytes()
    assert not (context / 'requirements-tracking.txt').exists()


def test_outage_cannot_publish(tmp_path, training_input):
    path, _ = training_input
    tracker = Recorder(fail=True)
    with pytest.raises(ConnectionError):
        train_candidates([path], tmp_path / 'outage', load_config(), POLICY, tracker, 'flight-delay-model')
    assert tracker.calls[-1][0] == 'failed'
    assert not any(call[0] == 'publish' for call in tracker.calls)


def release_files(tmp_path):
    candidate = dict(phase='candidate', release_id='r123-1',
        source=dict(repository='LAIA-Project/LAIA', branch='develop', sha='a' * 40, tree='b' * 40, ci_run_id='122'),
        training=dict(delivery_run_id='123', attempt='1', model_sha256='c' * 64,
                      mlflow=dict(run_id='e' * 32, model_name='flight-delay-model', model_version='1')),
        serving=dict(image='ghcr.io/laia-project/laia/ml-flask-app@sha256:' + 'd' * 64))
    raw = json.dumps(candidate).encode()
    staged = dict(release_id='r123-1', phase='staging', result='pass', staging_run_id='124',
                  previous_sha256=hashlib.sha256(raw).hexdigest())
    (tmp_path / 'candidate.json').write_bytes(raw)
    (tmp_path / 'staging.json').write_text(json.dumps(staged))
    version = SimpleNamespace(name='flight-delay-model', version='1', run_id='e' * 32, status='READY',
                              tags={'laia.release_id': 'r123-1', 'laia.source_sha': 'a' * 40,
                                    'laia.predictor_sha256': 'c' * 64})
    return candidate, staged, version


@pytest.mark.parametrize('fault', [None, 'staging', 'run', 'hash', 'source', 'release', 'ready'])
def test_alias_requires_successful_staging_and_exact_registry_lineage(tmp_path, fault):
    candidate, staged, version = release_files(tmp_path)
    if fault == 'staging':
        staged['result'] = 'fail'
        (tmp_path / 'staging.json').write_text(json.dumps(staged))
    elif fault == 'run':version.run_id = 'f' * 32
    elif fault == 'ready':version.status = 'PENDING_REGISTRATION'
    elif fault:
        key = {'hash': 'laia.predictor_sha256', 'source': 'laia.source_sha', 'release': 'laia.release_id'}[fault]
        version.tags[key] = 'wrong'
    calls = []
    client = SimpleNamespace(get_model_version=lambda *args: version,
        set_model_version_tag=lambda *args: calls.append(('tag', args)),
        set_registered_model_alias=lambda *args: calls.append(('alias', args)))
    if fault:
        with pytest.raises(ValueError):
            approve_staging(client, tmp_path / 'candidate.json', tmp_path / 'staging.json', candidate['source']['repository'])
        assert not calls
    else:
        approve_staging(client, tmp_path / 'candidate.json', tmp_path / 'staging.json', candidate['source']['repository'])
        assert calls[-1] == ('alias', ('flight-delay-model', 'staging', '1'))


@pytest.mark.parametrize('uri', ['file:///tmp/mlflow', '', 'http://admin:password@10.17.0.202/mlflow'])
def test_no_local_fallback_or_embedded_password(monkeypatch, uri):
    monkeypatch.setenv('MLFLOW_TRACKING_URI', uri)
    with pytest.raises(ValueError):tracking_uri()


def test_secret_steps_and_staging_publication_are_explicitly_gated():
    import yaml
    root = Path(__file__).resolve().parents[2]
    delivery = yaml.load((root / '.github/workflows/2_delivery.yml').read_text(), Loader=yaml.BaseLoader)['jobs']['deliver']
    assert not any('PASSWORD' in key or 'USERNAME' in key for key in delivery['env'])
    assert 'TRAIN_MEMORY' in delivery['env']
    for step in delivery['steps']:
        if 'MLFLOW_TRACKING_PASSWORD' in step.get('env', {}):
            assert step['name'] in ('Verify authenticated MLflow API access', 'Train, track and select flight candidates in container')
    stage = yaml.load((root / '.github/workflows/3_staging.yml').read_text(), Loader=yaml.BaseLoader)['jobs']['stage']['steps']
    approval = next(s for s in stage if s.get('id') == 'registry')
    for gate in ('checks', 'cleanup', 'deploy', 'record'):
        assert f"steps.{gate}.outcome == 'success'" in approval['if']
    upload = next(s for s in stage if s['name'] == 'Upload validated release')
    assert "steps.registry.outcome == 'success'" in upload['if']
    assert "steps.registry_cleanup.outcome == 'success'" in upload['if']


def test_frozen_training_uses_common_input_population_and_no_alternative_candidates(tmp_path, training_input):
    path, base = training_input
    # An invalid arrival clock is rejected before sampling for every profile,
    # even profiles which do not consume scheduled arrival as a predictor.
    with path.open('a') as stream:
        writer = csv.DictWriter(stream, fieldnames=base)
        writer.writerow(dict(base, CRS_ARR_TIME=2400))
    tracker = Recorder()
    result = train_candidates([path], tmp_path / 'compare', load_config(), POLICY,
                              tracker, 'flight-delay-model', 200)
    assert result['sampling_profile'] == 'cyclical_with_arrival'
    assert result['counts']['train:invalid_predictor'] == 1
    assert sum(call[0] == 'start' for call in tracker.calls) == 2
    assert sum(call[0] == 'publish' for call in tracker.calls) == 1
    summary = json.loads((tmp_path / 'compare/selection.json').read_text())
    assert len(summary['candidates']) == 1
    assert summary['candidates'][0]['name'] == 'categorical_robust-all-logistic'


def test_delivery_rejects_a_different_active_profile_before_tracking(tmp_path, training_input):
    path, _ = training_input
    tracker = Recorder()
    with pytest.raises(ValueError, match='frozen categorical_robust'):
        train_candidates([path], tmp_path / 'wrong-profile',
                         with_profile(load_config(), 'textual'), POLICY, tracker, 'flight-delay-model')
    assert tracker.calls == []
    assert not (tmp_path / 'wrong-profile').exists()


def test_delayed_precision_groups_delay_classes_but_preserves_severity_metrics():
    # Two on-time flights are false delay alarms; one moderate/severe swap is
    # a true delay warning but still a severity error in macro-F1/per-class data.
    metrics = {'class_order': ['on_time', 'moderate_delay', 'severe_delay'],
               'confusion_matrix': [[8, 1, 1], [2, 3, 1], [1, 1, 2]],
               'classification_report': {'macro avg': {'f1-score': .5}, 'accuracy': .65,
                                         'severe_delay': {'precision': .5, 'recall': .5}}}
    scores = metric_scores(metrics)
    assert scores['delay_precision'] == pytest.approx(7/9)
    assert scores['delay_recall'] == pytest.approx(7/10)
    assert scores['severe_precision'] == .5
    # Predicted delay precision is undefined when there are no warnings; use0
    # conservatively so such a model cannot pass a positive precision gate.
    metrics['confusion_matrix'] = [[10,0,0],[6,0,0],[4,0,0]]
    assert metric_scores(metrics)['delay_precision'] == 0
    assert metric_scores(metrics)['delay_f0_5'] == 0


def test_precision_does_not_override_the_highest_macro_f1_candidate():
    values = [dict(name='false-alarms', scores=dict(macro_f1=.8, delay_precision=.2, severe_recall=.5)),
              dict(name='reliable-warnings', scores=dict(macro_f1=.6, delay_precision=.8, severe_recall=.5))]
    assert choose(values, .2, POLICY)['name'] == 'false-alarms'


def test_chronological_folds_keep_dates_whole_and_require_all_classes():
    from scripts.training.train_candidates import chronological_folds
    rows = [{'FL_DATE': f'2022-01-{day:02}'} for day in range(1, 13) for _ in range(3)]
    labels = ['on_time', 'moderate_delay', 'severe_delay'] * 12
    folds = chronological_folds(rows, labels, set(labels))
    assert len(folds) == 5
    seen = set()
    for train, valid in folds:
        assert set(train).isdisjoint(valid)
        assert not seen.intersection(valid)
        seen.update(valid)
        assert max(rows[i]['FL_DATE'] for i in train) < min(rows[i]['FL_DATE'] for i in valid)
    with pytest.raises(ValueError, match='six distinct'):
        chronological_folds(rows[:3], labels[:3], set(labels))
    with pytest.raises(ValueError, match='all classes'):
        chronological_folds(rows, ['on_time'] * len(rows), set(labels))
