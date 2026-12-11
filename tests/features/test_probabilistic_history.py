from datetime import datetime, timedelta, timezone

import pytest

from laia_flights.features.probabilistic_history import KernelHistoryIndex, estimate_probabilities


def query(**changes):
    values = dict(
        origin="JFK", destination="LAX", departure_minutes=5,
        day_of_week=0, month=1, predicted_duration=300,
    )
    return values | changes


def history(label, *, available_at=None, **changes):
    values = dict(
        origin="JFK", destination="LAX", departure_minutes=1435,
        day_of_week=0, month=1, predicted_duration=300, label=label,
        available_at=available_at or datetime(2022, 1, 1, tzinfo=timezone.utc),
    )
    return values | changes


def test_empty_or_not_yet_available_history_has_no_probabilities():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)

    assert estimate_probabilities(query(), [], available_before=cutoff) is None
    assert estimate_probabilities(
        query(), [history("severe_delay", available_at=cutoff)], available_before=cutoff,
    ) is None


def test_probabilities_are_normalized_and_use_circular_time():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)
    probabilities = estimate_probabilities(
        query(),
        [
            history("on_time"),
            history("moderate_delay", departure_minutes=720),
            history("severe_delay", departure_minutes=720),
        ],
        available_before=cutoff,
    )

    assert probabilities is not None
    assert sum(probabilities) == pytest.approx(1.0)
    assert probabilities[0] > probabilities[1]
    assert probabilities[0] > probabilities[2]


def test_hierarchy_backs_off_to_origin_and_global_history():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)
    records = [
        history("moderate_delay", destination="SFO", day_of_week=1, month=2),
        history("severe_delay", origin="SFO", destination="SEA", day_of_week=2, month=3),
    ]

    probabilities = estimate_probabilities(query(), records, available_before=cutoff)

    assert probabilities == pytest.approx((0.0, 0.5454545455, 0.4545454545))


def test_history_availability_is_strict_and_excludes_target_identity():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)
    rows = [
        history("on_time", available_at=cutoff - timedelta(seconds=1), identity="other"),
        history("severe_delay", available_at=cutoff, identity="boundary"),
        history("severe_delay", available_at=cutoff - timedelta(seconds=2), identity="target"),
    ]

    probabilities = estimate_probabilities(
        query(identity="target"), rows, available_before=cutoff,
    )

    assert probabilities == pytest.approx((1.0, 0.0, 0.0))


def test_incremental_index_matches_batch_estimator_and_can_exclude_target():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)
    target = history("severe_delay", identity="target")
    other = history("on_time", identity="other", available_at=cutoff - timedelta(seconds=1))
    index = KernelHistoryIndex()
    index.add(target)
    index.add(other)

    target_query = query(identity="target")
    assert index.estimate(target_query, exclude_identity="target") == pytest.approx((1.0, 0.0, 0.0))
    assert index.estimate(target_query) != index.estimate(target_query, exclude_identity="target")

    expected = estimate_probabilities(target_query, [target, other], available_before=cutoff)
    assert expected == pytest.approx((1.0, 0.0, 0.0))
    removed = index.remove("target")
    assert removed is not None
    assert index.estimate(target_query) == pytest.approx(expected)
    index.restore(removed)
    assert index.estimate(target_query, exclude_identity="target") == pytest.approx(expected)


def test_invalid_bandwidth_and_time_context_are_rejected():
    cutoff = datetime(2022, 1, 2, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="positive"):
        estimate_probabilities(query(), [], available_before=cutoff, sigma_time=0)
    with pytest.raises(ValueError, match="weekday"):
        estimate_probabilities(query(day_of_week=7), [], available_before=cutoff)
