"""Known-answer checks for monitoring, independent of model training or servers."""
from collections import Counter
from copy import deepcopy
import json
import re

import pytest

from laia_flights.monitoring.report import build_report, flight_date_report


CLASSES = ("on_time", "moderate_delay", "severe_delay")


def prediction(index, label=None, predicted="on_time", *, model="v1", config="config1",
               carrier="AA", origin="JFK", distance=100):
    return dict(prediction_id=f"prediction-{index}", request_id=f"request-{index}",
                occurred_at="2023-02-01T00:00:00Z", model_version=model,
                config_sha256=config,
                features=dict(FL_DATE="2023-02-01", OP_UNIQUE_CARRIER=carrier,
                              ORIGIN=origin, DEST="LAX", CRS_DEP_TIME=800,
                              CRS_ELAPSED_TIME=100, DISTANCE=distance),
                predicted_class=predicted, label=label,
                label_available_at="2023-02-02T00:00:00Z" if label else None)


def snapshot(predictions=(), requests=None):
    rows = list(predictions)
    if requests is None:
        requests = [dict(request_id=row["request_id"], occurred_at=row["occurred_at"],
                         model_version=row["model_version"], config_sha256=row["config_sha256"],
                         status_code=200, latency_ms=10, batch_size=1) for row in rows]
    return dict(requests=requests, predictions=rows)


def test_empty_snapshot_is_not_zero_accuracy_and_contains_no_nan():
    report = build_report(snapshot())
    assert report["service"]["status"] == "no_requests"
    assert report["service"]["server_error_rate"] is None
    assert report["service"]["p95_latency_ms"] is None
    assert report["prediction_count"] == 0
    assert report["models"] == []
    assert report["alerts"] == []
    json.dumps(report, allow_nan=False)


def test_request_metrics_do_not_count_batch_flights_as_requests():
    rows = [prediction(i) for i in range(10)]
    requests = [dict(request_id=f"r{i}", status_code=code, latency_ms=latency, batch_size=size)
                for i, (code, latency, size) in enumerate(
                    [(200, 10, 10), (400, 20, 0), (503, 30, 0), (200, 40, 1)])]
    report = build_report(snapshot(rows, requests), minimum_service_support=1,
                          max_error_rate=.2, max_latency_ms=35)
    service = report["service"]
    assert report["prediction_count"] == 10
    assert service["request_count"] == 4
    assert service["success_count"] == 2
    assert service["client_error_count"] == service["server_error_count"] == 1
    assert service["server_error_rate"] == service["client_error_rate"] == .25
    assert service["p50_latency_ms"] == 20
    assert service["p95_latency_ms"] == 40
    assert {a["kind"] for a in report["alerts"]} == {"service_error_rate", "client_error_rate", "p95_latency"}


def test_delayed_labels_change_pending_status_without_inventing_errors():
    source = snapshot([prediction(0), prediction(1), prediction(2)])
    before = build_report(source, minimum_support=3)
    overall = before["models"][0]["overall"]
    assert overall["status"] == "awaiting_labels"
    assert overall["prediction_count"] == overall["pending_count"] == 3
    assert overall["n"] == overall["label_coverage"] == 0
    assert overall["metrics"] is overall["actual_class_distribution"] is None
    assert overall["predicted_class_distribution"] == {
        "on_time": 1, "moderate_delay": 0, "severe_delay": 0}
    assert before["alerts"] == []
    # This represents a later store snapshot after all three labels are released.
    for row, label in zip(source["predictions"], CLASSES):
        row["label"] = label
        row["predicted_class"] = label
        row["label_available_at"] = "2023-02-02T00:00:00Z"
    after = build_report(source, minimum_support=3)
    assert after["models"][0]["overall"]["pending_count"] == 0
    assert after["models"][0]["overall"]["label_coverage"] == 1
    assert after["models"][0]["overall"]["actual_class_distribution"] == dict.fromkeys(CLASSES, 1 / 3)
    assert after["models"][0]["overall"]["metrics"]["accuracy"] == 1
    assert after["models"][0]["overall"]["metrics"]["macro_f1"] == 1


