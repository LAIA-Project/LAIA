"""Synthetic tests for the isolated writable history-event prototype."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from laia_flights.features.historical_rates import Flight, LabeledFlight, NaturalHistoryStore
from laia_flights.features.history_events import HistoryEventStore
from laia_flights.monitoring.identity import flight_key
from laia_flights.training.compact_data import _attach_natural_history_batch


def fixture_flight(number, *, when="2022-01-03T08:00:00-05:00", origin="JFK", destination="LAX"):
    scheduled = datetime.fromisoformat(when)
    identity = {
        "FL_DATE": scheduled.date().isoformat(),
        "OP_UNIQUE_CARRIER": "AA",
        "OP_CARRIER_FL_NUM": str(number),
        "ORIGIN": origin,
        "DEST": destination,
        "CRS_DEP_TIME": scheduled.hour * 100 + scheduled.minute,
    }
    return identity, Flight(flight_key(identity), origin, destination, scheduled, 350)


def test_reopen_deduplicate_replay_and_conflict_rollback(tmp_path):
    path = tmp_path / "events.db"
    store = HistoryEventStore(path, namespace="simulation")
    identity, flight = fixture_flight(1)
    available = datetime(2022, 1, 3, 18, tzinfo=timezone.utc)
    outcome = available - timedelta(hours=2)
    args = (identity, flight, "severe_delay", available)
    assert store.record(*args, event_id="event-1", provenance="bts", outcome_at=outcome) == "inserted"
    reopened = HistoryEventStore(path, namespace="simulation")
    assert reopened.record(*args, event_id="event-1", provenance="bts", outcome_at=outcome) == "duplicate"
    later = available + timedelta(hours=1)
    assert reopened.record(identity, flight, "severe_delay", later, event_id="event-2",
                           provenance="second-source", outcome_at=outcome) == "duplicate"
    assert [row["event_id"] for row in reopened.replay(limit=1)] == ["event-1"]
    first, second = reopened.replay()
    assert first["flight_identity"] == identity
    assert second["provenance"] == "second-source"
    assert reopened.replay(after_sequence=first["sequence"]) == [second]
    with pytest.raises(ValueError, match="Conflicting"):
        reopened.record(identity, flight, "on_time", later, event_id="event-3", provenance="bts")
    with pytest.raises(ValueError, match="Conflicting"):
        reopened.record(identity, flight, "severe_delay", available - timedelta(seconds=1),
                        event_id="event-4", provenance="bts", outcome_at=outcome)
    with pytest.raises(ValueError, match="Conflicting"):
        reopened.record(*args, event_id="event-1", provenance="changed", outcome_at=outcome)
    assert reopened.replay() == [first, second]


def test_strict_cutoff_self_exclusion_early_arrival_and_reference_parity(tmp_path):
    store = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    first_id, first = fixture_flight(1, when="2022-01-03T10:00:00-05:00")
    second_id, second = fixture_flight(2, when="2022-01-03T09:00:00-05:00")
    target_id, target = fixture_flight(3, when="2022-01-03T08:00:00-05:00")
    earlier = datetime(2022, 1, 3, 12, tzinfo=timezone.utc)
    tie = datetime(2022, 1, 3, 13, tzinfo=timezone.utc)
    # Deliberately insert out of availability order, including an early arrival.
    store.record(second_id, second, "moderate_delay", tie, event_id="2", provenance="simulation",
                 outcome_at=tie)
    store.record(first_id, first, "severe_delay", earlier, event_id="1", provenance="simulation",
                 outcome_at=earlier)
    store.record(target_id, target, "on_time", earlier, event_id="3", provenance="simulation",
                 outcome_at=earlier)
    options = dict(cutoff=tie, group="route_time", alpha=2, min_support=1)
    result = store.estimate(target, **options)
    assert result.count == 1
    assert result.probabilities == (0, 0, 1)
    with NaturalHistoryStore(availability_source="simulation") as reference:
        for flight, label, when in (
            (first, "severe_delay", earlier), (second, "moderate_delay", tie),
            (target, "on_time", earlier),
        ):
            reference.add(LabeledFlight(flight, label, when, when))
        assert result == reference.estimate(target, **options)
    assert store.estimate(target, **dict(options, cutoff=earlier)).level == "unavailable"
    later = store.estimate(target, **dict(options, cutoff=tie + timedelta(microseconds=1)))
    assert later.count == 2
    assert later.probabilities == pytest.approx((0, 0.5, 0.5))
    with pytest.raises(ValueError, match="conflicting scheduled context"):
        store.estimate(Flight(target.identity, "JFK", "LAX",
                              target.scheduled_at + timedelta(hours=1), 350), **options)


def test_namespace_schema_and_input_rejection(tmp_path):
    path = tmp_path / "events.db"
    store = HistoryEventStore(path, namespace="live")
    with pytest.raises(ValueError, match="namespace"):
        HistoryEventStore(path, namespace="sandbox")
    other = HistoryEventStore(tmp_path / "sandbox.db", namespace="sandbox")
    identity, flight = fixture_flight(1)
    stamp = datetime(2022, 1, 3, 18, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="Missing identity"):
        store.record({}, flight, "on_time", stamp, event_id="bad", provenance="source")
    with pytest.raises(ValueError, match="cannot precede"):
        store.record(identity, flight, "on_time", stamp, event_id="bad", provenance="source",
                     outcome_at=stamp + timedelta(seconds=1))
    with pytest.raises(ValueError, match="timezone-aware"):
        store.record(identity, flight, "on_time", stamp.replace(tzinfo=None),
                     event_id="bad", provenance="source")
    assert store.replay() == other.replay() == []
    with sqlite3.connect(tmp_path / "unrelated.db") as db:
        db.execute("CREATE TABLE unrelated (value TEXT)")
    with pytest.raises(ValueError, match="schema"):
        HistoryEventStore(tmp_path / "unrelated.db", namespace="live")
    with sqlite3.connect(tmp_path / "unrelated.db") as db:
        assert db.execute("SELECT COUNT(*) FROM unrelated").fetchone()[0] == 0


@pytest.mark.parametrize("damage", ["version", "namespace", "column"])
def test_schema_drift_rejects_existing_history_handle_without_writing(tmp_path, damage):
    path = tmp_path / "drift.db"
    store = HistoryEventStore(path, namespace="live")
    identity, flight = fixture_flight(1)
    stamp = datetime(2022, 1, 3, 18, tzinfo=timezone.utc)
    store.record(identity, flight, "on_time", stamp, event_id="original", provenance="test")
    db = sqlite3.connect(path)
    with db:
        if damage == "version":
            db.execute("PRAGMA user_version=3")
        elif damage == "namespace":
            db.execute("UPDATE history_store_metadata SET namespace='sandbox'")
        else:
            db.execute("ALTER TABLE receipts RENAME COLUMN provenance TO incompatible")
    db.close()
    before = path.read_bytes()
    other_identity, other = fixture_flight(2)
    for action in (
        lambda: HistoryEventStore(path, namespace="live"),
        lambda: store.record(other_identity, other, "on_time", stamp, event_id="rejected", provenance="test"),
        store.replay,
        lambda: store.estimate(other, cutoff=stamp, group="route", alpha=2, min_support=1),
        lambda: store.batch_model_features(
            [(other, stamp)], sigma_time=60, sigma_duration=20, m=10),
    ):
        with pytest.raises(ValueError, match="schema|namespace|columns"):
            action()
        assert path.read_bytes() == before
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 1


def test_failed_receipt_rolls_back_history_and_reopens(tmp_path):
    path = tmp_path / "events.db"
    store = HistoryEventStore(path, namespace="simulation")
    identity, flight = fixture_flight(1)
    stamp = datetime(2022, 1, 3, 18, tzinfo=timezone.utc)
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TRIGGER reject_receipt BEFORE INSERT ON receipts
                      BEGIN SELECT RAISE(ABORT, 'simulated storage failure'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="simulated storage failure"):
        store.record(identity, flight, "on_time", stamp, event_id="1", provenance="simulation")
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 0
        db.execute("DROP TRIGGER reject_receipt")
    reopened = HistoryEventStore(path, namespace="simulation")
    assert reopened.replay() == []
    assert reopened.record(identity, flight, "on_time", stamp, event_id="1",
                           provenance="simulation") == "inserted"


def test_streamed_batch_rolls_back_on_invalid_receipt_or_interrupted_input(tmp_path):
    store = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    identity, flight = fixture_flight(1)
    event = dict(identity=identity, flight=flight, label="on_time",
                 available_at="2022-01-03T18:00:00Z", event_id="1", provenance="seed")
    with pytest.raises(ValueError, match="Invalid historical label"):
        store.record_batch(iter([event, dict(event, event_id="2", label="invalid")]))
    assert store.replay() == []

    def interrupted():
        yield event
        raise RuntimeError("interrupted source")

    with pytest.raises(RuntimeError, match="interrupted source"):
        store.record_batch(interrupted())
    assert store.replay() == []
    assert store.record_batch(iter([event, event])) == {"inserted": 1, "duplicate": 1}
    assert len(store.replay()) == 1


def test_concurrent_retries_have_one_effect(tmp_path):
    store = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    identity, flight = fixture_flight(1)
    stamp = datetime(2022, 1, 3, 18, tzinfo=timezone.utc)

    def submit(_):
        return store.record(identity, flight, "on_time", stamp, event_id="1", provenance="simulation")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(submit, range(8)))
    assert results.count("inserted") == 1
    assert results.count("duplicate") == 7
    assert len(store.replay()) == 1


def test_model_features_match_training_and_handle_point_in_time_cases(tmp_path):
    events = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    first_id, first = fixture_flight(1, when="2022-01-03T10:00:00-05:00")
    second_id, second = fixture_flight(2, when="2022-01-03T14:00:00-05:00")
    target_id, target = fixture_flight(3, when="2022-01-03T08:00:00-05:00")
    early = datetime(2022, 1, 3, 12, tzinfo=timezone.utc)
    tied = datetime(2022, 1, 3, 13, tzinfo=timezone.utc)
    records = [(first_id, first, "severe_delay", early),
               (second_id, second, "moderate_delay", tied),
               (target_id, target, "on_time", early)]
    with NaturalHistoryStore(availability_source="simulation") as training:
        for identity, flight, label, available in records:
            training.add(LabeledFlight(flight, label, available, available))
            events.record(identity, flight, label, available, event_id=identity["OP_CARRIER_FL_NUM"],
                          provenance="simulation", outcome_at=available)
        item = {"record": {"ORIGIN": target.origin, "DEST": target.destination,
                           "CRS_ELAPSED_TIME": target.predicted_duration},
                "historical": {"identity": target.identity, "scheduled_at": target.scheduled_at.isoformat()}}
        populations = {"windows": [{"natural": [], "balanced": [], "holdout": [item]}],
                       "final": {"natural": [], "balanced": []}}
        _attach_natural_history_batch(
            populations, [tied], training, sigma_time=60, sigma_duration=20, m=10)
        item = populations["windows"][0]["holdout"][0]
        requests = [(target, tied + timedelta(microseconds=1)), (target, early), (target, tied)]
        expected = training.batch_probabilities(
            [(target, tied + timedelta(microseconds=1))],
            sigma_time=60, sigma_duration=20, m=10,
        )[0]
        result = events.batch_model_features(requests, sigma_time=60, sigma_duration=20, m=10)
    assert result[2] == {key: value for key, value in item["record"].items() if key.startswith("HISTORY_")}
    assert result[1] == {}
    assert result[2]["HISTORY_P_SEVERE_DELAY"] == 1
    assert result[0] == dict(zip(
        ("HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY"),
        expected,
        strict=True,
    ))
    invalid = Flight(target.identity, "JFK", "LAX",
                     target.scheduled_at + timedelta(hours=1), target.predicted_duration)
    with pytest.raises(ValueError, match="conflicting scheduled context"):
        events.batch_model_features([(invalid, tied)])
    with pytest.raises(ValueError, match="list"):
        events.batch_model_features(None)
    with pytest.raises(ValueError, match="positive"):
        events.batch_model_features([(target, tied)], sigma_time=0)


def test_model_feature_batch_uses_one_read_snapshot(tmp_path, monkeypatch):
    events = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    first_id, first = fixture_flight(1)
    second_id, second = fixture_flight(2)
    _, target = fixture_flight(3)
    available = datetime(2022, 1, 3, 12, tzinfo=timezone.utc)
    cutoff = available + timedelta(hours=1)
    events.record(first_id, first, "on_time", available, event_id="1", provenance="simulation")
    original = NaturalHistoryStore.batch_probabilities
    inserted = False

    def insert_during_read(store, requests, **options):
        nonlocal inserted
        if not inserted:
            inserted = True
            events.record(second_id, second, "severe_delay", available,
                          event_id="2", provenance="simulation")
        return original(store, requests, **options)

    monkeypatch.setattr(NaturalHistoryStore, "batch_probabilities", insert_during_read)
    results = events.batch_model_features([(target, cutoff), (target, cutoff)])
    assert results[0] == results[1]
    assert results[0]["HISTORY_P_ON_TIME"] == 1
    after = events.batch_model_features([(target, cutoff)])
    assert after[0]["HISTORY_P_ON_TIME"] == pytest.approx(0.5)
    assert after[0]["HISTORY_P_SEVERE_DELAY"] == pytest.approx(0.5)


def test_model_features_apply_origin_and_global_fallbacks(tmp_path):
    events = HistoryEventStore(tmp_path / "events.db", namespace="simulation")
    stamp = datetime(2022, 1, 3, 12, tzinfo=timezone.utc)
    for number, origin, destination, label in [
        (1, "JFK", "LAX", "severe_delay"),
        (2, "JFK", "ORD", "on_time"),
        (3, "SFO", "LAX", "moderate_delay"),
    ]:
        identity, flight = fixture_flight(number, origin=origin, destination=destination)
        events.record(identity, flight, label, stamp, event_id=str(number), provenance="simulation")
    _, same_origin = fixture_flight(4, destination="BOS")
    _, unseen = fixture_flight(5, origin="ATL", destination="BOS")
    cutoff = stamp + timedelta(seconds=1)
    origin, global_ = events.batch_model_features([(same_origin, cutoff), (unseen, cutoff)])
    assert set(origin) == set(global_) == {
        "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY"}
    assert sum(origin.values()) == pytest.approx(1)
    assert sum(global_.values()) == pytest.approx(1)
    assert origin["HISTORY_P_SEVERE_DELAY"] > 0
    assert global_["HISTORY_P_MODERATE_DELAY"] > 0
