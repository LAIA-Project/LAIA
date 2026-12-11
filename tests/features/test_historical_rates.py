"""Historical severity features must not consume unavailable flight outcomes."""
from datetime import date, datetime, timedelta, timezone

import pytest

from laia_flights.data.historical_rates import prepare_history_row, prepare_scheduled_history_flight
from laia_flights.features import load_config
from laia_flights.features.historical_rates import (
    Flight,
    HistoricalSnapshot,
    LabeledFlight,
    NaturalHistoryStore,
    Prediction,
    build_fold_rates,
    build_fold_rates_incremental,
    local_date_supervision,
    local_departure,
    simulate_arrival_label,
    supervision_at_fit,
)
from laia_flights.monitoring.identity import IneligibleFlight, extract_flight_identity, flight_key


def moment(value):
    return datetime.fromisoformat(value)


def flight(identity, origin="JFK", destination="LAX", when="2022-01-03T08:00:00-05:00"):
    return Flight(identity, origin, destination, moment(when))


def record(identity, label, *, origin="JFK", destination="LAX",
           when="2022-01-03T08:00:00-05:00",
           outcome="2022-01-03T18:00:00+00:00", available="2022-01-04T00:00:00+00:00"):
    return LabeledFlight(flight(identity, origin, destination, when), label, moment(outcome), moment(available))


def snapshot(records, *, cutoff="2022-02-01T00:00:00+00:00",
             history_end="2022-02-01T00:00:00+00:00", source="verified release inventory"):
    return HistoricalSnapshot(records, cutoff=moment(cutoff), history_end=moment(history_end),
                              availability_source=source)


def estimate(history, target=None, group="route_time", alpha=2, min_support=1,
             request="2022-02-02T00:00:00+00:00"):
    target = target or flight("target", when="2022-02-02T08:00:00-05:00")
    return history.estimate(target, requested_at=moment(request), group=group,
                            alpha=alpha, min_support=min_support)


def test_rates_use_natural_counts_and_time_safe_global_prior():
    history = snapshot([record("a", "on_time"), record("b", "severe_delay"),
                        record("c", "moderate_delay", origin="SFO")])
    result = estimate(history)
    assert result.level == "route_time" and result.count == 2
    assert result.probabilities == pytest.approx((5 / 12, 1 / 6, 5 / 12))
    assert sum(result.probabilities) == pytest.approx(1)


def test_sparse_and_unseen_routes_use_supported_fallbacks():
    history = snapshot([record("a", "on_time"), record("b", "severe_delay",
        destination="BOS"), record("c", "moderate_delay", origin="SFO")])
    assert estimate(history, min_support=2).level == "origin"
    unknown = flight("target", "ATL", "ORD", "2022-02-02T08:00:00-05:00")
    result = estimate(history, target=unknown, min_support=2)
    assert result.level == "global" and result.count == 3
    assert result.probabilities == pytest.approx((1 / 3, 1 / 3, 1 / 3))


def test_future_and_equal_boundary_labels_do_not_change_snapshot():
    a = record("a", "on_time")
    after = record("b", "severe_delay", available="2022-02-01T00:00:00+00:00")
    heldout = record("c", "not-a-label", when="2022-02-01T08:00:00-05:00",
                     available="2022-01-04T00:00:00+00:00")
    clean = snapshot([a])
    poisoned = snapshot([heldout, after, a])
    assert poisoned.sha256 == clean.sha256
    assert estimate(poisoned) == estimate(clean)
    assert poisoned.latest_available_at == moment("2022-01-04T00:00:00+00:00")


def test_snapshot_identity_is_order_independent_but_includes_provenance():
    a, b = record("a", "on_time"), record("b", "severe_delay")
    assert snapshot([a, b]).sha256 == snapshot([b, a]).sha256
    assert snapshot([a, b]).sha256 != snapshot([a, b], source="another source").sha256


def test_rejects_self_inclusion_and_future_snapshot():
    history = snapshot([record("a", "on_time")])
    with pytest.raises(ValueError, match="target flight"):
        estimate(history, target=flight("a", when="2022-02-02T08:00:00-05:00"))
    with pytest.raises(ValueError, match="newer"):
        estimate(history, request="2022-01-31T23:59:59+00:00")
    past = flight("target", when="2022-01-31T08:00:00-05:00")
    with pytest.raises(ValueError, match="newer"):
        estimate(history, target=past)


def test_empty_history_never_fabricates_a_prior():
    result = estimate(snapshot([]))
    assert result.probabilities is None
    assert result.count == 0
    assert result.level == "unavailable"


def test_fit_supervision_excludes_unavailable_and_exact_boundary_labels():
    fit_at = moment("2022-02-01T00:00:00+00:00")
    available = record("available", "on_time", available="2022-01-31T23:59:59+00:00")
    tied = record("tied", "severe_delay", available="2022-02-01T00:00:00+00:00")
    late = record("late", "moderate_delay", available="2022-02-02T00:00:00+00:00")
    result = supervision_at_fit([tied, available, late], fit_at=fit_at)
    assert result.admitted == (available,)
    assert result.unavailable_count == 2
    assert supervision_at_fit([available], fit_at=fit_at).admitted == result.admitted


def test_fit_supervision_rejects_duplicate_and_invalid_training_records():
    fit_at = moment("2022-02-01T00:00:00+00:00")
    item = record("a", "on_time")
    with pytest.raises(ValueError, match="Duplicate training"):
        supervision_at_fit([item, item], fit_at=fit_at)
    with pytest.raises(ValueError, match="depart before"):
        supervision_at_fit([record("late", "on_time", when="2022-02-01T08:00:00-05:00")], fit_at=fit_at)
    with pytest.raises(ValueError, match="cannot precede"):
        supervision_at_fit([record("invalid", "on_time", outcome="2022-01-05T00:00:00+00:00")],
                           fit_at=fit_at)


