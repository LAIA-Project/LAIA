"""Chronological sampling with simulated arrival availability."""
import hashlib
import csv
from datetime import date, datetime, timedelta
import json
import sqlite3
import subprocess
import sys
from zoneinfo import ZoneInfo

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config
from laia_flights.training.compact_data import (
    _history_fit_boundaries,
    attach_natural_history_features,
    attach_validation_history,
    paired_population_evidence,
    rolling_validation_history,
    sample_training,
    validation_population_evidence,
    verify_paired_populations,
    window_dataset,
)

KERNEL_OPTIONS = {"sigma_time": 60, "sigma_duration": 20, "m": 10}
HISTORY_FIELDS = (
    "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY",
)


def row(day, number, delay, *, origin="JFK", clock="800", elapsed="120", cancelled="0"):
    hhmm = int(clock)
    departure = datetime.fromisoformat(day).replace(
        hour=hhmm // 100, minute=hhmm % 100, tzinfo=ZoneInfo({
            "JFK": "America/New_York", "LAX": "America/Los_Angeles", "GUM": "Pacific/Guam",
        }[origin]))
    arrival = (departure + timedelta(minutes=float(elapsed))).astimezone(ZoneInfo("America/Los_Angeles"))
    return {
        "FlightDate": day, "Reporting_Airline": "AA", "Flight_Number_Reporting_Airline": str(number),
        "Origin": origin, "Dest": "LAX", "CRSDepTime": clock, "CRSArrTime": "1100",
        "CRSElapsedTime": "180", "Distance": "1000", "ArrDelay": str(delay),
        "Cancelled": cancelled, "Diverted": "0", "DepDelay": "0", "ActualElapsedTime": elapsed,
        "ArrTime": f"{arrival.hour * 100 + arrival.minute:04d}",
    }


@pytest.fixture
def history_inputs(tmp_path, monkeypatch):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\nGUM,Pacific/Guam\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    zones = load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())
    policy = {
        "sampling_seed": 42, "window_train_limit": 30, "window_validation_limit": 30,
        "final_train_limit": 30,
        "windows": [{
            "train_start": "2022-01-01", "train_end": "2022-04-01",
            "validation_start": "2022-04-01", "validation_end": "2022-05-01",
        }],
    }

    class GuardedValidation(dict):
        def __getitem__(self, key):
            if key in {"ArrDelay", "Cancelled", "Diverted", "DepDelay", "ActualElapsedTime", "ArrTime"}:
                raise AssertionError(f"Read validation outcome: {key}")
            return super().__getitem__(key)

    rows = [
        row("2022-01-01", 1, 0), row("2022-01-02", 2, 20), row("2022-01-03", 3, 70),
        row("2022-03-31", 4, 0, origin="LAX", clock="2330"),
        row("2022-03-30", 5, 0, elapsed="1590"),
        row("2022-04-01", 6, 0, origin="GUM", clock="30", cancelled="1"),
        row("2022-04-01", 7, 0), row("2022-04-01", 8, 20), row("2022-04-01", 9, 70),
        GuardedValidation(row("2023-01-01", 10, 0)),
    ]
    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv", lambda paths: iter(rows))
    return zones, policy, rows


def test_historical_sampling_gates_before_reservoir_and_withholds_validation(history_inputs):
    zones, policy, rows = history_inputs
    result = sample_training([], load_config(), policy, history_timezones=zones)
    details = result["historical_sampling"]
    assert details["fit_at"] == ["2022-03-31T14:30:00+00:00"]
    assert details["counts"]["window_0_departure_at_or_after_fit"] == 1
    assert details["counts"]["window_0_label_unavailable_at_fit"] == 1
    assert len(result["windows"][0]["natural"]) == 3
    assert {item["label"] for item in result["windows"][0]["natural"]} == {
        "on_time", "moderate_delay", "severe_delay",
    }
    inputs, labels, folds = window_dataset(result, "natural")
    assert all("historical" not in record for record in inputs)
    assert len(labels) == 6 and len(folds[0][0]) == 3

    # Changing the earliest holdout's future outcome must not move fit or
    # change the paired training population.
    rows[5]["Cancelled"] = "0"
    changed = sample_training([], load_config(), policy, history_timezones=zones)
    assert changed["historical_sampling"]["fit_at"] == details["fit_at"]
    assert changed["windows"][0]["natural"] == result["windows"][0]["natural"]


def test_boundary_scans_later_local_dates_when_they_may_be_earlier(history_inputs):
    zones, policy, rows = history_inputs
    rows[:] = [
        row("2022-04-01", 1, 0, origin="LAX", clock="2330"),
        row("2022-04-02", 2, 0, origin="GUM", clock="30"),
        row("2023-01-01", 3, 0),
    ]
    fit_times = _history_fit_boundaries([], load_config(), policy, zones)
    assert fit_times[0].isoformat() == "2022-04-01T14:30:00+00:00"


