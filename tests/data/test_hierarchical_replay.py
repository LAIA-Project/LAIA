import hashlib
import csv
import json
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.data.hierarchical_disk_replay import IndexedBTSReplay
from laia_flights.data.hierarchical_replay import prepare_bts_replay
from laia_flights.features import load_config
from laia_flights.training.hierarchical_research import run_bts_research
from scripts.training.run_hierarchical_research import main


def bts_row(day, number, delay):
    departure = datetime.fromisoformat(day).replace(hour=8, tzinfo=ZoneInfo("America/New_York"))
    arrival = (departure + timedelta(minutes=120)).astimezone(ZoneInfo("America/Los_Angeles"))
    return {
        "FlightDate": day, "Reporting_Airline": "AA",
        "Flight_Number_Reporting_Airline": str(number), "Origin": "JFK", "Dest": "LAX",
        "CRSDepTime": "0800", "CRSArrTime": "1100", "CRSElapsedTime": "180",
        "Distance": "1000", "ArrDelay": str(delay), "Cancelled": "0", "Diverted": "0",
        "DepDelay": "0", "ActualElapsedTime": "120",
        "ArrTime": f"{arrival.hour * 100 + arrival.minute:04d}",
    }


def timezone_mapping(tmp_path):
    source = b"iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n"
    path = tmp_path / "airports.csv"
    path.write_bytes(source)
    return load_airport_timezones(path, expected_sha256=hashlib.sha256(source).hexdigest())


def replay(rows, zones, **overrides):
    options = dict(
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
        max_source_rows=100,
    )
    options.update(overrides)
    return prepare_bts_replay(rows, load_config(), zones, **options)


def test_bts_replay_exposes_simulated_provenance_and_prior_availability(tmp_path):
    rows = [bts_row("2022-01-03", 1, 70), bts_row("2022-01-04", 2, 20)]
    examples, metadata = replay(rows, timezone_mapping(tmp_path))
    assert len(examples) == 2
    assert metadata["schedule_source"] == "simulated_bts_final_schedule"
    assert metadata["event_availability"] == "simulated_at_event"
    assert examples[0].features["prior_route_severe_delay"] is None
    assert examples[1].features["prior_route_severe_delay"] == 1
    assert examples[1].cutoff == datetime(2022, 1, 4, 11, tzinfo=timezone.utc)


@pytest.mark.parametrize("delay_field", ["DepDelay", "DEP_DELAY"])
def test_bts_replay_uses_observed_departure_delay_for_later_targets(tmp_path, delay_field):
    first = bts_row("2022-01-03", 1, 0)
    target = bts_row("2022-01-03", 2, 0)
    target.update(CRSDepTime="1200", ArrTime="1100")
    if delay_field == "DEP_DELAY":
        for row in (first, target):
            row["DEP_DELAY"] = row.pop("DepDelay")
    examples, metadata = replay([first, target], timezone_mapping(tmp_path))
    assert examples[1].features["origin_departure_delay_mean_2h"] == 0.0
    assert metadata["counts"].get("invalid_departure_delay", 0) == 0


def test_bts_replay_rejects_ambiguous_departure_delay_columns(tmp_path):
    row = bts_row("2022-01-03", 1, 0)
    row["DEP_DELAY"] = "0"
    with pytest.raises(ValueError, match="Expected exactly one of DEP_DELAY, DepDelay"):
        replay([row], timezone_mapping(tmp_path))


def test_bts_replay_rejects_resource_overflow_and_q4(tmp_path):
    zones = timezone_mapping(tmp_path)
    with pytest.raises(ValueError, match="source-row budget"):
        replay([bts_row("2022-01-03", 1, 0), bts_row("2022-01-04", 2, 0)],
               zones, max_source_rows=1)
    with pytest.raises(ValueError, match="outside the permitted history interval"):
        replay([bts_row("2023-10-01", 1, 0)], zones)


def test_disk_replay_matches_full_history_with_old_late_arrival(tmp_path):
    rows = [
        bts_row("2022-01-01", 1, 70),
        bts_row("2022-02-28", 2, 20),
        bts_row("2022-03-01", 3, 0),
        bts_row("2022-03-02", 4, 70),
    ]
    rows[0]["DepDelay"] = str(55 * 24 * 60)
    zones = timezone_mapping(tmp_path)
    config = load_config()
    full, _ = replay(rows, zones)
    flights = []
    with IndexedBTSReplay(
        tmp_path / "events.sqlite", config, zones,
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
        max_source_rows=100,
    ) as indexed:
        indexed.ingest(rows, on_eligible=lambda raw, flight, observed, label: flights.append(flight))
        batched, _ = indexed.prepare_batch([flights[2]], max_context_rows=100)
        assert batched == [full[2]]
        assert batched[0].features["prior_route_severe_delay"] > 0
        with pytest.raises(ValueError, match="source-row budget"):
            indexed.prepare_batch([flights[2]], max_context_rows=1)
        changed = replace(flights[2], scheduled_at=flights[2].scheduled_at + timedelta(days=60))
        with pytest.raises(ValueError, match="conflicts with the indexed schedule"):
            indexed.prepare_batch([changed], max_context_rows=100)
    with pytest.raises(FileExistsError, match="already exists"):
        IndexedBTSReplay(
            tmp_path / "events.sqlite", config, zones,
            history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
            schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
            max_source_rows=100,
        )
    with IndexedBTSReplay.open_readonly(
        tmp_path / "events.sqlite", config, zones,
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
        max_source_rows=100,
    ) as reopened:
        target = reopened.flight(flights[2].identity)
        examples, _ = reopened.prepare_batch([target], max_context_rows=100)
        assert examples == [full[2]]