def test_partial_label_coverage_is_exposed_without_treating_pending_as_errors():
    rows = [prediction(0, "on_time"), prediction(1), prediction(2)]
    report = build_report(snapshot(rows), minimum_support=1)
    overall = report["models"][0]["overall"]
    assert overall["label_coverage"] == pytest.approx(1 / 3)
    assert overall["metrics"]["accuracy"] == 1
    assert overall["actual_class_distribution"] == {
        "on_time": 1, "moderate_delay": 0, "severe_delay": 0}
    assert report["models"][0]["subgroups"]["airline"]["AA"]["label_coverage"] == pytest.approx(1 / 3)
    assert not any(a["metric"] == "label_coverage" for a in report["alerts"])


def test_label_maturity_requires_explicit_as_of_and_observes_grace_period():
    source = snapshot([prediction(i) for i in range(3)])
    unconfigured = build_report(source, minimum_support=3)["models"][0]["overall"]
    assert unconfigured["maturity_status"] == "not_configured"
    assert unconfigured["mature_count"] is unconfigured["mature_label_coverage"] is None
    before = build_report(source, minimum_support=3, as_of="2023-02-01T23:59:59Z")
    overall = before["models"][0]["overall"]
    assert overall["maturity_status"] == "awaiting_maturity"
    assert overall["mature_count"] == overall["mature_labeled_count"] == 0
    assert overall["mature_label_coverage"] is None
    assert before["alerts"] == []
    # At the inclusive one-day SLA boundary an entirely broken label feed alerts.
    after = build_report(source, minimum_support=3, as_of="2023-02-02T00:00:00Z")
    mature = after["models"][0]["overall"]
    assert mature["status"] == "awaiting_labels"
    assert mature["maturity_status"] == "evaluated"
    assert mature["mature_count"] == 3
    assert mature["mature_labeled_count"] == mature["mature_label_coverage"] == 0
    assert any(a["kind"] == "label_coverage" and a["scope"] == "overall" for a in after["alerts"])
    assert any(a["kind"] == "label_coverage" and a["scope"] == "airline" and a["group"] == "AA"
               for a in after["alerts"])


def test_mature_label_coverage_excludes_young_predictions_from_denominator():
    rows = [prediction(i, "on_time" if i == 0 else None) for i in range(103)]
    for row in rows[3:]:
        row["occurred_at"] = "2023-02-02T12:00:00Z"
    report = build_report(snapshot(rows), minimum_support=3,
                          as_of="2023-02-03T00:00:00Z", min_mature_label_coverage=.5,
                          expected_label_delay_seconds=172800)
    overall = report["models"][0]["overall"]
    assert overall["label_coverage"] == pytest.approx(1 / 103)
    assert overall["mature_count"] == 3
    assert overall["mature_labeled_count"] == 1
    assert overall["mature_label_coverage"] == pytest.approx(1 / 3)
    alert = next(a for a in report["alerts"] if a["kind"] == "label_coverage" and a["scope"] == "overall")
    assert alert["value"] == pytest.approx(1 / 3)
    assert alert["threshold"] == .5


def test_small_mature_cohort_is_visible_but_cannot_alert():
    rows = [prediction(i) for i in range(20)]
    for row in rows[2:]:
        row["occurred_at"] = "2023-02-02T12:00:00Z"
    report = build_report(snapshot(rows), minimum_support=3, as_of="2023-02-03T00:00:00Z")
    overall = report["models"][0]["overall"]
    assert overall["maturity_status"] == "insufficient_support"
    assert overall["mature_count"] == 2
    assert not any(a["kind"] == "label_coverage" for a in report["alerts"])


def test_labels_not_yet_available_at_as_of_are_hidden_without_mutating_input():
    source = snapshot([prediction(i, CLASSES[i], CLASSES[i]) for i in range(3)])
    original = deepcopy(source)
    report = build_report(source, minimum_support=3, as_of="2023-02-01T12:00:00Z")
    overall = report["models"][0]["overall"]
    assert overall["status"] == "awaiting_labels"
    assert overall["n"] == 0
    assert overall["metrics"] is overall["actual_class_distribution"] is None
    assert report["alerts"] == []
    assert source == original


def test_aware_offsets_normalize_to_same_maturity_boundary():
    source = snapshot([prediction(i, "on_time") for i in range(3)])
    report = build_report(source, minimum_support=3, as_of="2023-02-03T01:00:00+01:00")
    overall = report["models"][0]["overall"]
    assert report["as_of"] == "2023-02-03T00:00:00.000000Z"
    assert overall["mature_label_coverage"] == 1
    assert not any(a["kind"] == "label_coverage" for a in report["alerts"])