def test_historical_sampling_reuses_generator_paths(history_inputs, monkeypatch):
    zones, policy, rows = history_inputs
    paths_seen = []

    def checked(paths):
        paths_seen.append(tuple(paths))
        return iter(rows)

    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv", checked)
    sample_training(iter(["input.csv"]), load_config(), policy, history_timezones=zones)
    assert paths_seen == [("input.csv",), ("input.csv",)]


def test_historical_sampling_rejects_duplicate_flights_and_q4(history_inputs):
    zones, policy, rows = history_inputs
    rows.append(dict(rows[0]))
    with pytest.raises(ValueError, match="Duplicate historical flight identity"):
        sample_training([], load_config(), policy, history_timezones=zones)
    rows.pop()

    class ProtectedRow(dict):
        def __getitem__(self, key):
            if key != "FlightDate":
                raise AssertionError(f"Read protected field: {key}")
            return super().__getitem__(key)

    rows.append(ProtectedRow(row("2023-10-01", 11, 0)))
    with pytest.raises(ValueError, match="Q4"):
        sample_training([], load_config(), policy, history_timezones=zones)


def test_unverifiable_arrivals_are_excluded_from_both_fit_arms_but_not_holdouts(history_inputs):
    from laia_flights.monitoring.identity import extract_flight_identity, flight_key

    zones, policy, rows = history_inputs
    invalid_train = row("2022-01-04", 20, 70)
    invalid_holdout = row("2022-04-01", 21, 70)
    invalid_train["ArrTime"] = invalid_holdout["ArrTime"] = "0001"
    holdout_identity = flight_key(extract_flight_identity(invalid_holdout, required=True, csv=True))
    rows.extend([invalid_train, invalid_holdout])
    baseline = sample_training([], load_config(), policy, history_timezones=zones)
    history = sample_training([], load_config(), policy, history_timezones=zones,
                              natural_history_features=KERNEL_OPTIONS, rolling_holdout_history=True)
    assert baseline["counts"]["unverifiable_arrival_time"] == 2
    assert history["counts"] == baseline["counts"]
    assert history["natural_history_features"]["source_counts"]["unverifiable_arrival_time"] == 2
    for arm in (baseline, history):
        assert all(item["record"]["FL_DATE"] != "2022-01-04" for item in arm["final"]["natural"])
        assert any(item["historical"]["identity"] == holdout_identity
                   for item in arm["windows"][0]["holdout"])
        assert arm["final"]["eligible"] == baseline["final"]["eligible"]


@pytest.mark.parametrize(("day", "clock", "duration"), [
    ("2022-01-04", "800", "0"),
    ("2022-01-04", "800", "NaN"),
    ("2022-01-04", "800", ""),
    ("2022-11-06", "130", "0"),
])
def test_history_store_excludes_invalid_scheduled_duration(history_inputs, day, clock, duration):
    zones, policy, rows = history_inputs
    invalid = row(day, 20, 70, clock=clock)
    invalid["CRSElapsedTime"] = duration
    rows.append(invalid)
    baseline = sample_training([], load_config(), policy, history_timezones=zones)
    history = sample_training([], load_config(), policy, history_timezones=zones,
                              natural_history_features=KERNEL_OPTIONS)
    assert baseline["counts"]["invalid_predictor"] == 1
    assert history["counts"] == baseline["counts"]
    assert [item["historical"]["identity"] for item in history["final"]["natural"]] == [
        item["historical"]["identity"] for item in baseline["final"]["natural"]
    ]
    assert history["natural_history_features"]["source_counts"]["invalid_scheduled_duration"] == 1


def test_attach_natural_history_features_is_opt_in_and_has_cold_start(history_inputs):
    zones, policy, rows = history_inputs
    features = load_config()
    result = sample_training(
        [], features, policy, history_timezones=zones,
        natural_history_features=KERNEL_OPTIONS,
    )
    details = result["natural_history_features"]
    assert {key: details[key] for key in KERNEL_OPTIONS} == KERNEL_OPTIONS
    assert details["store_count"] >= 1
    config = result["feature_config"]
    assert "HISTORY_P_ON_TIME" in config["fields"]
    assert "HISTORY_P_SEVERE_DELAY" in config["fields"]
    assert not any(name.startswith("HISTORY_") and name not in HISTORY_FIELDS
                   for name in config["fields"])
    names = {item["name"] for item in config["profiles"][config["active_profile"]]}
    assert "historical_p_on_time" in names
    assert "historical_p_severe_delay" in names
    for window in result["windows"]:
        for item in [*window["natural"], *window["balanced"], *window["holdout"]]:
            present = [name in item["record"] for name in HISTORY_FIELDS]
            assert len(set(present)) == 1
            if all(present):
                assert sum(item["record"][name] for name in HISTORY_FIELDS) == pytest.approx(1)


