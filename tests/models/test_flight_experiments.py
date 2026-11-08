"""Protect fitted representations and reproducible serving behavior."""
import joblib
import numpy as np
import pytest

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from laia_flights.training.representations import FeatureRepresentation
from laia_flights.models.predictor import FlightPredictor
from laia_flights.features import extract_rows, load_config, with_profile


@pytest.fixture
def sample():
    """Vary days and measurements so inner chronological screening is supported."""
    config=with_profile(load_config(), 'cyclical');rng=np.random.default_rng(42)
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


@pytest.mark.parametrize('mode',['all','pca','lda'])
def test_projection_is_train_fitted_serializable_and_api_compatible(tmp_path,sample,mode):
    from laia_flights.serving.api import create_app
    config,train,validation,labels=sample
    estimator = make_pipeline(FeatureRepresentation(mode=mode),
                              LogisticRegression(max_iter=1500, random_state=42))
    estimator.fit(extract_rows(train, config), labels)
    predictor = FlightPredictor(config, estimator)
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

