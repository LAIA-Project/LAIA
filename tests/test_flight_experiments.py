"""Protect train-only selection/projections and reproducible serving behavior."""
import joblib
import numpy as np
import pytest

from laia_flights.experiments import (FeatureRepresentation, adjusted_p_values,
    extract_rows, fit_experiment, retain_cyclic_pairs, run_comparison,
    training_associations, univariate_auc)
from laia_flights.features import load_config


@pytest.fixture
def sample():
    """Vary days and measurements so inner chronological screening is supported."""
    config=load_config();rng=np.random.default_rng(42)
    train=[];validation=[];labels=[]
    for i in range(180):
        label=i%3
        row=dict(FL_DATE=f'2022-{1+i//30:02d}-{1+i%28:02d}',OP_UNIQUE_CARRIER=['AA','BB','CC'][label],
            ORIGIN='JFK',DEST='LAX',CRS_DEP_TIME=800+label*100+i%50,
            CRS_ELAPSED_TIME=100+label*70+float(rng.normal(0,10)),
            DISTANCE=1000+float(rng.normal(0,100)))
        train.append(row);validation.append(dict(row,FL_DATE='2023-02-01'))
        labels.append(config['classes'][label])
    return config,train,validation,labels


def test_fdr_and_cyclic_group_selection():
    assert adjusted_p_values([.01,.04,.03])==pytest.approx([.03,.04,.04])
    assert retain_cyclic_pairs(['hour_sin'],['hour_sin','hour_cos','other'])==['hour_cos','hour_sin']


def test_association_finds_signal_and_marks_constants(sample):
    config,train,_,labels=sample
    rows=extract_rows(train,config)
    result={r['feature']:r for r in training_associations(rows,labels)}
    assert result['scheduled_duration']['q_value']<.05
    assert result['scheduled_duration']['effect_size']>.7
    assert result['scheduled_duration']['effect_measure']=='eta_squared_h'
    assert result['carrier']['method']=='chi_square'
    assert result['carrier']['effect_size']==pytest.approx(1)
    assert result['year']['status']=='constant' and result['year']['p_value'] is None


def test_auc_screen_is_chronological_inside_train(sample):
    config,train,_,labels=sample
    result=univariate_auc(extract_rows(train,config),labels,[r['FL_DATE'] for r in train],config['classes'])
    assert all(r['inner_validation_start'].startswith('2022-') for r in result)
    duration=next(r for r in result if r['feature']=='scheduled_duration')
    assert duration['macro_ovr_auc']>.9


@pytest.mark.parametrize('mode',['all','pca','lda'])
def test_projection_is_train_fitted_serializable_and_api_compatible(tmp_path,sample,mode):
    from laia_flights.api import create_app
    config,train,validation,labels=sample
    predictor=fit_experiment(train,labels,config,mode=mode)
    representation=predictor.estimator.steps[0][1]
    mean=representation.scaler_.mean_.copy()
    changed=[dict(validation[0],DISTANCE=999999,ORIGIN='ZZZ')]
    expected=predictor.predict(changed)
    assert np.array_equal(mean,representation.scaler_.mean_)
    if mode=='lda':assert representation.dimensions_<=2
    if mode!='all':assert 'year' not in representation.numeric_
    path=tmp_path/'fresh.joblib';joblib.dump(predictor,path)
    restored=joblib.load(path)  # only the newly trained fixture
    assert list(restored.predict(changed))==list(expected)
    assert create_app(restored).test_client().post('/classify',json={'instances':changed}).status_code==200


def test_selection_does_not_depend_on_validation_labels(sample):
    config,train,validation,labels=sample
    left=run_comparison(train,labels,validation,labels,config,profiles=('cyclical',),models=('logistic',))
    right=run_comparison(train,labels,validation,labels[::-1],config,profiles=('cyclical',),models=('logistic',))
    assert left['screening']==right['screening']
    assert len(left['comparison'])==6
    assert all(r['status']=='evaluated' for r in left['comparison'])
    assert left['test_evaluated'] is False


def test_test_dates_are_refused_as_comparison_data(sample):
    config,train,validation,labels=sample
    validation[0]['FL_DATE']='2023-10-01'
    with pytest.raises(ValueError,match='disjoint'):
        run_comparison(train,labels,validation,labels,config)