def test_historical_sampling_preserves_origin_local_clock(history_inputs):
    zones, policy, _ = history_inputs
    result = sample_training(
        [], load_config(), policy, history_timezones=zones,
        natural_history_features=KERNEL_OPTIONS,
    )
    target = next(item for item in result["windows"][0]["natural"]
                  if item["record"]["FL_DATE"] == "2022-01-02")
    assert target["historical"]["scheduled_at"] == "2022-01-02T08:00:00-05:00"
    assert target["historical_features"] is not None
    assert set(target["historical_features"]) == set(HISTORY_FIELDS)


def test_training_and_writable_store_model_features_match(history_inputs, tmp_path):
    from laia_flights.data.historical_rates import prepare_history_row
    from laia_flights.features.historical_rates import Flight
    from laia_flights.features.history_events import HistoryEventStore
    from laia_flights.monitoring.identity import IneligibleFlight, extract_flight_identity

    zones, policy, rows = history_inputs
    config = load_config()
    options = KERNEL_OPTIONS
    sampled = sample_training([], config, policy, history_timezones=zones,
                              natural_history_features=options)
    heldout = sampled["windows"][0]["holdout"][0]
    same_final = next(item for item in sampled["final"]["natural"]
                      if item["historical"]["identity"] == heldout["historical"]["identity"])
    assert "available_at" not in heldout["historical"]
    assert "available_at" in same_final["historical"]
    assert set(heldout["historical_features"]) == set(HISTORY_FIELDS)
    assert set(same_final["historical_features"]) == set(HISTORY_FIELDS)
    events = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    for row_data in rows:
        if row_data["FlightDate"] >= "2023-01-01":
            continue
        try:
            labeled = prepare_history_row(
                row_data, config=config, origin_timezones=zones.zones,
                history_start=date(2022, 1, 1), history_end=date(2023, 1, 1))
        except IneligibleFlight:
            continue
        identity = extract_flight_identity(row_data, required=True, csv=True)
        events.record(identity, labeled.flight, labeled.label, labeled.available_at,
                      event_id=identity["OP_CARRIER_FL_NUM"], provenance="simulation",
                      outcome_at=labeled.outcome_at)
    pairs = []
    for index, window in enumerate(sampled["windows"]):
        fit_at = datetime.fromisoformat(sampled["historical_sampling"]["fit_at"][index])
        pairs.extend((item, None) for item in [*window["natural"], *window["balanced"]])
        pairs.extend((item, fit_at) for item in window["holdout"])
    pairs.extend((item, None) for item in [*sampled["final"]["natural"], *sampled["final"]["balanced"]])
    requests = []
    for item, cutoff in pairs:
        historical = item["historical"]
        scheduled = datetime.fromisoformat(historical["scheduled_at"])
        target = Flight(historical["identity"], item["record"]["ORIGIN"], item["record"]["DEST"],
                        scheduled, item["record"]["CRS_ELAPSED_TIME"])
        requests.append((target, cutoff or scheduled))
    values = events.batch_model_features(requests)
    assert len(values) == len(pairs)
    for (item, cutoff), actual in zip(pairs, values, strict=True):
        assert actual == {key: value for key, value in item["record"].items() if key.startswith("HISTORY_")}, (
            item["historical"], cutoff)


def test_rolling_validation_history_uses_natural_receipts_and_excludes_self(history_inputs, monkeypatch):
    zones, _, _ = history_inputs
    own = row("2023-01-01", 13, 70, clock="800", elapsed="430")
    own["CRSElapsedTime"] = "360"
    own["ArrTime"] = "1210"
    later = row("2023-01-01", 14, 0, clock="1600", elapsed="180")
    later["CRSArrTime"] = "1600"
    rows = [
        row("2022-12-31", 10, 0),
        row("2023-01-01", 11, 70, clock="600", elapsed="60"),
        row("2023-01-01", 12, 20, clock="700", elapsed="60"),
        own, later,
    ]
    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv", lambda paths: iter(rows))

    class ScheduleOnly(dict):
        def __getitem__(self, key):
            if key in {"ArrDelay", "Cancelled", "Diverted", "DepDelay", "ActualElapsedTime", "ArrTime"}:
                raise AssertionError(f"Read target outcome: {key}")
            return super().__getitem__(key)

    values, metadata = rolling_validation_history(
        [], [ScheduleOnly(later), ScheduleOnly(own)], load_config(), zones)
    assert all(set(item) == set(HISTORY_FIELDS) for item in values)
    assert all(sum(item[name] for name in HISTORY_FIELDS) == pytest.approx(1) for item in values)
    assert metadata["store_count"] == 5
    assert metadata["availability_source"] == "simulated actual arrival"
    assert metadata["history_end"] == "2023-10-01"