@pytest.mark.parametrize("as_of", ["2023-02-03", "2023-02-03T00:00:00", "invalid", 12])
def test_invalid_or_naive_as_of_is_rejected(as_of):
    with pytest.raises(ValueError):
        build_report(snapshot([prediction(0)]), as_of=as_of)


def test_maturity_rejects_invalid_or_future_observation_times():
    source = snapshot([prediction(0)])
    with pytest.raises(ValueError, match="Prediction time"):
        build_report(source, as_of="2023-01-31T23:59:59Z")
    source["predictions"][0]["occurred_at"] = "2023-02-01T00:00:00"
    with pytest.raises(ValueError, match="timezone"):
        build_report(source, as_of="2023-02-03T00:00:00Z")


def test_label_availability_cannot_precede_prediction_time():
    source = snapshot([prediction(0, "on_time")])
    source["predictions"][0]["label_available_at"] = "2023-01-31T00:00:00Z"
    with pytest.raises(ValueError, match="availability"):
        build_report(source, as_of="2023-02-03T00:00:00Z")


def test_hand_calculated_confusion_and_macro_f1():
    rows = [prediction(0, CLASSES[0], CLASSES[0]),
            prediction(1, CLASSES[1], CLASSES[0]),
            prediction(2, CLASSES[2], CLASSES[2])]
    metrics = build_report(snapshot(rows), minimum_support=3)["models"][0]["overall"]["metrics"]
    assert metrics["class_order"] == list(CLASSES)
    assert metrics["confusion_matrix"] == [[1, 0, 0], [1, 0, 0], [0, 0, 1]]
    assert metrics["support"] == dict.fromkeys(CLASSES, 1)
    assert metrics["accuracy"] == pytest.approx(2 / 3)
    assert metrics["macro_f1"] == pytest.approx(5 / 9)
    assert metrics["severe_recall"] == 1


def test_class_shares_compare_predicted_and_actual_on_the_same_labelled_rows():
    from laia_flights.monitoring.service import prometheus_metrics

    def exported(rows):
        report = dict(build_report(snapshot(rows), minimum_support=1), mode="live",
                      generated_at="2023-02-03T00:00:00Z", label_delay_seconds={})
        return {(m["scope"], m["source"], m["cls"]): float(m["value"]) for m in re.finditer(
            r'laia_monitor_class_share\{class="(?P<cls>\w+)",[^}]*scope="(?P<scope>\w+)",'
            r'source="(?P<source>\w+)"\} (?P<value>\S+)', prometheus_metrics(report))}

    pairs = [(CLASSES[0], CLASSES[0]), (CLASSES[1], CLASSES[0]),
             (CLASSES[2], CLASSES[2]), (CLASSES[2], CLASSES[1])]
    rows = [prediction(i, label, predicted) for i, (label, predicted) in enumerate(pairs)]
    # An unlabelled prediction must not skew the predicted share against the labelled actual share.
    rows.append(prediction(4, predicted=CLASSES[2]))
    shares = exported(rows)
    expected = {("predicted", CLASSES[0]): .5, ("predicted", CLASSES[1]): .25, ("predicted", CLASSES[2]): .25,
                ("actual", CLASSES[0]): .25, ("actual", CLASSES[1]): .25, ("actual", CLASSES[2]): .5}
    for scope in ("overall", "airline", "origin"):
        assert {key[1:]: value for key, value in shares.items() if key[0] == scope} == expected
    # No labels means nothing to compare, not a zero share.
    assert exported([prediction(0)]) == {}