def test_local_date_supervision_fits_before_first_holdout_and_counts_exclusions():
    guam = Flight("guam", "GUM", "HNL", local_departure(
        datetime(2022, 4, 16, 0, 30), "Pacific/Guam"))
    la = Flight("late-la", "LAX", "JFK", local_departure(
        datetime(2022, 4, 15, 23, 30), "America/Los_Angeles"))
    early = Flight("early", "JFK", "LAX", local_departure(
        datetime(2022, 4, 14, 8, 0), "America/New_York"))
    delayed = Flight("delayed", "JFK", "LAX", local_departure(
        datetime(2022, 4, 14, 9, 0), "America/New_York"))
    candidates = [
        LabeledFlight(la, "on_time", moment("2022-04-16T08:00:00+00:00"),
                      moment("2022-04-16T08:00:00+00:00")),
        LabeledFlight(early, "on_time", moment("2022-04-14T16:00:00+00:00"),
                      moment("2022-04-14T16:00:00+00:00")),
        LabeledFlight(delayed, "severe_delay", moment("2022-04-14T18:00:00+00:00"),
                      moment("2022-04-15T14:30:00+00:00")),
    ]
    result = local_date_supervision(candidates, [guam],
                                    holdout_start=date(2022, 4, 16), holdout_end=date(2022, 5, 1))
    assert result.fit_at == moment("2022-04-15T14:30:00+00:00")
    assert [item.flight.identity for item in result.admitted] == ["early"]
    assert result.departures_at_or_after_fit == 1
    assert result.unavailable_count == 1


def test_local_date_supervision_rejects_invalid_or_duplicate_population():
    target = flight("target", when="2022-02-02T08:00:00-05:00")
    options = dict(holdout_start=date(2022, 2, 1), holdout_end=date(2022, 3, 1))
    with pytest.raises(ValueError, match="must not be empty"):
        local_date_supervision([], [], **options)
    with pytest.raises(ValueError, match="outside its local-date"):
        local_date_supervision([], [flight("wrong")], **options)
    with pytest.raises(ValueError, match="Duplicate flight"):
        local_date_supervision([], [target, target], **options)


def test_simulated_receipt_is_actual_arrival_with_rollover():
    source = flight("source", when="2022-01-03T23:30:00-05:00")
    outcome = simulate_arrival_label(source, "severe_delay", departure_delay_minutes=30,
                                     actual_elapsed_minutes=120)
    assert outcome.outcome_at == moment("2022-01-04T07:00:00+00:00")
    assert outcome.available_at == outcome.outcome_at
    before = prediction("before", "2022-01-04T04:00:00-05:00", "2022-01-04T07:00:00+00:00")
    after = prediction("after", "2022-01-04T04:00:00-05:00", "2022-01-04T07:01:00+00:00")
    result = build_fold_rates_incremental(
        [outcome], training=[before, after], holdout=[], fit_at=moment("2022-02-01T00:00:00+00:00"),
        availability_source="simulated actual arrival", group="route", alpha=2, min_support=1,
    )
    assert result.training[0].rate.probabilities is None
    assert result.training[1].rate.probabilities == pytest.approx((0, 0, 1))


def bts_row(**changes):
    row = {
        "FlightDate": "2022-01-03",
        "Reporting_Airline": "AA",
        "Flight_Number_Reporting_Airline": "123",
        "Origin": "JFK",
        "Dest": "LAX",
        "CRSDepTime": "2330",
        "CRSElapsedTime": "180",
        "Cancelled": "0",
        "Diverted": "0",
        "ArrDelay": "60",
        "DepDelay": "30",
        "ActualElapsedTime": "120",
        "ArrTime": "2300",
    }
    row.update(changes)
    return row


def prepare(row, **overrides):
    options = {
        "config": load_config(),
        "origin_timezones": {"JFK": "America/New_York", "LAX": "America/Los_Angeles"},
        "history_start": date(2022, 1, 1),
        "history_end": date(2023, 10, 1),
    }
    options.update(overrides)
    return prepare_history_row(row, **options)


def test_bts_history_row_uses_identity_and_actual_arrival():
    row = bts_row()
    result = prepare(row)
    assert result.flight.identity == flight_key(extract_flight_identity(row, required=True, csv=True))
    assert result.flight.scheduled_at == moment("2022-01-03T23:30:00-05:00")
    assert result.label == "severe_delay"
    assert result.available_at == result.outcome_at == moment("2022-01-04T07:00:00+00:00")


@pytest.mark.parametrize("clock", ["0000", "2400"])
def test_bts_actual_arrival_midnight_representations(clock):
    result = prepare(bts_row(ActualElapsedTime="180", ArrTime=clock))
    assert result.available_at == result.outcome_at == moment("2022-01-04T08:00:00+00:00")


def test_bts_2400_actual_arrival_still_requires_midnight():
    with pytest.raises(ValueError, match="conflicts with destination-local ground truth"):
        prepare(bts_row(ArrTime="2400"))


def test_scheduled_history_flight_does_not_read_holdout_outcomes():
    class GuardedRow(dict):
        def __getitem__(self, key):
            if key in {"Cancelled", "Diverted", "ArrDelay", "DepDelay", "ActualElapsedTime", "ArrTime"}:
                raise AssertionError(f"Read holdout outcome {key}")
            return super().__getitem__(key)

    result = prepare_scheduled_history_flight(
        GuardedRow(bts_row()), config=load_config(),
        origin_timezones={"JFK": "America/New_York", "LAX": "America/Los_Angeles"},
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
    )
    assert result.scheduled_at == moment("2022-01-03T23:30:00-05:00")


def test_bts_history_rejects_protected_dates_before_reading_outcomes():
    class GuardedRow(dict):
        def __getitem__(self, key):
            if key != "FlightDate":
                raise AssertionError(f"Accessed protected field {key}")
            return super().__getitem__(key)

    with pytest.raises(ValueError, match="outside the permitted"):
        prepare(GuardedRow(bts_row(FlightDate="2023-10-01")))
    with pytest.raises(ValueError, match="outside the permitted"):
        prepare_scheduled_history_flight(
            GuardedRow(bts_row(FlightDate="2023-10-01")), config=load_config(),
            origin_timezones={"JFK": "America/New_York"},
            history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        )
    with pytest.raises(ValueError, match="within development"):
        prepare(bts_row(), history_end=date(2024, 1, 1))