def test_rolling_validation_scores_target_with_unverifiable_outcome_without_using_it(history_inputs, monkeypatch):
    zones, _, _ = history_inputs
    prior = row("2022-12-31", 10, 0)
    invalid = row("2023-01-01", 13, 70, clock="800", elapsed="60")
    invalid["ArrTime"] = "0001"
    later = row("2023-01-01", 14, 0, clock="1600", elapsed="180")
    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv", lambda paths: iter([prior, invalid, later]))

    values, metadata = rolling_validation_history([], [invalid, later], load_config(), zones)
    assert metadata["source_counts"]["unverifiable_arrival_time"] == 1
    assert metadata["store_count"] == 2
    assert len(values) == 2
    assert values[1]["HISTORY_P_SEVERE_DELAY"] == pytest.approx(0)


def test_rolling_validation_history_rejects_duplicate_targets_and_protected_data(history_inputs, monkeypatch):
    zones, _, _ = history_inputs
    target = row("2023-01-01", 1, 0)
    with pytest.raises(ValueError, match="Duplicate validation"):
        rolling_validation_history([], [target, target], load_config(), zones)
    with pytest.raises(ValueError, match="outside"):
        rolling_validation_history([], [row("2023-10-01", 2, 0)], load_config(), zones)
    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv", lambda paths: iter([]))
    with pytest.raises(ValueError, match="missing from eligible natural history"):
        rolling_validation_history([], [target], load_config(), zones)

    class ProtectedRow(dict):
        def __getitem__(self, key):
            if key != "FlightDate":
                raise AssertionError(f"Read protected field: {key}")
            return super().__getitem__(key)

    monkeypatch.setattr("laia_flights.training.compact_data.iter_csv",
                        lambda paths: iter([ProtectedRow(row("2023-10-01", 3, 0))]))
    with pytest.raises(ValueError, match="Q4"):
        rolling_validation_history([], [target], load_config(), zones)


def test_validation_identity_retention_preserves_reservoir_and_history_is_nonmutating(history_inputs, monkeypatch):
    from copy import deepcopy
    from laia_flights.data import development_sample
    zones, _, rows = history_inputs
    rows[:] = [
        row('2022-12-31', 1, 0),
        *[row('2023-01-01', number, delay, clock=str(clock), elapsed='60')
          for number, delay, clock in [(2, 0, 600), (3, 20, 700), (4, 70, 800), (5, 0, 900)]],
    ]
    monkeypatch.setattr('laia_flights.data.iter_csv', lambda paths: iter(rows))
    features = load_config()
    options = dict(included_splits=('validation',), max_per_split=3, seed=42)
    baseline, counts = development_sample([], features, **options)
    retained, retained_counts = development_sample([], features, retain_flight_identity=True, **options)
    original = deepcopy(retained['validation'])
    assert counts == retained_counts
    assert baseline['validation'] == [{key: value for key, value in item.items() if key != 'flight_identity'}
                                      for item in original]
    enhanced, metadata = attach_validation_history(
        original, [], features, zones)
    assert original == retained['validation']
    assert metadata['population'] == validation_population_evidence(original)
    assert metadata['population'] == validation_population_evidence(enhanced)
    assert metadata['population'] != validation_population_evidence(list(reversed(original)))
    assert all(set(name for name in item['record'] if name.startswith('HISTORY_'))
               in (set(), set(HISTORY_FIELDS)) for item in enhanced)
    assert all('OP_CARRIER_FL_NUM' not in item['record'] for item in enhanced)
    assert metadata['cutoff'] == 'scheduled_departure'


def test_validation_evidence_rejects_duplicates_and_identity_conflicts(history_inputs, monkeypatch):
    from copy import deepcopy
    from laia_flights.data import development_sample
    _, _, rows = history_inputs
    rows[:] = [row('2023-01-01', 1, 0)]
    monkeypatch.setattr('laia_flights.data.iter_csv', lambda paths: iter(rows))
    sampled, _ = development_sample([], load_config(), retain_flight_identity=True, included_splits=('validation',))
    item = sampled['validation'][0]
    with pytest.raises(ValueError, match='Duplicate validation'):
        validation_population_evidence([item, item])
    changed = deepcopy(item)
    changed['record']['CRS_DEP_TIME'] = 900
    with pytest.raises(ValueError, match='conflicts with predictors'):
        validation_population_evidence([changed])
    rows[0].pop('Flight_Number_Reporting_Airline')
    with pytest.raises(ValueError, match='Missing identity field'):
        development_sample([], load_config(), retain_flight_identity=True, included_splits=('validation',))