def test_disk_replay_matches_multiple_targets_at_different_cutoffs(tmp_path):
    rows = [
        bts_row("2022-01-03", 1, 0),
        bts_row("2022-01-03", 2, 20),
        bts_row("2022-01-04", 3, 70),
    ]
    rows[1].update(CRSDepTime="1200", ArrTime="1100")
    zones = timezone_mapping(tmp_path)
    full, _ = replay(rows, zones)
    flights = []
    with IndexedBTSReplay(
        tmp_path / "multiple.sqlite", load_config(), zones,
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
        max_source_rows=100,
    ) as indexed:
        indexed.ingest(rows, on_eligible=lambda raw, flight, observed, label: flights.append(flight))
        batched, _ = indexed.prepare_batch([flights[1], flights[2]], max_context_rows=100)
        assert batched == full[1:]
        assert batched[0].features["origin_departure_delay_mean_2h"] == 0.0


def test_synthetic_bts_replay_trains_both_calibrated_research_models(tmp_path):
    rows = [
        bts_row(f"2022-{month:02d}-{day:02d}", month * 100 + day, (0, 20, 70)[day % 3])
        for month in (1, 2, 3, 4) for day in range(1, 10)
    ]
    models, report = run_bts_research(
        rows, load_config(), timezone_mapping(tmp_path),
        history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
        schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
        max_source_rows=100,
        boundaries=[datetime(2022, month, 1, tzinfo=timezone.utc) for month in (2, 3, 4, 5)],
        lightgbm_parameters={"n_estimators": 3},
        catboost_parameters={"iterations": 3},
    )
    assert set(models) == {"flat", "hierarchical"}
    assert all(sum(sum(row) for row in report["metrics"][name]["confusion_matrix"]) == 9 for name in models)
    assert report["provenance"]["source_hash_kind"] == "ordered_canonical_rows_v1"
    assert report["partition_counts"] == [9, 9, 9, 9]
    assert report["scope"] == "offline_research_only"


def test_research_cli_writes_new_research_only_results(tmp_path):
    rows = [
        bts_row(f"2022-{month:02d}-{day:02d}", month * 100 + day, (0, 20, 70)[day % 3])
        for month in (1, 2, 3, 4) for day in range(1, 10)
    ]
    path = tmp_path / "flights.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    zones = timezone_mapping(tmp_path)
    output = tmp_path / "research"
    args = [
        "--data", str(path), "--features", "configs/flight_features.json",
        "--airport-timezones", str(tmp_path / "airports.csv"),
        "--airport-source-sha256", zones.sha256,
        "--history-start", "2022-01-01", "--history-end", "2023-10-01",
        "--schedule-publication-at", "2021-01-01T00:00:00+00:00",
        "--boundaries", *(f"2022-{month:02d}-01T00:00:00+00:00" for month in (2, 3, 4, 5)),
        "--max-source-rows", "100", "--output", str(output),
    ]
    main(args)
    report = json.loads((output / "report.json").read_text())
    assert report["release_permitted"] is False
    assert report["lineage"] == "explicit_local_inputs_not_dvc_verified"
    assert set(report["artifacts_sha256"]) == {"flat", "hierarchical"}
    with pytest.raises(SystemExit):
        main(args)


def test_research_rejects_source_changes_during_execution(tmp_path, monkeypatch):
    rows = [
        bts_row(f"2022-{month:02d}-{day:02d}", month * 100 + day, (0, 20, 70)[day % 3])
        for month in (1, 2, 3, 4) for day in range(1, 10)
    ]
    hashes = iter(["before", "after"])
    monkeypatch.setattr("laia_flights.training.hierarchical_research._source_tree_hash", lambda: next(hashes))
    with pytest.raises(ValueError, match="source tree changed"):
        run_bts_research(
            rows, load_config(), timezone_mapping(tmp_path),
            history_start=date(2022, 1, 1), history_end=date(2023, 10, 1),
            schedule_publication_at=datetime(2021, 1, 1, tzinfo=timezone.utc),
            max_source_rows=100,
            boundaries=[datetime(2022, month, 1, tzinfo=timezone.utc) for month in (2, 3, 4, 5)],
            lightgbm_parameters={"n_estimators": 3},
            catboost_parameters={"iterations": 3},
        )