@pytest.mark.parametrize(("changes", "error", "message"), [
    ({"Cancelled": "1"}, IneligibleFlight, "cancelled"),
    ({"Diverted": "1"}, IneligibleFlight, "diverted"),
    ({"ArrDelay": ""}, ValueError, "invalid_arr_delay"),
    ({"ActualElapsedTime": "0"}, ValueError, "positive"),
    ({"DepDelay": "NaN"}, ValueError, "finite"),
    ({"CRSElapsedTime": "NaN"}, ValueError, "scheduled flight duration"),
    ({"ArrTime": "2500"}, ValueError, "arrival clock"),
    ({"FlightDate": "2022-03-13", "CRSDepTime": "0230"}, ValueError, "does not exist"),
    ({"FlightDate": "2022-11-06", "CRSDepTime": "0130"}, ValueError, "Ambiguous"),
])
def test_bts_history_rejects_invalid_or_ineligible_rows(changes, error, message):
    with pytest.raises(error, match=message):
        prepare(bts_row(**changes))


def test_bts_history_requires_known_origin_timezone():
    with pytest.raises(ValueError, match="Missing timezone"):
        prepare(bts_row(), origin_timezones={})


def test_bts_history_rejects_missing_destination_timezone():
    with pytest.raises(ValueError, match="Missing timezone for destination"):
        prepare(bts_row(), origin_timezones={"JFK": "America/New_York"})


def test_ambiguous_departure_uses_only_scheduled_fields_for_both_receipt_paths():
    class GuardedRow(dict):
        def __getitem__(self, key):
            if key in {"Cancelled", "Diverted", "ArrDelay", "DepDelay", "ActualElapsedTime"}:
                raise AssertionError(f"Read outcome {key}")
            return super().__getitem__(key)

    row = bts_row(FlightDate="2022-11-06", Origin="LAS", Dest="IAH",
                  CRSDepTime="0100", CRSArrTime="0453", CRSElapsedTime="173", ArrTime="0430")
    zones = {"LAS": "America/Los_Angeles", "IAH": "America/Chicago"}
    scheduled = prepare_scheduled_history_flight(
        GuardedRow(row), config=load_config(), origin_timezones=zones,
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
    )
    labeled = prepare(row, origin_timezones=zones)
    assert scheduled.scheduled_at.astimezone(timezone.utc) == moment("2022-11-06T08:00:00+00:00")
    assert labeled.flight == scheduled
    changed = prepare({**row, "ArrDelay": "0", "DepDelay": "-30", "ArrTime": "0330"},
                      origin_timezones=zones)
    assert changed.flight == labeled.flight


def test_ambiguous_departure_can_select_second_fold_across_date_rollover():
    row = bts_row(FlightDate="2022-11-06", Origin="LAS", Dest="JFK",
                  CRSDepTime="0130", CRSArrTime="0330", CRSElapsedTime="1380", ArrTime="0700")
    result = prepare(row, origin_timezones={"LAS": "America/Los_Angeles", "JFK": "America/New_York"})
    assert result.flight.scheduled_at.astimezone(timezone.utc) == moment("2022-11-06T09:30:00+00:00")


@pytest.mark.parametrize(("changes", "zones", "message"), [
    ({}, {"JFK": "America/New_York"}, "destination timezone"),
    ({}, {"JFK": "America/New_York", "LAX": "America/Los_Angeles"}, "scheduled arrival and duration"),
    ({"CRSArrTime": "0100", "CRSElapsedTime": "180"},
     {"JFK": "America/New_York", "LAX": "America/Los_Angeles"}, "no unique"),
    ({"Dest": "JFK", "CRSDepTime": "0100", "CRSArrTime": "0130", "CRSElapsedTime": "30"},
     {"JFK": "America/New_York"}, "no unique"),
    ({"CRSArrTime": "2400", "CRSElapsedTime": "180"},
     {"JFK": "America/New_York", "LAX": "America/Los_Angeles"}, "scheduled arrival and duration"),
])
def test_ambiguous_departure_rejects_missing_inconsistent_or_multiple_matches(changes, zones, message):
    row = bts_row(**{"FlightDate": "2022-11-06", "CRSDepTime": "0130", **changes})
    with pytest.raises(ValueError, match=message):
        prepare(row, origin_timezones=zones)


def test_local_departure_and_arrival_across_dst_transition():
    scheduled = local_departure(datetime(2022, 3, 13, 1, 30), "America/New_York")
    outcome = simulate_arrival_label(Flight("source", "JFK", "LAX", scheduled), "on_time",
                                     departure_delay_minutes=0, actual_elapsed_minutes=120)
    assert outcome.available_at == moment("2022-03-13T08:30:00+00:00")


@pytest.mark.parametrize(("when", "error"), [
    (datetime(2022, 3, 13, 2, 30), "does not exist"),
    (datetime(2022, 11, 6, 1, 30), "ambiguous"),
])
def test_local_departure_rejects_dst_gaps_and_folds(when, error):
    with pytest.raises(ValueError, match=error):
        local_departure(when, "America/New_York")


def test_local_departure_requires_valid_zone():
    with pytest.raises(ValueError, match="Unknown origin timezone"):
        local_departure(datetime(2022, 1, 1), "not/a-timezone")


@pytest.mark.parametrize(("delay", "elapsed"), [
    (float("nan"), 60), (True, 60), (0, 0), (0, -1), (0, float("inf")), (10**400, 60),
])
def test_simulated_receipt_rejects_invalid_timing(delay, elapsed):
    with pytest.raises(ValueError):
        simulate_arrival_label(flight("source"), "on_time",
                               departure_delay_minutes=delay, actual_elapsed_minutes=elapsed)