@pytest.fixture
def paired_inputs(durable_inputs):
    from copy import deepcopy
    from pathlib import Path
    from laia_flights.checkpoint import run_identity
    from laia_flights.data import development_sample
    from laia_flights.training import compact

    paths, zones, policy = durable_inputs
    features = load_config()
    baseline_config = json.loads(Path('configs/training/compact.json').read_text())
    baseline_config['compact_search'].update(policy)
    history_config = deepcopy(baseline_config)
    options = KERNEL_OPTIONS
    history_config['compact_search'].update(
        natural_history_features=dict(options, airport_source_sha256=zones.sha256),
        rolling_holdout_history=True)
    baseline = sample_training(paths, features, policy, history_timezones=zones, learning_curve_sizes=[6])
    history = sample_training(paths, features, policy, history_timezones=zones,
                              natural_history_features=options, rolling_holdout_history=True,
                              learning_curve_sizes=[6])
    validation, _ = development_sample(
        paths, features, retain_flight_identity=True, included_splits=('validation',))
    spec = compact.make_spec(
        baseline_config, features, 'lightgbm', compact.recipes(baseline_config, features)[0],
        'class_weighted', compact.parameters(baseline_config, 'lightgbm')[0])
    baseline_provenance = run_identity(paths, baseline_config, features, history_timezones=zones)
    history_provenance = run_identity(paths, history_config, features, history_timezones=zones)
    return baseline, history, validation['validation'], baseline_config, history_config, spec, (
        baseline_provenance, history_provenance)


def test_paired_population_evidence_matches_independently_sampled_arms(paired_inputs):
    from copy import deepcopy
    baseline, history, valid, base_config, history_config, spec, provenance = paired_inputs
    left = paired_population_evidence(baseline, valid, base_config,
                                      run_provenance=provenance[0], selected_specs=[spec])
    right = paired_population_evidence(history, valid, history_config,
                                       run_provenance=provenance[1], selected_specs=[spec])
    result = verify_paired_populations(left, right)
    assert result['status'] == 'verified'
    assert left['windows'] == right['windows']
    assert left['learning_curve'] == right['learning_curve']
    with pytest.raises(ValueError, match='Invalid paired'):
        verify_paired_populations(right, right)
    invalid = deepcopy(right)
    invalid['validation']['n'] = '1'
    with pytest.raises(ValueError, match='Invalid paired'):
        verify_paired_populations(left, invalid)


@pytest.mark.parametrize('change,field', [
    ('identity', 'windows'), ('label', 'windows'), ('predictor', 'windows'),
    ('order', 'final'), ('cutoff', 'supervision'), ('curve', 'learning_curve'),
    ('validation', 'validation'), ('seed', 'protocol_sha256'),
    ('weight', 'selected_models'), ('source', 'provenance_sha256'),
])
def test_pairing_rejects_equal_size_but_different_populations_or_protocol(paired_inputs, change, field):
    from copy import deepcopy
    baseline, history, valid, base_config, history_config, spec, provenance = paired_inputs
    left = paired_population_evidence(baseline, valid, base_config,
                                      run_provenance=provenance[0], selected_specs=[spec])
    history, valid, history_config, spec, source = deepcopy((history, valid, history_config, spec, provenance[1]))
    item = history['windows'][0]['natural'][0]
    item = deepcopy(item)
    history['windows'][0]['natural'][0] = item
    if change == 'identity':
        item['historical']['identity'] = 'f' * 64
    elif change == 'label':
        item['label'] = 'severe_delay'
    elif change == 'predictor':
        item['record']['DISTANCE'] += 1
    elif change == 'order':
        history['final']['natural'].reverse()
    elif change == 'cutoff':
        history['historical_sampling']['fit_at'][0] = '2022-01-01T00:00:00+00:00'
    elif change == 'curve':
        history['learning_curve']['6']['natural'].reverse()
    elif change == 'validation':
        valid[0]['label'] = 'severe_delay'
    elif change == 'seed':
        history_config['validation']['seeds'][0] = 100
    elif change == 'weight':
        spec['imbalance_policy'] = 'natural'
    else:
        source['archives'][0]['sha256'] = 'b' * 64
    right = paired_population_evidence(history, valid, history_config,
                                       run_provenance=source, selected_specs=[spec])
    with pytest.raises(ValueError, match=f'Paired population mismatch: {field}'):
        verify_paired_populations(left, right)


