import csv
import json
from pathlib import Path

import pytest

from laia_flights import training
from laia_flights.features import load_config
from scripts.training import frozen_delivery, local_finalists


@pytest.fixture
def release_inputs(tmp_path, monkeypatch):
    features = load_config()
    config = json.loads(Path('configs/training/notebook.json').read_text())
    config['features']['date_encodings'] = ['numeric']
    config['features']['clock_encodings'] = ['numeric']
    config['models'][0] = dict(name='knn', parameters={'n_neighbors': 1})
    config['validation']['seeds'] = [3, 9, 27, 81, 243]
    config['features']['source_sets'] = [['DISTANCE'], ['CRS_ELAPSED_TIME', 'DISTANCE']]
    development, q4 = tmp_path / 'dev.csv', tmp_path / 'q4.csv'
    for path, months in [(development, ['2022-01', '2022-09', '2023-01']),
                         (q4, ['2023-10', '2023-11', '2023-12'])]:
        rows = [dict(FL_DATE=f'{month}-{day:02d}', OP_UNIQUE_CARRIER='AA', ORIGIN='JFK',
                     DEST='LAX', CRS_DEP_TIME=800, CRS_ARR_TIME=1100, CRS_ELAPSED_TIME=180,
                     DISTANCE=500+delay, ARR_DELAY=delay, CANCELLED=0, DIVERTED=0)
                for month in months for day in range(1, 5) for delay in (0, 25, 70)]
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    fit = training.fit_research

    def fit_train(rows, labels, spec):
        assert all(r['FL_DATE'].startswith('2022-') for r in rows)
        return fit(rows, labels, spec)

    monkeypatch.setattr(training, 'fit_research', fit_train)
    evaluate = local_finalists.evaluate

    def validate(predictor, rows, labels):
        assert all('2023-01-01' <= r['FL_DATE'] < '2023-10-01' for r in rows)
        return evaluate(predictor, rows, labels)

    monkeypatch.setattr(local_finalists, 'evaluate', validate)
    bundle = tmp_path / 'finalists'
    manifest = local_finalists.export_finalists([development], bundle, config, features)
    return features, config, development, q4, bundle, manifest


def test_frozen_round_trip(tmp_path, monkeypatch, release_inputs):
    features, config, development, q4, bundle, manifest = release_inputs
    short = dict(config, validation=dict(config['validation'], seeds=[1, 2, 3, 4]))
    with pytest.raises(ValueError, match='five distinct seeds'):
        local_finalists.local_plan(short, features)
    assert {v['model'] for v in manifest['finalists']} == {'knn', 'tree'}
    assert len(list((bundle / 'blobs').iterdir())) == 10
    assert manifest['seeds'] == config['validation']['seeds']
    trials = json.loads((bundle / 'training.json').read_text())
    assert len(trials) == 4 and all(len(scores) == 5 for scores in trials.values())
    assert all(len(item['members']) == 5 for item in manifest['finalists'])
    monkeypatch.setattr(training, 'fit_research', lambda *args: pytest.fail('VM attempted a fit'))
    report = frozen_delivery.test_frozen(manifest, bundle / 'blobs', [q4], tmp_path / 'run', features, config)
    from scripts.training.finalist_contract import validate_bundle
    with pytest.raises(ValueError, match='reviewed training configuration'):
        validate_bundle(manifest, bundle / 'blobs', short, features)
    expected = min(report['results'], key=lambda model: local_finalists.ranking(report['results'][model]['scores'], model))
    assert report['model'] == expected
    assert all(len(result['seeds']) == 5 for result in report['results'].values())
    assert report['predictor_sha256'] == training.sha256(tmp_path / 'run/predictor.joblib')
    assert report['population']['rows'] == 36
    assert set(report['results']) == {'knn', 'tree'}
    with pytest.raises(ValueError, match='exclude Q4'):
        local_finalists.export_finalists([q4, development], tmp_path / 'bad', config, features)
    (bundle / 'blobs' / manifest['finalists'][0]['members'][0]['sha256']).write_bytes(b'corrupt')
    with pytest.raises(ValueError, match='checksum'):
        frozen_delivery.test_frozen(manifest, bundle / 'blobs', [q4], tmp_path / 'bad', features, config)


def test_mlflow_logs_every_model_and_registers_exact_winner(tmp_path, monkeypatch, release_inputs):
    mlflow = pytest.importorskip('mlflow')
    from scripts.tracking.mlflow_tracking import Tracking
    features, config, _, q4, bundle, manifest = release_inputs
    output = tmp_path / 'run'
    report = frozen_delivery.test_frozen(manifest, bundle / 'blobs', [q4], output, features, config)
    monkeypatch.setenv('MLFLOW_ALLOW_FILE_STORE', 'true')
    store = (tmp_path / 'mlruns').as_uri()
    monkeypatch.setenv('MLFLOW_TRACKING_URI', store)
    client = mlflow.tracking.MlflowClient(tracking_uri=store, registry_uri=store)
    tracker = Tracking(client, 'synthetic-q4', 'a' * 40, 'test-release')
    frozen_delivery.track_results(tracker, report, output, 'synthetic-winner')
    runs = client.search_runs([tracker.experiment_id])
    assert {r.data.params['model'] for r in runs} == set(report['results'])
    for run in runs:
        family = run.data.params['model']
        assert run.info.status == 'FINISHED'
        assert run.data.metrics['q4_mean.macro_f1'] == report['results'][family]['scores']['macro_f1']
        for result in report['results'][family]['seeds']:
            assert run.data.metrics[f"q4_seed_{result['seed']}.macro_f1"] == result['scores']['macro_f1']
        artifact = client.download_artifacts(run.info.run_id, f'q4/{family}-q4.json')
        assert json.loads(Path(artifact).read_text())['experiment'] == config
    reference = json.loads((output / 'mlflow.json').read_text())
    version = client.get_model_version(reference['model_name'], reference['model_version'])
    assert client.get_run(version.run_id).data.params['model'] == report['model']
    assert version.tags['laia.predictor_sha256'] == report['predictor_sha256']
    assert version.tags['laia.feature_config_file_sha256'] == training.sha256(output / 'feature_config.json')