def test_rejects_duplicate_outcomes_and_invalid_availability():
    a = record("a", "on_time")
    with pytest.raises(ValueError, match="Duplicate"):
        snapshot([a, a])
    with pytest.raises(ValueError, match="cannot precede"):
        snapshot([record("b", "on_time", outcome="2022-01-05T00:00:00+00:00")])
    with pytest.raises(ValueError, match="timezone-aware"):
        snapshot([record("b", "on_time", available="2022-01-04T00:00:00")])
    with pytest.raises(ValueError, match="evidence source"):
        snapshot([a], source="")


@pytest.mark.parametrize(("group", "expected"), [
    ("route", "route"), ("route_time", "route_time"),
    ("route_weekday", "route_weekday"), ("route_month", "route_month"),
    ("route_joint", "route_joint"),
])
def test_requested_temporal_groups_are_supported(group, expected):
    history = snapshot([record("a", "severe_delay")])
    target = flight("target", when="2023-01-09T08:00:00-05:00")
    assert estimate(history, target=target, group=group).level == expected


@pytest.mark.parametrize(("alpha", "support"), [
    (0, 1), (float("nan"), 1), (10**400, 1), (True, 1), (1, 0), (1, True)])
def test_rejects_invalid_smoothing_and_support(alpha, support):
    with pytest.raises(ValueError):
        estimate(snapshot([record("a", "on_time")]), alpha=alpha, min_support=support)


def fold(records, training, holdout):
    return build_fold_rates(
        records, training=training, holdout=holdout, fit_at=moment("2022-02-01T00:00:00+00:00"),
        availability_source="verified release inventory", group="route", alpha=2, min_support=1,
    )


def prediction(identity, departure, request):
    return Prediction(flight(identity, when=departure), moment(request))


def test_fold_forward_chains_training_and_freezes_holdout_history():
    first = prediction("first", "2022-01-10T08:00:00-05:00", "2022-01-10T12:00:00+00:00")
    second = prediction("second", "2022-01-20T08:00:00-05:00", "2022-01-20T12:00:00+00:00")
    later = prediction("later", "2022-02-02T08:00:00-05:00", "2022-02-02T12:00:00+00:00")
    last = prediction("last", "2022-02-05T08:00:00-05:00", "2022-02-05T12:00:00+00:00")
    first_label = record("first", "severe_delay", when="2022-01-10T08:00:00-05:00",
                         outcome="2022-01-10T18:00:00+00:00", available="2022-01-11T00:00:00+00:00")
    second_label = record("second", "moderate_delay", when="2022-01-20T08:00:00-05:00",
                          outcome="2022-01-20T18:00:00+00:00", available="2022-01-21T00:00:00+00:00")
    delayed = record("delayed", "on_time", available="2022-02-01T00:00:00+00:00")
    heldout = record("later", "severe_delay", when="2022-02-02T08:00:00-05:00",
                     outcome="2022-02-02T18:00:00+00:00", available="2022-02-03T00:00:00+00:00")
    history = [record("warmup", "on_time"), first_label, second_label, delayed, heldout]
    result = fold(iter(history), [first, second], [later, last])
    assert [item.rate.count for item in result.training] == [1, 2]
    assert [item.rate.count for item in result.holdout] == [3, 3]
    assert result.holdout[0].snapshot_sha256 == result.holdout[1].snapshot_sha256
    assert result.training[0].rate.probabilities == pytest.approx((1, 0, 0))
    assert result.training[1].rate.probabilities == pytest.approx((0.5, 0, 0.5))
    assert result.holdout[0].rate.probabilities == pytest.approx((1 / 3, 1 / 3, 1 / 3))

    poisoned = [record("warmup", "on_time"), first_label, second_label,
                record("delayed", "severe_delay", available="2022-02-01T00:00:00+00:00"),
                record("later", "on_time", when="2022-02-02T08:00:00-05:00",
                       outcome="2022-02-02T18:00:00+00:00", available="2022-02-03T00:00:00+00:00")]
    assert fold(reversed(poisoned), [first, second], [later, last]) == result

    changed_second = record("second", "severe_delay", when="2022-01-20T08:00:00-05:00",
                            outcome="2022-01-20T18:00:00+00:00",
                            available="2022-01-21T00:00:00+00:00")
    assert fold([history[0], first_label, changed_second], [first, second], []).training == result.training


def test_training_uses_request_time_when_it_is_before_departure():
    target = prediction("target", "2022-01-10T08:00:00-05:00", "2022-01-10T12:00:00+00:00")
    late = record("late", "severe_delay", outcome="2022-01-09T18:00:00+00:00",
                  available="2022-01-10T12:30:00+00:00")
    result = fold([record("warmup", "on_time"), late], [target], [])
    assert result.training[0].rate.count == 1
    assert result.training[0].rate.probabilities == pytest.approx((1, 0, 0))


def test_fold_rejects_boundaries_duplicate_targets_and_represents_missing_warmup():
    before = prediction("before", "2022-01-10T08:00:00-05:00", "2022-01-10T12:00:00+00:00")
    after = prediction("after", "2022-02-02T08:00:00-05:00", "2022-02-02T12:00:00+00:00")
    with pytest.raises(ValueError, match="Training predictions"):
        fold([], [after], [])
    with pytest.raises(ValueError, match="Holdout predictions"):
        fold([], [], [before])
    with pytest.raises(ValueError, match="Duplicate target"):
        fold([], [before, before], [])
    assert fold([], [before], []).training[0].rate.probabilities is None
    with pytest.raises(ValueError, match="at least one prediction"):
        fold([], [], [])