def test_single_query_attachment_keeps_holdout_and_final_cutoffs_separate(history_inputs):
    zones, policy, _ = history_inputs
    config = load_config()
    populations = sample_training([], config, policy, history_timezones=zones)
    attached = attach_natural_history_features(populations, [], config, policy, zones)
    heldout = attached["windows"][0]["holdout"][0]
    same_final = next(item for item in attached["final"]["natural"]
                      if item["historical"]["identity"] == heldout["historical"]["identity"])
    assert set(heldout["historical_features"]) == set(HISTORY_FIELDS)
    assert set(same_final["historical_features"]) == set(HISTORY_FIELDS)
    assert "available_at" not in heldout["historical"]
    assert "available_at" in same_final["historical"]


def test_rolling_holdouts_use_available_labels_without_changing_fit_population(history_inputs):
    zones, policy, rows = history_inputs
    own = row("2022-04-01", 6, 70, clock="800", elapsed="430")
    own["CRSElapsedTime"] = "360"
    own["ArrTime"] = "1210"
    rows[:] = [
        row("2022-01-01", 1, 0), row("2022-01-02", 2, 20), row("2022-01-03", 3, 70),
        row("2022-04-01", 4, 0, clock="600", elapsed="60"),
        row("2022-04-01", 5, 20, clock="700", elapsed="60"), own, rows[-1],
    ]
    features = load_config()
    options = KERNEL_OPTIONS
    frozen = sample_training([], features, policy, history_timezones=zones,
                             natural_history_features=options)
    rolling = sample_training([], features, policy, history_timezones=zones,
                              natural_history_features=options, rolling_holdout_history=True)
    single = attach_natural_history_features(
        sample_training([], features, policy, history_timezones=zones),
        [], features, policy, zones, rolling_holdout_history=True,
    )
    assert frozen["windows"][0]["natural"] == rolling["windows"][0]["natural"]
    assert frozen["historical_sampling"] == rolling["historical_sampling"]
    assert rolling["natural_history_features"]["holdout_cutoff"] == "scheduled_departure"
    assert single["historical_features"]["holdout_cutoff"] == "scheduled_departure"
    frozen_probabilities = [
        tuple(item["record"][name] for name in HISTORY_FIELDS)
        for item in frozen["windows"][0]["holdout"]
    ]
    rolling_probabilities = [
        tuple(item["record"][name] for name in HISTORY_FIELDS)
        for item in rolling["windows"][0]["holdout"]
    ]
    assert all(sum(values) == pytest.approx(1) for values in frozen_probabilities)
    assert all(sum(values) == pytest.approx(1) for values in rolling_probabilities)
    assert frozen_probabilities != rolling_probabilities
    assert single["windows"][0]["holdout"] == rolling["windows"][0]["holdout"]
    heldout = rolling["windows"][0]["holdout"][-1]
    final = next(item for item in rolling["final"]["natural"]
                 if item["historical"]["identity"] == heldout["historical"]["identity"])
    assert heldout["record"] is not final["record"]
    assert "available_at" not in heldout["historical"]
    assert "available_at" in final["historical"]


def test_rolling_holdout_requires_explicit_history_and_boolean(history_inputs):
    zones, policy, _ = history_inputs
    with pytest.raises(ValueError, match="requires natural history features"):
        sample_training([], load_config(), policy, history_timezones=zones, rolling_holdout_history=True)
    with pytest.raises(ValueError, match="must be a boolean"):
        sample_training([], load_config(), policy, rolling_holdout_history="yes")


def test_invalid_history_fails_and_removes_temporary_store(history_inputs, monkeypatch):
    from laia_flights.features.historical_rates import NaturalHistoryStore

    zones, policy, rows = history_inputs
    del rows[0]["ActualElapsedTime"]
    temporary_paths = []

    class ObservedStore(NaturalHistoryStore):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            temporary_paths.append(self._temp.name)

    monkeypatch.setattr("laia_flights.training.compact_data.NaturalHistoryStore", ObservedStore)
    with pytest.raises(ValueError, match="Expected exactly one"):
        sample_training(
            [], load_config(), policy, history_timezones=zones,
            natural_history_features=KERNEL_OPTIONS,
        )
    assert len(temporary_paths) == 1
    from pathlib import Path
    assert not Path(temporary_paths[0]).exists()


