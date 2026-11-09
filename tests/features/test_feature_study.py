"""Feature-only evidence and unchanged deterministic recipe/frozen semantics."""
from copy import deepcopy
import json
from pathlib import Path

import joblib
import numpy as np
import pytest

from laia_flights.serving.api import create_app
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from laia_flights.models.predictor import FlightPredictor
from laia_flights.training.representations import FeatureRepresentation
from laia_flights.features.study import (adjusted_p_values, feature_evidence,
    retain_cyclic_pairs, study_config, training_associations)
from laia_flights.features import FROZEN_PROFILE, extract_rows, feature_rows, fingerprint, load_config


@pytest.fixture
def study_rows():
    config = load_config()
    rows, labels = [], []
    for month in range(1, 13):
        for repeat in range(4):
            for i, label in enumerate(config['classes']):
                rows.append(dict(FL_DATE=f'2022-{month:02d}-01', OP_UNIQUE_CARRIER=['AA','BB','CC'][i],
                    ORIGIN='JFK', DEST='LAX', CRS_DEP_TIME=800+i*400+repeat,
                    CRS_ARR_TIME=1100+i*400+repeat, CRS_ELAPSED_TIME=100+i*70,
                    DISTANCE=500+i*700+repeat))
                labels.append(label)
    return config, rows, labels


@pytest.mark.parametrize('date', ['numeric', 'categorical', 'cyclic', 'cyclic_trend'])
@pytest.mark.parametrize('clock', ['numeric', 'categorical', 'cyclic'])
def test_encoding_builder_has_no_outcome_sources(study_rows, date, clock):
    from jsonschema import validate
    config, rows, _ = study_rows
    before = fingerprint(config)
    candidate = study_config(config, date, clock)
    features = candidate['profiles']['baseline_study']
    assert not {'ARR_DELAY', 'TAIL_NUM'} & {f['source'] for f in features}
    assert 'CRS_ARR_TIME' in {f['source'] for f in features}
    assert 'year' not in {f['name'] for f in features}
    assert feature_rows(rows[:1], candidate)
    schema = json.loads((Path(__file__).resolve().parents[2] /
                         'configs/flight_features.schema.json').read_text())
    validate(candidate, schema)
    assert fingerprint(config) == before


@pytest.mark.parametrize('source', ['OP_UNIQUE_CARRIER', 'ORIGIN', 'DEST',
                                   'CRS_ELAPSED_TIME', 'DISTANCE', 'FL_DATE',
                                   'CRS_DEP_TIME', 'CRS_ARR_TIME'])
def test_every_source_uses_the_same_exclusion_mechanism(study_rows, source):
    config, rows, _ = study_rows
    full = study_config(config)
    reduced = study_config(config, drop_sources=[source])
    full_specs = full['profiles']['baseline_study']
    assert reduced['profiles']['baseline_study'] == [
        feature for feature in full_specs if feature['source'] != source]
    assert feature_rows(rows[:1], reduced)


def test_default_baseline_includes_arrival_and_matches_full_categorical_recipe(study_rows):
    from sklearn.preprocessing import RobustScaler
    from laia_flights.models.predictor import fit_baseline
    config, rows, labels = study_rows
    assert config['active_profile'] == FROZEN_PROFILE
    study = study_config(config, 'categorical', 'categorical')
    assert config['profiles'][FROZEN_PROFILE] == study['profiles']['baseline_study']
    features = feature_rows(rows[:1], config)[0]
    assert set(features) == {'carrier', 'origin', 'destination', 'scheduled_duration', 'distance',
                             'month', 'day_of_month', 'day_of_week', 'departure_hour', 'departure_minute',
                             'arrival_hour', 'arrival_minute'}
    assert sum(isinstance(value, str) for value in features.values()) == 10
    predictor = fit_baseline(rows[:72], labels[:72], config)
    representation = predictor.estimator.steps[0][1]
    assert isinstance(representation.scaler_, RobustScaler)
    assert set(representation.numeric_) == {'scheduled_duration', 'distance'}
    assert len(representation.categorical_) == 10
    assert predictor.estimator.steps[-1][1].max_iter == 1500
    assert predictor.estimator.steps[-1][1].random_state == 42
    with pytest.raises(ValueError, match='seed 42'):
        fit_baseline(rows[:72], labels[:72], config, seed=43)