@pytest.mark.parametrize("group", ["route", "route_time", "route_weekday", "route_month", "route_joint"])
def test_incremental_fold_matches_reference_with_shuffled_and_delayed_history(group):
    start = datetime(2022, 1, 1, 8, tzinfo=timezone.utc)
    labels = ("on_time", "moderate_delay", "severe_delay")
    history = []
    for i in range(24):
        when = start + timedelta(days=i)
        history.append(LabeledFlight(
            Flight(f"historical-{i}", "JFK" if i % 2 else "SFO", "LAX", when),
            labels[i % 3], when + timedelta(hours=2),
            when + timedelta(days=1 + i % 4),
        ))
    # One label is available exactly at the earliest prediction's cutoff.
    history[1] = LabeledFlight(history[1].flight, history[1].label,
                               start + timedelta(days=1, hours=2), start + timedelta(days=4))
    training = [
        Prediction(Flight(f"target-{i}", "JFK", "LAX", start + timedelta(days=i)),
                   start + timedelta(days=i))
        for i in (12, 4, 17, 8, 24)
    ]
    holdout = [
        Prediction(Flight("holdout", "JFK", "LAX", start + timedelta(days=31)),
                   start + timedelta(days=31))
    ]
    options = dict(training=training, holdout=holdout, fit_at=start + timedelta(days=30),
                   availability_source="verified release inventory", group=group, alpha=2, min_support=3)
    reference = build_fold_rates(history, **options)
    incremental = build_fold_rates_incremental(reversed(history), **options)
    assert [row.rate for row in incremental.training] == [row.rate for row in reference.training]
    assert [row.rate for row in incremental.holdout] == [row.rate for row in reference.holdout]
    assert incremental.training[1].rate.count == 1
    assert build_fold_rates_incremental(history, **options) == incremental
    assert incremental.holdout[0].snapshot_sha256 != reference.holdout[0].snapshot_sha256
    changed_source = {**options, "availability_source": "another source"}
    assert (build_fold_rates_incremental(history, **changed_source).holdout[0].snapshot_sha256
            != incremental.holdout[0].snapshot_sha256)

    unavailable = LabeledFlight(
        Flight("future", "JFK", "LAX", start + timedelta(days=31)),
        "severe_delay", start + timedelta(days=31, hours=2), start + timedelta(days=32),
    )
    on_boundary = LabeledFlight(
        Flight("boundary", "JFK", "LAX", start + timedelta(days=28)),
        "on_time", start + timedelta(days=28, hours=2), start + timedelta(days=30),
    )
    assert build_fold_rates_incremental([*history, unavailable, on_boundary], **options) == incremental


def test_incremental_fold_rejects_bad_history_and_self_inclusion():
    target = prediction("target", "2022-01-10T08:00:00-05:00", "2022-01-10T12:00:00+00:00")
    options = dict(training=[target], holdout=[], fit_at=moment("2022-02-01T00:00:00+00:00"),
                   availability_source="verified release inventory", group="route", alpha=2, min_support=1)
    with pytest.raises(ValueError, match="Duplicate historical"):
        build_fold_rates_incremental([record("a", "on_time"), record("a", "severe_delay")], **options)
    with pytest.raises(ValueError, match="cannot precede"):
        build_fold_rates_incremental([record("a", "on_time", outcome="2022-01-05T00:00:00+00:00")],
                                     **options)
    with pytest.raises(ValueError, match="target flight"):
        build_fold_rates_incremental([record("target", "on_time")], **options)
    assert build_fold_rates_incremental([], **options).training[0].rate.probabilities is None


def test_incremental_rolling_updates_only_after_labels_arrive():
    first = prediction("first", "2022-01-10T08:00:00-05:00", "2022-01-10T12:00:00+00:00")
    second = prediction("second", "2022-01-12T08:00:00-05:00", "2022-01-12T12:00:00+00:00")
    heldout = prediction("heldout", "2022-02-02T08:00:00-05:00", "2022-02-02T12:00:00+00:00")
    tied = prediction("tied", "2022-02-03T08:00:00-05:00", "2022-02-03T12:00:00+00:00")
    later = prediction("later", "2022-02-04T08:00:00-05:00", "2022-02-04T12:00:00+00:00")
    first_label = record("first", "on_time", when="2022-01-10T08:00:00-05:00",
                         outcome="2022-01-10T18:00:00+00:00", available="2022-01-11T00:00:00+00:00")
    holdout_label = record("heldout", "severe_delay", when="2022-02-02T08:00:00-05:00",
                           outcome="2022-02-02T18:00:00+00:00", available="2022-02-03T12:00:00+00:00")
    options = dict(training=[first, second], holdout=[later, heldout, tied],
                   fit_at=moment("2022-02-01T00:00:00+00:00"), availability_source="simulated receipts",
                   group="route", alpha=2, min_support=1)
    rolling = build_fold_rates_incremental([holdout_label, first_label], **options, update_holdout=True)
    assert rolling.training[0].rate.probabilities is None
    assert rolling.training[1].rate.probabilities == pytest.approx((1, 0, 0))
    assert [row.rate.count for row in rolling.holdout] == [2, 1, 1]
    assert rolling.holdout[0].rate.probabilities == pytest.approx((0.5, 0, 0.5))
    frozen = build_fold_rates_incremental([holdout_label, first_label], **options)
    assert [row.rate.count for row in frozen.holdout] == [1, 1, 1]
    changed = record("heldout", "moderate_delay", when="2022-02-02T08:00:00-05:00",
                     outcome="2022-02-02T18:00:00+00:00", available="2022-02-03T12:00:00+00:00")
    poisoned = build_fold_rates_incremental([changed, first_label], **options, update_holdout=True)
    assert poisoned.training == rolling.training
    assert poisoned.holdout[1:] == rolling.holdout[1:]
    assert poisoned.holdout[0].rate.probabilities == pytest.approx((0.5, 0.5, 0))
    with pytest.raises(ValueError, match="update policy"):
        build_fold_rates_incremental([first_label], **options, update_holdout="yes")