@pytest.fixture
def durable_inputs(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    airports = tmp_path / "airports.csv"
    airports.write_bytes(source)
    zones = load_airport_timezones(airports, expected_sha256=hashlib.sha256(source).hexdigest())
    paths = [tmp_path / "flights.csv"]
    rows = [
        row("2022-01-01", 1, 0), row("2022-01-02", 2, 20), row("2022-01-03", 3, 70),
        row("2022-04-01", 4, 0), row("2022-04-01", 5, 20), row("2022-04-01", 6, 70),
        row("2023-01-01", 7, 0),
    ]
    with paths[0].open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    policy = {
        "sampling_seed": 42, "window_train_limit": 30, "window_validation_limit": 30,
        "final_train_limit": 30,
        "windows": [{
            "train_start": "2022-01-01", "train_end": "2022-04-01",
            "validation_start": "2022-04-01", "validation_end": "2022-05-01",
        }],
    }
    return paths, zones, policy


def test_durable_store_reopens_and_sampling_reuses_identical_history(durable_inputs, tmp_path, monkeypatch):
    from laia_flights.training.history_store import build_history_store, open_history_store

    paths, zones, policy = durable_inputs
    features = load_config()
    options = KERNEL_OPTIONS
    destination = tmp_path / "history.sqlite3"
    metadata = build_history_store(paths, destination, features, zones)
    assert metadata["record_count"] == 6
    with pytest.raises(FileExistsError):
        build_history_store(paths, destination, features, zones)
    with open_history_store(paths, destination, features, zones)[0] as reopened:
        assert reopened.count == 6
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reopened._db.execute("DELETE FROM history")

    baseline = sample_training(paths, features, policy, history_timezones=zones,
                               natural_history_features=options)
    monkeypatch.setattr("laia_flights.training.compact_data._populate_natural_history_store",
                        lambda *args: pytest.fail("History was rebuilt"))
    cached = sample_training(paths, features, policy, history_timezones=zones,
                             natural_history_features=options, history_store_path=destination)
    assert cached["windows"] == baseline["windows"]
    assert cached["final"] == baseline["final"]
    assert cached["natural_history_features"]["store_content_sha256"] == metadata["content_sha256"]


def test_history_checkpoint_binds_verified_store_and_rolling_cutoff(durable_inputs, tmp_path):
    from copy import deepcopy
    from pathlib import Path
    from laia_flights.checkpoint import TrainingJournal, run_identity
    from laia_flights.features import with_profile
    from laia_flights.training.history_store import build_history_store

    paths, zones, _ = durable_inputs
    experiment = json.loads(Path('configs/training/paired-phase-a-history.json').read_text())
    experiment['compact_search']['natural_history_features']['airport_source_sha256'] = zones.sha256
    features = load_config()
    destination = tmp_path / 'history.sqlite3'
    metadata = build_history_store(paths, destination, with_profile(features, 'cyclical_with_arrival'), zones)
    identity = run_identity(paths, experiment, features, history_timezones=zones,
                            history_store_path=destination)
    assert identity['history']['content_sha256'] == metadata['content_sha256']
    assert identity['history']['identity'] == metadata['identity']
    changed = deepcopy(experiment)
    changed['compact_search']['rolling_holdout_history'] = not experiment['compact_search']['rolling_holdout_history']
    changed_identity = run_identity(paths, changed, features, history_timezones=zones,
                                    history_store_path=destination)
    output = tmp_path / 'checkpoint'
    with TrainingJournal(output, identity):
        pass
    with pytest.raises(ValueError, match='Resume identity mismatch'):
        with TrainingJournal(output, changed_identity, resume=True):
            pytest.fail('A different history cutoff resumed')
    with sqlite3.connect(destination) as db:
        db.execute("UPDATE history SET label='on_time'")
    with pytest.raises(ValueError, match='contents failed integrity'):
        run_identity(paths, experiment, features, history_timezones=zones, history_store_path=destination)


def test_history_checkpoint_requires_mapping_and_binds_timezone_data(durable_inputs, monkeypatch):
    from pathlib import Path
    from laia_flights.checkpoint import run_identity
    from laia_flights.training import history_store

    paths, zones, _ = durable_inputs
    experiment = json.loads(Path('configs/training/paired-phase-a-history.json').read_text())
    experiment['compact_search']['natural_history_features']['airport_source_sha256'] = zones.sha256
    features = load_config()
    with pytest.raises(ValueError, match='pinned airport mapping'):
        run_identity(paths, experiment, features)
    before = run_identity(paths, experiment, features, history_timezones=zones)
    monkeypatch.setattr(history_store, '_timezone_hashes', lambda mapping: {'changed': 'a' * 64})
    after = run_identity(paths, experiment, features, history_timezones=zones)
    assert before['history']['identity']['timezone_data_sha256'] != after['history']['identity']['timezone_data_sha256']


def test_durable_store_verified_reader_retains_consistent_snapshot(durable_inputs, tmp_path):
    from laia_flights.training.history_store import build_history_store, open_history_store

    paths, zones, _ = durable_inputs
    destination = tmp_path / "history.sqlite3"
    build_history_store(paths, destination, load_config(), zones)
    store, _ = open_history_store(paths, destination, load_config(), zones)
    with store, sqlite3.connect(destination, timeout=0) as writer:
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            writer.execute("UPDATE history SET label = 'on_time'")
            writer.commit()
        writer.rollback()
        assert store.count == 6


def test_durable_store_rejects_changed_inputs_and_corrupt_content(durable_inputs, tmp_path):
    from laia_flights.training.history_store import build_history_store, open_history_store

    paths, zones, _ = durable_inputs
    features = load_config()
    destination = tmp_path / "history.sqlite3"
    build_history_store(paths, destination, features, zones)
    original = paths[0].read_bytes()
    paths[0].write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="does not match"):
        open_history_store(paths, destination, features, zones)
    paths[0].write_bytes(original)
    with sqlite3.connect(destination) as db:
        db.execute("UPDATE history SET label = 'on_time' WHERE label = 'severe_delay'")
    with pytest.raises(ValueError, match="contents failed integrity"):
        open_history_store(paths, destination, features, zones)


