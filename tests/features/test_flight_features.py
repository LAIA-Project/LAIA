"""Protect raw-value conventions, legal features and disjoint temporal roles.

Fixtures are synthetic and tiny. Boundary cases assert the flight requirements,
not statistical model quality or behavior of a historical serialized artifact.
"""
import math

import pytest

from laia_flights.data import csv_record, development_sample, severity
from laia_flights.features import (InputError, feature_rows, load_config,
                                  normalize_record, split_for_date, validate_config,
                                  with_profile)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def flight():
    return dict(FL_DATE="2022-01-31", OP_UNIQUE_CARRIER="AA", ORIGIN="JFK",
                DEST="LAX", CRS_DEP_TIME=2355, CRS_ARR_TIME=1050, CRS_ELAPSED_TIME=350, DISTANCE=2400)


@pytest.mark.parametrize("field,value", [
    ("DISTANCE", "2400"), ("DISTANCE", True), ("DISTANCE", float('nan')),
    ("DISTANCE", 10**400),
    ("CRS_DEP_TIME", "0925"), ("CRS_DEP_TIME", 1260), ("CRS_DEP_TIME", 2400),
    ("CRS_DEP_TIME", 1234.5), ("FL_DATE", "2022-02-29"),
    ("FL_DATE", "2022-1-01"), ("FL_DATE", "2022-01-01T00:00:00"),
    ("ORIGIN", "jfk"), ("DEST", None), ("CRS_ELAPSED_TIME", 0),
])
def test_strict_api_conventions(config, flight, field, value):
    flight[field] = value
    with pytest.raises(InputError) as error:
        normalize_record(flight, config)
    assert error.value.errors[0]['field'] == field


def test_missing_and_duplicate_alias(config, flight):
    del flight['ORIGIN']
    with pytest.raises(InputError):
        normalize_record(flight, config)
    flight['Origin'] = 'JFK'
    assert normalize_record(flight, config)['ORIGIN'] == 'JFK'
    flight['ORIGIN'] = 'JFK'
    with pytest.raises(InputError):
        normalize_record(flight, config)


def test_csv_conversion_is_explicit_and_uses_same_features(config, flight):
    # CSV stores numeric text; the API must still reject those same strings.
    raw = {k: str(v) for k, v in flight.items()}
    assert feature_rows([csv_record(raw, config)], config) == feature_rows([flight], config)
    with pytest.raises(InputError):
        normalize_record(raw, config)


def test_calendar_and_clock_extraction(config, flight):
    row = feature_rows([flight], with_profile(config, 'numeric'))[0]
    assert (row['year'], row['month'], row['day_of_month'], row['day_of_week']) == (2022, 1, 31, 1)
    assert (row['departure_hour'], row['departure_minute']) == (23, 55)
    text = feature_rows([flight], with_profile(config, 'textual'))[0]
    assert text['month'] == 'January' and text['day_of_week'] == 'Monday'
    assert text['departure_minute'] == '55'


def test_cyclic_midnight_neighbors_and_leap_month(config, flight):
    config = with_profile(config, 'cyclical')
    a = feature_rows([dict(flight, CRS_DEP_TIME=2359)], config)[0]
    b = feature_rows([dict(flight, CRS_DEP_TIME=1)], config)[0]
    assert math.hypot(a['departure_time_sin'] - b['departure_time_sin'],
                      a['departure_time_cos'] - b['departure_time_cos']) < .01
    leap = feature_rows([dict(flight, FL_DATE='2024-02-29')], config)[0]
    assert leap['day_of_month_sin'] == pytest.approx(math.sin(2 * math.pi * 28 / 29))


@pytest.mark.parametrize('source', ['ARR_DELAY', 'CANCELLED', 'DIVERTED', 'TAIL_NUM', 'FLIGHTS', 'DEP_DELAY'])
def test_outcomes_and_unverified_fields_cannot_enter_profiles(config, source):
    config['profiles']['cyclical'].append(dict(name='leak', source=source,
                                              extract='identity', encoding='numeric'))
    with pytest.raises(ValueError, match='not cleared'):
        validate_config(config)


def test_extra_outcomes_never_change_features(config, flight):
    # Accepting a broad raw row must not let post-cutoff columns influence X.
    baseline = feature_rows([flight], config)
    flight.update(ARR_DELAY=900, DEP_DELAY=850, TAIL_NUM='N123', FLIGHTS=999)
    assert feature_rows([flight], config) == baseline


@pytest.mark.parametrize('day,expected', [('2022-01-01','train'),('2022-12-31','train'),
    ('2023-01-01','validation'),('2023-09-30','validation'),
    ('2023-10-01','test'),('2023-12-31','test')])
def test_split_boundaries_are_disjoint(config, day, expected):
    assert split_for_date(day, config) == expected


def test_config_rejects_overlapping_test(config):
    config['splits']['test']['start'] = '2023-09-30'
    with pytest.raises(ValueError, match='disjoint'):
        validate_config(config)


@pytest.mark.parametrize('delay,label', [(-40,'on_time'),(14.999,'on_time'),
    (15,'moderate_delay'),(59.999,'moderate_delay'),(60,'severe_delay'),(900,'severe_delay')])
def test_target_boundaries(delay, label):
    assert severity(dict(ARR_DELAY=delay, CANCELLED=0, DIVERTED=0)) == (label, None)


@pytest.mark.parametrize('changes', [dict(ARR_DELAY=''),dict(ARR_DELAY='nan'),
    dict(ARR_DELAY='inf'),dict(CANCELLED=1),dict(DIVERTED=1),dict(CANCELLED='unknown')])
def test_invalid_or_ineligible_flights_are_not_labeled(changes):
    row = dict(ARR_DELAY=0, CANCELLED=0, DIVERTED=0, **{})
    row.update(changes)
    label, reason = severity(row)
    assert label is None and reason


def test_test_outcomes_never_enter_development_sample(tmp_path, config, flight):
    # Unparseable held-out outcomes act as a tripwire: development must skip
    # the test row before eligibility/label construction ever examines them.
    import csv
    path = tmp_path / 'flights.csv'
    rows = [dict(flight, ARR_DELAY=15, CANCELLED=0, DIVERTED=0),
            dict(flight, FL_DATE='2023-02-01', ARR_DELAY=60, CANCELLED=0, DIVERTED=0),
            dict(flight, FL_DATE='2023-10-01', ARR_DELAY='do not parse test labels',
                 CANCELLED='do not parse', DIVERTED='do not parse')]
    with path.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    samples, counts = development_sample([path], config)
    assert set(samples) == {'train', 'validation'}
    assert samples['validation'][0]['label'] == 'severe_delay'
    assert counts['protected_test_rows'] == 1
