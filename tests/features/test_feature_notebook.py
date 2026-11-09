"""Explicit training-only population boundaries."""
import csv

import pytest

from laia_flights.data import development_sample
from laia_flights.features import load_config, with_profile


def write_inputs(path):
    rows = []
    for month in range(1, 13):
        for repeat in range(4):
            for i in range(3):
                rows.append(dict(FL_DATE=f'2022-{month:02d}-{repeat+1:02d}',
                    OP_UNIQUE_CARRIER=['AA', 'BB', 'CC'][i], ORIGIN='JFK', DEST='LAX',
                    CRS_DEP_TIME=800+i*400+repeat, CRS_ARR_TIME=1100+i*400+repeat,
                    CRS_ELAPSED_TIME=100+i*70, DISTANCE=500+i*700+repeat,
                    ARR_DELAY=[0, 25, 90][i], CANCELLED=0, DIVERTED=0))
    rows.extend([
        dict(rows[0], CRS_ARR_TIME='', DISTANCE=''),
        dict(rows[0], CANCELLED=1),
        *[dict(rows[0], FL_DATE=day, ARR_DELAY='DO NOT PARSE',
               CANCELLED='DO NOT PARSE', DIVERTED='DO NOT PARSE')
          for day in ('2023-02-01', '2023-10-01')],
    ])
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_train_only_sampler_never_inspects_future_labels(tmp_path, monkeypatch):
    from laia_flights import data
    path = tmp_path / 'synthetic.csv'
    write_inputs(path)
    severity = data.severity

    def training_severity(row):
        assert row['FL_DATE'].startswith('2022-')
        return severity(row)

    monkeypatch.setattr(data, 'severity', training_severity)
    config = with_profile(load_config(), 'cyclical_with_arrival')
    samples, counts = development_sample([path], config, included_splits=('train',), audit_fields=True)
    assert set(samples) == {'train'}
    assert len(samples['train']) == 144
    assert counts['withheld_validation_rows'] == counts['protected_test_rows'] == 1
    assert counts['train:invalid_predictor'] == counts['train:cancelled'] == 1
    for field in ('CRS_ARR_TIME', 'DISTANCE'):
        assert counts['train:missing_field:' + field] == 1
        assert counts['train:invalid_field:' + field] == 1
    assert counts['raw'] == 148
    left, _ = development_sample([path], config, max_per_split=30, seed=42, included_splits=('train',))
    # The default development view has exactly the same training reservoir.
    monkeypatch.setattr(data, 'severity', severity)
    right, _ = development_sample([path], config, max_per_split=30, seed=42)
    assert left['train'] == right['train']


@pytest.mark.parametrize('splits', [(), ('test',), ('train', 'train'), ('future',)])
def test_invalid_sampling_views_fail_before_data_read(splits):
    with pytest.raises(ValueError, match='included_splits'):
        development_sample(['/not/read.csv'], load_config(), included_splits=splits)