def test_durable_store_rejects_changed_configuration_and_metadata(durable_inputs, tmp_path):
    from copy import deepcopy
    from laia_flights.training.history_store import build_history_store, open_history_store

    paths, zones, _ = durable_inputs
    features = load_config()
    destination = tmp_path / "history.sqlite3"
    build_history_store(paths, destination, features, zones)
    changed = deepcopy(features)
    changed["splits"]["train"]["start"] = "2022-01-02"
    with pytest.raises(ValueError, match="does not match"):
        open_history_store(paths, destination, changed, zones)
    with sqlite3.connect(destination) as db:
        db.execute("UPDATE history_metadata SET metadata = metadata || ' '")
    with pytest.raises(ValueError, match="metadata failed integrity"):
        open_history_store(paths, destination, features, zones)


def test_durable_store_failed_build_never_publishes_partial_database(durable_inputs, tmp_path):
    from laia_flights.training.history_store import build_history_store

    paths, zones, _ = durable_inputs
    with paths[0].open("a") as stream:
        stream.write(paths[0].read_text().splitlines()[1] + "\n")
    destination = tmp_path / "history.sqlite3"
    with pytest.raises(ValueError, match="Duplicate historical"):
        build_history_store(paths, destination, load_config(), zones)
    assert not destination.exists()
    assert not list(tmp_path.glob("laia-history-*.sqlite3"))


def test_durable_store_rejects_q4_input_without_publication(durable_inputs, tmp_path):
    from laia_flights.training.history_store import build_history_store

    paths, zones, _ = durable_inputs
    with paths[0].open("a", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row("2023-10-01", 8, 0).keys())
        writer.writerow(row("2023-10-01", 8, 0))
    destination = tmp_path / "history.sqlite3"
    with pytest.raises(ValueError, match="Q4"):
        build_history_store(paths, destination, load_config(), zones)
    assert not destination.exists()


def test_durable_store_rejects_input_changes_during_build(durable_inputs, tmp_path, monkeypatch):
    from laia_flights.training import history_store

    paths, zones, _ = durable_inputs
    populate = history_store._populate_natural_history_store

    def changed(*args):
        counts = populate(*args)
        paths[0].write_bytes(paths[0].read_bytes() + b"\n")
        return counts

    monkeypatch.setattr(history_store, "_populate_natural_history_store", changed)
    destination = tmp_path / "history.sqlite3"
    with pytest.raises(ValueError, match="changed during construction"):
        history_store.build_history_store(paths, destination, load_config(), zones)
    assert not destination.exists()
    assert not list(tmp_path.glob("laia-history-*.sqlite3"))


def test_history_store_cli_creates_reopenable_database(durable_inputs, tmp_path):
    from laia_flights.features import with_profile
    from laia_flights.training.history_store import open_history_store

    paths, zones, _ = durable_inputs
    destination = tmp_path / "history.sqlite3"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.training.build_history_store",
         "--data", str(paths[0]), "--output", str(destination),
         "--airport-timezones", str(tmp_path / "airports.csv"),
         "--airport-source-sha256", zones.sha256],
        capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout)["record_count"] == 6
    features = with_profile(load_config(), "cyclical_with_arrival")
    store, _ = open_history_store(paths, destination, features, zones)
    with store:
        assert store.count == 6