def test_flight_date_scores_match_window_scores_and_dates_stay_bounded():
    from laia_flights.monitoring.service import prometheus_metrics

    def grouped(rows):
        keys = Counter((row["model_version"], row["config_sha256"], row["features"].get("FL_DATE"),
                        row["predicted_class"], row["label"]) for row in rows)
        return [dict(model_version=model, config_sha256=config, flight_date=day, predicted_class=predicted,
                     label=label, count=count) for (model, config, day, predicted, label), count in keys.items()]

    def exported(flight_dates):
        return prometheus_metrics(dict(build_report(snapshot()), mode="live", generated_at="2023-02-03T00:00:00Z",
                                       label_delay_seconds={}, flight_dates=flight_dates))

    pairs = [(CLASSES[0], CLASSES[0]), (CLASSES[1], CLASSES[0]),
             (CLASSES[2], CLASSES[2]), (CLASSES[2], CLASSES[1])]
    rows = [prediction(i, label, predicted) for i, (label, predicted) in enumerate(pairs)]
    rows.append(prediction(4, predicted=CLASSES[2]))
    report = flight_date_report(grouped(rows), minimum_support=1)
    day = report[0]["dates"]["2023-02-01"]
    # Grouped counts must give exactly the scores the row-by-row window report gives.
    assert day["metrics"] == build_report(snapshot(rows), minimum_support=1)["models"][0]["overall"]["metrics"]
    assert (day["status"], day["prediction_count"], day["n"], day["label_coverage"]) == ("evaluated", 5, 4, .8)
    text = exported(report)
    identity = 'config_sha256="config1",flight_date="2023-02-01",mode="live",model_version="v1"'
    assert f"laia_monitor_flight_date_predictions{{{identity}}} 5\n" in text
    assert f"laia_monitor_flight_date_label_coverage{{{identity}}} 0.8\n" in text
    assert f'laia_monitor_flight_date_class_share{{class="severe_delay",{identity},source="actual"}} 0.5\n' in text
    assert f'laia_monitor_flight_date_class_share{{class="severe_delay",{identity},source="predicted"}} 0.25\n' in text

    many = [dict(model_version="v1", config_sha256="config1", flight_date=f"2023-01-{number:02d}",
                 predicted_class=CLASSES[0], label=None, count=1) for number in range(1, 32)]
    many.append(dict(many[0], flight_date=None))
    bounded = flight_date_report(many, max_dates=30)[0]
    assert list(bounded["dates"])[:2] == ["2023-01-31", "2023-01-30"]
    assert list(bounded["dates"])[-1] == "__missing__" and len(bounded["dates"]) == 31
    assert bounded["omitted_dates"] == 1
    # Dates without labels show counts, never zero scores.
    assert bounded["dates"]["2023-01-31"]["status"] == "awaiting_labels"
    assert "laia_monitor_flight_date_macro_f1" not in exported([bounded])
    assert "laia_monitor_flight_date" not in exported(None)


def test_no_actual_severe_examples_is_undefined_not_zero_recall():
    rows = [prediction(i, "on_time") for i in range(5)]
    report = build_report(snapshot(rows), minimum_support=3, min_macro_f1=0,
                          minimum_severe_support=1, min_severe_recall=1)
    metrics = report["models"][0]["overall"]["metrics"]
    assert metrics["severe_recall"] is None
    assert metrics["class_supported"]["severe_delay"] is False
    assert not any(a["kind"] == "low_severe_recall" for a in report["alerts"])


def test_small_labeled_groups_are_visible_without_noisy_alerts():
    rows = [prediction(i, "severe_delay") for i in range(2)]
    report = build_report(snapshot(rows), minimum_support=3, minimum_severe_support=1)
    overall = report["models"][0]["overall"]
    assert overall["status"] == "insufficient_support"
    assert overall["metrics"]["severe_recall"] == 0
    assert report["alerts"] == []


def test_group_degradation_is_detected_while_overall_quality_stays_high():
    reference, current = [], []
    for i in range(309):
        label = CLASSES[i % 3]
        carrier, origin = ("AA", "JFK") if i < 9 else ("BB", "LHR")
        reference.append(prediction(i, label, label, carrier=carrier, origin=origin))
        predicted = CLASSES[(i + 1) % 3] if i < 9 else label
        current.append(prediction(i, label, predicted, carrier=carrier, origin=origin))
    report = build_report(snapshot(current), baseline=snapshot(reference), minimum_support=3,
                          min_macro_f1=.9, max_f1_drop=.1, minimum_severe_support=3)
    overall = report["models"][0]["overall"]["metrics"]
    assert overall["accuracy"] > .97
    assert not any(a["scope"] == "overall" for a in report["alerts"])
    assert any(a["kind"] == "performance_drop" and a["scope"] == "airline" and a["group"] == "AA"
               and a["baseline_value"] == 1 for a in report["alerts"])
    assert any(a["kind"] == "low_macro_f1" and a["scope"] == "origin" and a["group"] == "JFK"
               for a in report["alerts"])
    assert not any(a["scope"] == "airline" and a["group"] == "BB" for a in report["alerts"])