def test_early_available_label_updates_other_flights_before_source_schedule():
    target = prediction("target", "2022-01-10T08:00:00-05:00", "2022-01-10T12:30:00+00:00")
    early = record("early", "severe_delay", when="2022-01-10T08:00:00-05:00",
                   outcome="2022-01-10T11:00:00+00:00", available="2022-01-10T12:00:00+00:00")
    options = dict(training=[target], holdout=[], fit_at=moment("2022-02-01T00:00:00+00:00"),
                   availability_source="verified release inventory", group="route", alpha=2, min_support=1)
    history = [record("warmup", "on_time"), early]
    reference = build_fold_rates(history, **options)
    incremental = build_fold_rates_incremental(history, **options)
    assert incremental.training[0].rate == reference.training[0].rate
    assert incremental.training[0].rate.count == 2
    assert incremental.training[0].rate.probabilities == pytest.approx((0.5, 0, 0.5))


@pytest.mark.parametrize("builder", [build_fold_rates, build_fold_rates_incremental])
def test_early_arrival_excludes_own_label_from_rate_and_fingerprint(builder):
    source = prediction("source", "2022-01-10T08:00:00-05:00", "2022-01-10T13:00:00+00:00")
    other = prediction("other", "2022-01-10T07:30:00-05:00", "2022-01-10T12:30:00+00:00")
    tied = prediction("tied", "2022-01-10T07:00:00-05:00", "2022-01-10T12:00:00+00:00")
    own = record("source", "severe_delay", when="2022-01-10T08:00:00-05:00",
                 outcome="2022-01-10T11:00:00+00:00", available="2022-01-10T12:00:00+00:00")
    changed = record("source", "moderate_delay", when="2022-01-10T08:00:00-05:00",
                     outcome="2022-01-10T11:00:00+00:00", available="2022-01-10T12:15:00+00:00")
    after = record("source", "on_time", when="2022-01-10T08:00:00-05:00",
                   outcome="2022-01-10T14:00:00+00:00", available="2022-01-10T14:00:00+00:00")
    options = dict(training=[source, other, tied], holdout=[], fit_at=moment("2022-02-01T00:00:00+00:00"),
                   availability_source="simulated arrival", group="route", alpha=2, min_support=1)
    warmup = record("warmup", "on_time")
    middle = record("middle", "moderate_delay", when="2022-01-10T06:00:00-05:00",
                    outcome="2022-01-10T12:40:00+00:00", available="2022-01-10T12:45:00+00:00")
    result = builder([own, warmup, middle], **options)
    poisoned = builder([middle, warmup, changed], **options)
    without_own = builder([warmup, middle], **options)
    after_own = builder([warmup, after, middle], **options)
    assert result.training[0] == poisoned.training[0] == without_own.training[0] == after_own.training[0]
    assert result.training[1].rate.probabilities == pytest.approx((0.5, 0, 0.5))
    assert poisoned.training[1].rate.probabilities == pytest.approx((0.5, 0.5, 0))
    assert result.training[2] == without_own.training[2]


@pytest.mark.parametrize("builder", [build_fold_rates, build_fold_rates_incremental])
def test_frozen_holdout_excludes_early_arrived_target_but_not_for_other_targets(builder):
    fit_at = moment("2022-02-01T12:30:00+00:00")
    source = prediction("source", "2022-02-01T08:00:00-05:00", "2022-02-01T13:00:00+00:00")
    other = prediction("other", "2022-02-01T08:30:00-05:00", "2022-02-01T13:30:00+00:00")
    own = record("source", "severe_delay", when="2022-02-01T08:00:00-05:00",
                 outcome="2022-02-01T11:00:00+00:00", available="2022-02-01T12:00:00+00:00")
    options = dict(training=[], holdout=[source, other], fit_at=fit_at,
                   availability_source="simulated arrival", group="route", alpha=2, min_support=1)
    result = builder([own], **options)
    without_own = builder([], **options)
    assert result.holdout[0] == without_own.holdout[0]
    assert result.holdout[1].rate.probabilities == pytest.approx((0, 0, 1))


@pytest.mark.parametrize("builder", [build_fold_rates, build_fold_rates_incremental])
def test_duplicate_early_target_identity_is_not_hidden_by_self_exclusion(builder):
    source = prediction("source", "2022-01-10T08:00:00-05:00", "2022-01-10T13:00:00+00:00")
    own = record("source", "severe_delay", when="2022-01-10T08:00:00-05:00",
                 outcome="2022-01-10T12:00:00+00:00", available="2022-01-10T12:00:00+00:00")
    with pytest.raises(ValueError, match="Duplicate historical"):
        builder([own, own], training=[source], holdout=[], fit_at=moment("2022-02-01T00:00:00+00:00"),
                availability_source="simulated arrival", group="route", alpha=2, min_support=1)


def test_rolling_early_arrivals_match_reference_at_each_prediction_cutoff():
    fit_at = moment("2022-02-01T12:00:00+00:00")
    tied = prediction("tied", "2022-02-01T07:15:00-05:00", "2022-02-01T12:15:00+00:00")
    other = prediction("other", "2022-02-01T07:30:00-05:00", "2022-02-01T12:30:00+00:00")
    source = prediction("source", "2022-02-01T08:00:00-05:00", "2022-02-01T13:00:00+00:00")
    later = prediction("later", "2022-02-01T09:00:00-05:00", "2022-02-01T14:00:00+00:00")
    own = record("source", "severe_delay", when="2022-02-01T08:00:00-05:00",
                 outcome="2022-02-01T12:15:00+00:00", available="2022-02-01T12:15:00+00:00")
    warmup = record("warmup", "on_time")
    targets = [tied, other, source, later]
    shared = dict(availability_source="simulated arrival", group="route", alpha=2, min_support=1)
    rolling = build_fold_rates_incremental(
        [own, warmup], training=[], holdout=targets, fit_at=fit_at, update_holdout=True, **shared,
    )
    reference = [
        build_fold_rates([own, warmup], training=[], holdout=[target],
                         fit_at=target.requested_at, **shared).holdout[0].rate
        for target in targets
    ]
    assert [row.rate for row in rolling.holdout] == reference
    assert [row.rate.count for row in rolling.holdout] == [1, 2, 1, 2]
    without_own = build_fold_rates_incremental(
        [warmup], training=[], holdout=targets, fit_at=fit_at, update_holdout=True, **shared,
    )
    assert rolling.holdout[2] == without_own.holdout[2]