def test_frozen_baseline_rejects_nonconverged_fits(study_rows, monkeypatch):
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from laia_flights.models.predictor import fit_baseline
    config, rows, labels = study_rows

    def nonconverged_fit(*args, **kwargs):
        warnings.warn('did not converge', ConvergenceWarning)

    monkeypatch.setattr(LogisticRegression, 'fit', nonconverged_fit)
    with pytest.raises(ConvergenceWarning, match='did not converge'):
        fit_baseline(rows[:72], labels[:72], config)


def test_ordinal_date_is_a_day_index_not_timezone_timestamp(study_rows):
    config, rows, _ = study_rows
    cfg = study_config(config, 'cyclic_trend', 'cyclic')
    values = feature_rows([dict(rows[0], FL_DATE='2022-01-01'),
                           dict(rows[0], FL_DATE='2022-01-02')], cfg)
    assert [r['ordinal_day'] for r in values] == [0, 1]
    pairs = feature_rows([dict(rows[0], CRS_DEP_TIME=2359, CRS_ARR_TIME=2359),
                          dict(rows[0], CRS_DEP_TIME=0, CRS_ARR_TIME=0)], cfg)
    assert pairs[0]['departure_time_sin'] == pairs[0]['arrival_time_sin']
    assert abs(pairs[0]['departure_time_cos']-pairs[1]['departure_time_cos']) < .0001


@pytest.mark.parametrize('scaling', ['standard', 'robust', 'maxabs', 'none'])
def test_scaling_is_fold_fitted_and_survives_serialization(tmp_path, study_rows, scaling):
    config, rows, labels = study_rows
    cfg = study_config(config, 'cyclic_trend', 'categorical')
    estimator = make_pipeline(FeatureRepresentation(numeric_scaling=scaling),
                              LogisticRegression(max_iter=1500, random_state=42))
    estimator.fit(extract_rows(rows[:72], cfg), labels[:72])
    model = FlightPredictor(cfg, estimator)
    representation = model.estimator.steps[0][1]
    before = deepcopy(representation.scaler_.__dict__) if representation.scaler_ is not None else {}
    changed = dict(rows[-1], DISTANCE=999999, ORIGIN='ZZZ')
    expected = model.predict([changed])
    for key, value in before.items():
        assert np.array_equal(value, representation.scaler_.__dict__[key])
    path = tmp_path/'fresh-study.joblib'
    joblib.dump(model, path)
    restored = joblib.load(path)  # only this newly trained synthetic artifact
    assert list(restored.predict([changed])) == list(expected)
    assert create_app(restored).test_client().post('/classify', json={'instances':[changed]}).status_code == 200


def test_evidence_is_training_only_and_descriptive(study_rows):
    config, rows, labels = study_rows
    cfg = study_config(config, 'numeric', 'numeric')
    result = feature_evidence(rows, labels, cfg)
    assert result['model_fitted'] is result['validation_evaluated'] is result['test_evaluated'] is False
    assert result['class_counts'] == dict.fromkeys(config['classes'], 48)
    assert len(result['subgroups']['FL_DATE']) == 12
    assert sum(group['n'] for group in result['subgroups']['ORIGIN']) == len(rows)
    assert 'CRS_ARR_TIME' in result['raw_sources']
    assert result['availability']['ARR_DELAY']['availability'] == 'after_arrival'
    assert 'ARR_DELAY' not in result['raw_sources']
    for day in ('2023-01-01', '2023-12-01'):
        with pytest.raises(ValueError, match='training-period'):
            feature_evidence([dict(row, FL_DATE=day) for row in rows], labels, cfg)


def test_associations_preserve_constants_and_nominal_identity(study_rows):
    config, rows, labels = study_rows
    result = {r['feature']: r for r in training_associations(extract_rows(rows, config), labels)}
    assert result['scheduled_duration']['q_value'] < .05
    assert result['carrier']['method'] == 'chi_square'
    assert result['carrier']['effect_size'] == pytest.approx(1)
    assert result['origin']['status'] == 'constant'
    assert result['origin']['p_value'] is None
    assert result['origin']['q_value'] is None
    assert adjusted_p_values([.01, .04, .03]) == pytest.approx([.03, .04, .04])
    assert adjusted_p_values([]) == []
    assert retain_cyclic_pairs(['hour_sin'], ['hour_sin', 'hour_cos', 'other']) == ['hour_cos', 'hour_sin']


@pytest.mark.parametrize('values', [[float('nan')], [float('inf')], [-.1], [1.1]])
def test_invalid_p_values_are_explicit_errors(values):
    with pytest.raises(ValueError, match='P-values'):
        adjusted_p_values(values)