def test_severe_recall_alert_requires_enough_actual_severe_flights():
    report = build_report(snapshot([prediction(i, "severe_delay") for i in range(5)]),
                          minimum_support=3, minimum_severe_support=5)
    assert any(a["kind"] == "low_severe_recall" and a["scope"] == "overall"
               and a["value"] == 0 for a in report["alerts"])
    sparse = build_report(snapshot([prediction(i, "severe_delay") for i in range(4)]),
                          minimum_support=3, minimum_severe_support=5)
    assert not any(a["kind"] == "low_severe_recall" for a in sparse["alerts"])


def test_categorical_shift_can_alert_before_labels_arrive():
    reference = snapshot([prediction(i, carrier="AA") for i in range(30)])
    current = snapshot([prediction(i, carrier="BB") for i in range(30)])
    report = build_report(current, baseline=reference)
    drift = report["models"][0]["drift"]["fields"]
    assert drift["OP_UNIQUE_CARRIER"]["value"] == 1
    assert drift["OP_UNIQUE_CARRIER"]["new_to_baseline_count"] == 30
    assert drift["OP_UNIQUE_CARRIER"]["new_to_baseline_rate"] == 1
    assert drift["ORIGIN"]["new_to_baseline_count"] == 0
    assert drift["ORIGIN"]["value"] == 0
    assert report["models"][0]["overall"]["status"] == "awaiting_labels"
    assert [a["group"] for a in report["alerts"] if a["kind"] == "input_drift"] == ["OP_UNIQUE_CARRIER"]


def test_new_to_baseline_rate_uses_observed_categories_and_separates_missing_inputs():
    reference = snapshot([prediction(i) for i in range(30)])
    current = snapshot([prediction(i, carrier="ZZ" if i < 15 else "AA") for i in range(30)])
    for row in current["predictions"][-2:]:
        row["features"].pop("OP_UNIQUE_CARRIER")
    report = build_report(current, baseline=reference, minimum_support=3)
    carrier = report["models"][0]["drift"]["fields"]["OP_UNIQUE_CARRIER"]
    assert carrier["current_missing"] == 2
    assert carrier["current_n"] == 28
    assert carrier["new_to_baseline_count"] == 15
    assert carrier["new_to_baseline_rate"] == pytest.approx(15 / 28)


def test_prediction_distribution_shift_is_distinct_from_input_and_performance_drift():
    reference = snapshot([prediction(i) for i in range(30)])
    current = snapshot([prediction(i, predicted="severe_delay") for i in range(30)])
    report = build_report(current, baseline=reference)
    drift = report["models"][0]["prediction_drift"]
    assert drift["status"] == "evaluated" and drift["value"] == 1
    assert report["models"][0]["overall"]["status"] == "awaiting_labels"
    assert {a["kind"] for a in report["alerts"]} == {"prediction_drift"}


def test_fallbacks_count_towards_performance_but_are_excluded_from_drift():
    valid = prediction(0, "severe_delay", "severe_delay")
    fallback = dict(prediction(1, "severe_delay"), features={"OP_UNIQUE_CARRIER": "ZZ", "ORIGIN": "LAX"},
                    fallback=True)
    reference = snapshot([valid])
    report = build_report(snapshot([valid, fallback]), baseline=reference, minimum_support=1)
    model = report["models"][0]
    assert model["overall"]["metrics"]["accuracy"] == .5
    assert model["overall"]["fallback_ratio"] == .5
    assert model["drift"]["fields"]["DISTANCE"]["current_missing"] == 0
    assert model["drift"]["fields"]["OP_UNIQUE_CARRIER"]["current_n"] == 1
    assert model["drift"]["fields"]["ORIGIN"]["new_to_baseline_count"] == 0
    assert model["prediction_drift"]["current_n"] == 1
    assert model["prediction_drift"]["value"] == 0