@pytest.mark.parametrize("group", ["route", "route_time", "route_weekday", "route_month", "route_joint"])
def test_early_arrival_and_self_exclusion_agree_across_fallback_groups(group):
    start = datetime(2022, 1, 1, 8, tzinfo=timezone.utc)
    history = []
    targets = []
    for i in range(24):
        scheduled = start + timedelta(hours=i)
        item = Flight(f"flight-{i}", "JFK" if i % 3 else "SFO",
                      "LAX" if i % 2 else "ORD", scheduled)
        available = scheduled + timedelta(minutes=-90 if i % 2 else 60)
        history.append(LabeledFlight(item, ("on_time", "moderate_delay", "severe_delay")[i % 3],
                                     available, available))
        targets.append(Prediction(item, scheduled))
    options = dict(training=targets[:20], holdout=targets[20:], fit_at=start + timedelta(hours=20),
                   availability_source="simulated arrival", group=group, alpha=2, min_support=3)
    reference = build_fold_rates(reversed(history), **options)
    incremental = build_fold_rates_incremental(history, **options)
    assert [row.rate for row in incremental.training] == [row.rate for row in reference.training]
    assert [row.rate for row in incremental.holdout] == [row.rate for row in reference.holdout]
    for i in range(20):
        without_target = history[:i] + history[i + 1:]
        assert build_fold_rates_incremental(without_target, **options).training[i] == incremental.training[i]


def test_sqlite_natural_history_cold_start_cutoff_and_target_exclusion():
    target = flight("target", origin="JFK", destination="LAX",
                    when="2022-02-01T08:00:00-05:00")
    warmup = record("warmup", "on_time", origin="JFK", destination="LAX",
                    when="2022-01-01T08:00:00-05:00")
    severe = record("severe", "severe_delay", origin="JFK", destination="LAX",
                    when="2022-01-02T08:00:00-05:00")
    own = record("target", "moderate_delay", origin="JFK", destination="LAX",
                 when="2022-01-31T08:00:00-05:00",
                 outcome="2022-01-31T18:00:00+00:00",
                 available="2022-01-31T18:00:00+00:00")
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        cold = store.estimate(target, cutoff=moment("2022-01-01T12:00:00+00:00"),
                              group="route", alpha=2, min_support=1)
        assert cold.probabilities is None
        assert cold.count == 0
        assert cold.level == "unavailable"
        store.add(warmup)
        store.add(severe)
        store.add(own)
        before = store.estimate(target, cutoff=moment("2022-01-31T12:00:00+00:00"),
                                group="route", alpha=2, min_support=1)
        assert before.count == 2
        assert before.level == "route"
        assert before.probabilities == pytest.approx((0.5, 0, 0.5))
        after = store.estimate(target, cutoff=moment("2022-02-01T12:00:00+00:00"),
                               group="route", alpha=2, min_support=1)
        assert after.count == 2
        assert after.probabilities == pytest.approx((0.5, 0, 0.5))
        with pytest.raises(ValueError, match="Duplicate"):
            store.add(warmup)


@pytest.mark.parametrize("group", ["route", "route_time", "route_weekday", "route_month", "route_joint"])
def test_sqlite_natural_history_fallbacks_and_fingerprints(group):
    target = flight("target", origin="JFK", destination="LAX",
                    when="2022-02-02T08:00:00-05:00")
    records = [
        record("a", "on_time", origin="JFK", destination="LAX",
               when="2022-01-01T08:00:00-05:00"),
        record("b", "severe_delay", origin="JFK", destination="BOS",
               when="2022-01-02T08:00:00-05:00"),
        record("c", "moderate_delay", origin="SFO", destination="ORD",
               when="2022-01-03T08:00:00-05:00"),
    ]
    cutoff = moment("2022-02-01T12:00:00+00:00")
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        for item in records:
            store.add(item)
        estimate = store.estimate(target, cutoff=cutoff, group=group, alpha=2, min_support=2)
        assert estimate.level in {"route", "route_time", "route_weekday", "route_month",
                                  "route_joint", "origin", "global"}
        assert estimate.count >= 1
        assert estimate.probabilities is not None
        assert sum(estimate.probabilities) == pytest.approx(1)
        repeated = store.estimate(target, cutoff=cutoff, group=group, alpha=2, min_support=2)
        assert repeated == estimate


def test_sqlite_natural_history_early_availability_and_equal_cutoff():
    target = flight("target", origin="JFK", destination="LAX",
                    when="2022-01-10T08:00:00-05:00")
    other = record("other", "severe_delay", origin="JFK", destination="LAX",
                   when="2022-01-10T08:00:00-05:00",
                   outcome="2022-01-10T11:00:00+00:00",
                   available="2022-01-10T12:00:00+00:00")
    own = record("target", "severe_delay", origin="JFK", destination="LAX",
                 when="2022-01-10T08:00:00-05:00",
                 outcome="2022-01-10T11:00:00+00:00",
                 available="2022-01-10T12:00:00+00:00")
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        store.add(other)
        store.add(own)
        tied = store.estimate(target, cutoff=moment("2022-01-10T13:30:00+00:00"),
                              group="route", alpha=2, min_support=1)
        assert tied.count == 1
        assert tied.probabilities == pytest.approx((0, 0, 1))


def test_sqlite_natural_history_batch_matches_forward_chaining():
    cutoff1 = moment("2022-01-10T12:00:00+00:00")
    cutoff_early = moment("2022-01-10T12:30:00+00:00")
    cutoff2 = moment("2022-01-10T13:30:00+00:00")
    target1 = flight("target1", origin="JFK", destination="LAX",
                     when="2022-01-10T08:00:00-05:00")
    target2 = flight("target2", origin="JFK", destination="LAX",
                     when="2022-01-10T08:30:00-05:00")
    early = record("early", "severe_delay", origin="JFK", destination="LAX",
                   when="2022-01-10T08:00:00-05:00",
                   outcome="2022-01-10T11:00:00+00:00",
                   available="2022-01-10T12:00:00+00:00")
    warmup = record("warmup", "on_time", origin="JFK", destination="LAX",
                    when="2022-01-01T08:00:00-05:00")
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        store.add(warmup)
        store.add(early)
        batch = store.batch_estimates(
            [(target1, cutoff1), (target1, cutoff_early), (target2, cutoff2)],
            alpha=2, min_support=1)
        assert batch[0]["HISTORY_ROUTE_COUNT"] == 1
        assert batch[0]["HISTORY_ROUTE_P_ON_TIME"] == pytest.approx(1)
        assert batch[1]["HISTORY_ROUTE_COUNT"] == 2
        assert batch[1]["HISTORY_ROUTE_P_SEVERE_DELAY"] == pytest.approx(0.5)
        assert batch[2]["HISTORY_ROUTE_COUNT"] == 2
        estimate = store.estimate(target1, cutoff=cutoff_early, group="route",
                                  alpha=2, min_support=1)
        assert estimate.count == 2
        assert estimate.probabilities == pytest.approx((0.5, 0, 0.5))


def test_sqlite_natural_history_snapshot_excludes_future_and_own_outcomes():
    target = flight("target", when="2022-01-10T08:00:00-05:00")
    cutoff = moment("2022-01-10T13:00:00+00:00")
    own = record("target", "severe_delay", when="2022-01-10T08:00:00-05:00",
                 outcome="2022-01-10T11:00:00+00:00",
                 available="2022-01-10T12:00:00+00:00")
    future = record("future", "moderate_delay", when="2022-01-11T08:00:00-05:00",
                    outcome="2022-01-11T14:00:00+00:00",
                    available="2022-01-11T14:00:00+00:00")
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        before = store.estimate(target, cutoff=cutoff, group="route", alpha=2, min_support=1)
        store.add(own)
        store.add(future)
        after = store.estimate(target, cutoff=cutoff, group="route", alpha=2, min_support=1)
        assert before == after


def test_sqlite_batch_early_arrival_matches_reference_with_self_exclusion():
    source = prediction("source", "2022-01-10T08:00:00-05:00", "2022-01-10T13:00:00+00:00")
    other = prediction("other", "2022-01-10T07:30:00-05:00", "2022-01-10T12:30:00+00:00")
    tied = prediction("tied", "2022-01-10T07:00:00-05:00", "2022-01-10T12:00:00+00:00")
    own = record("source", "severe_delay", when="2022-01-10T08:00:00-05:00",
                 outcome="2022-01-10T11:00:00+00:00",
                 available="2022-01-10T12:00:00+00:00")
    warmup = record("warmup", "on_time")
    targets = [source, other, tied]
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        store.add(own)
        store.add(warmup)
        actual = store.batch_estimates(
            [(target.flight, target.requested_at) for target in targets], alpha=2, min_support=1)
        for group, prefix in (("route", "ROUTE"), ("route_time", "ROUTE_TIME")):
            expected = build_fold_rates(
                [own, warmup], training=targets, holdout=[],
                fit_at=moment("2022-02-01T00:00:00+00:00"),
                availability_source="simulated arrival", group=group, alpha=2, min_support=1)
            for values, reference in zip(actual, expected.training, strict=True):
                assert values[f"HISTORY_{prefix}_COUNT"] == reference.rate.count
                assert (
                    values[f"HISTORY_{prefix}_P_ON_TIME"],
                    values[f"HISTORY_{prefix}_P_MODERATE_DELAY"],
                    values[f"HISTORY_{prefix}_P_SEVERE_DELAY"],
                ) == pytest.approx(reference.rate.probabilities)


def test_sqlite_batch_matches_single_estimates_for_unordered_repeated_targets():
    start = datetime(2022, 1, 1, 8, tzinfo=timezone.utc)
    history = []
    for i in range(24):
        scheduled = start + timedelta(hours=i)
        item = Flight(f"flight-{i}", "JFK" if i % 3 else "SFO",
                      "LAX" if i % 2 else "ORD", scheduled)
        available = scheduled + timedelta(minutes=-90 if i % 2 else 60)
        history.append(LabeledFlight(
            item, ("on_time", "moderate_delay", "severe_delay")[i % 3], available, available))
    requests = [
        (history[12].flight, start + timedelta(hours=12)),
        (history[1].flight, start + timedelta(hours=2)),
        (history[12].flight, start + timedelta(hours=11)),
        (history[1].flight, start + timedelta(hours=2)),
        (history[23].flight, start),
    ]
    with NaturalHistoryStore(availability_source="simulated arrival") as store:
        for item in reversed(history):
            store.add(item)
        actual = store.batch_estimates(requests, alpha=2, min_support=3)
        for (target, cutoff), values in zip(requests, actual, strict=True):
            for group, prefix in (("route", "ROUTE"), ("route_time", "ROUTE_TIME")):
                estimate = store.estimate(target, cutoff=cutoff, group=group, alpha=2, min_support=3)
                assert values[f"HISTORY_{prefix}_COUNT"] == estimate.count
                assert values[f"HISTORY_{prefix}_UNAVAILABLE"] == int(estimate.probabilities is None)
                probabilities = (
                    values[f"HISTORY_{prefix}_P_ON_TIME"],
                    values[f"HISTORY_{prefix}_P_MODERATE_DELAY"],
                    values[f"HISTORY_{prefix}_P_SEVERE_DELAY"],
                )
                assert probabilities == pytest.approx(estimate.probabilities or (0, 0, 0))