@pytest.mark.parametrize("distance", [0, 200])
def test_numeric_shift_detects_either_direction_from_constant_baseline(distance):
    reference = snapshot([prediction(i, distance=100) for i in range(30)])
    current = snapshot([prediction(i, distance=distance) for i in range(30)])
    report = build_report(current, baseline=reference)
    drift = report["models"][0]["drift"]["fields"]["DISTANCE"]
    assert drift["method"] == "ks_distance"
    assert drift["value"] == 1
    assert any(a["kind"] == "input_drift" and a["group"] == "DISTANCE" for a in report["alerts"])


def test_identical_distributions_do_not_alert_and_inputs_are_not_mutated():
    reference = snapshot([prediction(i, distance=i, carrier="AA" if i % 2 else "BB")
                          for i in range(30)])
    original = deepcopy(reference)
    report = build_report(reference, baseline=reference)
    assert report["alerts"] == []
    assert all(x["value"] == 0 for x in report["models"][0]["drift"]["fields"].values())
    assert reference == original


def test_versions_and_configs_are_kept_separate_and_not_cross_compared():
    rows = [prediction(i, "severe_delay", model="v1" if i < 3 else "v2") for i in range(6)]
    report = build_report(snapshot(rows), minimum_support=3)
    assert [(m["model_version"], m["overall"]["n"]) for m in report["models"]] == [("v1", 3), ("v2", 3)]
    assert all(a["model_version"] in {"v1", "v2"} for a in report["alerts"])
    reference = snapshot([prediction(i, "severe_delay", "severe_delay", config="older") for i in range(30)])
    current = snapshot([prediction(i, "severe_delay", carrier="BB") for i in range(30)])
    unmatched = build_report(current, baseline=reference)
    assert unmatched["models"][0]["baseline_status"] == "no_matching_baseline"
    assert unmatched["models"][0]["drift"]["status"] == "no_matching_baseline"
    assert not any(a["kind"] in {"performance_drop", "input_drift"} for a in unmatched["alerts"])


def test_missing_drift_fields_are_visible_and_small_baseline_suppresses_comparison():
    reference = snapshot([prediction(0)])
    current = snapshot([prediction(i) for i in range(3)])
    for row in current["predictions"]:
        row["features"].pop("DISTANCE")
    report = build_report(current, baseline=reference, minimum_support=3)
    distance = report["models"][0]["drift"]["fields"]["DISTANCE"]
    assert distance["status"] == "insufficient_support"
    assert distance["current_missing"] == 3
    assert report["alerts"] == []


@pytest.mark.parametrize("kwargs", [
    {"minimum_support": 0}, {"minimum_support": True}, {"minimum_support": 2.5},
    {"minimum_severe_support": -1}, {"minimum_service_support": 0}, {"minimum_service_support": -5},
    {"max_error_rate": -1}, {"max_error_rate": 1.1},
    {"max_client_error_rate": -1}, {"max_client_error_rate": float("inf")},
    {"max_latency_ms": float("nan")}, {"max_latency_ms": -1},
    {"min_macro_f1": float("inf")}, {"min_severe_recall": True},
    {"max_f1_drop": 2}, {"drift_threshold": -.1},
    {"expected_label_delay_seconds": -1}, {"expected_label_delay_seconds": float("nan")},
    {"expected_label_delay_seconds": True}, {"min_mature_label_coverage": 1.1},
    {"min_mature_label_coverage": -.1}, {"max_latency_ms": 10 ** 1000},
])
def test_invalid_policy_values_are_rejected(kwargs):
    with pytest.raises(ValueError):
        build_report(snapshot(), **kwargs)


@pytest.mark.parametrize("mutation", ["label", "prediction", "latency", "duplicates", "numeric"])
def test_invalid_snapshots_are_rejected_instead_of_producing_false_metrics(mutation):
    source = snapshot([prediction(0)])
    if mutation == "label":
        source["predictions"][0]["label"] = "invalid"
    elif mutation == "prediction":
        source["predictions"][0]["predicted_class"] = "invalid"
    elif mutation == "latency":
        source["requests"][0]["latency_ms"] = float("nan")
    elif mutation == "duplicates":
        source["predictions"].append(deepcopy(source["predictions"][0]))
    else:
        source["predictions"][0]["features"]["DISTANCE"] = float("inf")
    with pytest.raises(ValueError):
        build_report(source)
