"""Pure, bounded-window monitoring calculations, with no training or I/O.

Snapshots come from MonitoringStore: labels not yet available at the snapshot's
as-of time are already hidden. Model metrics and comparisons always retain both
the model version and feature-config identity. Threshold defaults are examples
for exercising the local monitoring loop, not calibrated production policies.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime
import math

from laia_flights.monitoring.store import utc_timestamp


CLASSES = ("on_time", "moderate_delay", "severe_delay")
CATEGORICAL_FIELDS = ("OP_UNIQUE_CARRIER", "ORIGIN", "DEST")
NUMERIC_FIELDS = ("DISTANCE", "CRS_ELAPSED_TIME", "CRS_DEP_TIME")
LABEL_GRACE_SECONDS = 86400
MAX_FLIGHT_DATES = 31
MISSING_GROUP = "__missing__"


def _number(value, name, *, minimum=0, maximum=None):
    try:
        finite = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"{name} must be a finite number")
    if value < minimum or (maximum is not None and value > maximum):
        raise ValueError(f"{name} is outside its permitted range")
    return value


def _positive_integer(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _snapshot(value, as_of=None):
    """Validate snapshots rather than silently corrupt metrics on bad records."""
    if not isinstance(value, dict):
        raise ValueError("Expected a monitoring snapshot")
    for key in ("requests", "predictions"):
        if not isinstance(value.get(key), list):
            raise ValueError(f"Snapshot {key} must be a list")
    request_ids, prediction_ids = set(), set()
    for row in value["requests"]:
        if not isinstance(row, dict):
            raise ValueError("Expected request objects")
        identifier = row.get("request_id")
        if not isinstance(identifier, str) or not identifier or identifier in request_ids:
            raise ValueError("Request IDs must be unique nonempty strings")
        request_ids.add(identifier)
        code = row.get("status_code")
        if type(code) is not int or not 100 <= code <= 599:
            raise ValueError("Invalid request status code")
        _number(row.get("latency_ms"), "latency_ms")
    visible_predictions = []
    for row in value["predictions"]:
        if not isinstance(row, dict) or not isinstance(row.get("features"), dict):
            raise ValueError("Expected prediction objects with features")
        identifier = row.get("prediction_id")
        if not isinstance(identifier, str) or not identifier or identifier in prediction_ids:
            raise ValueError("Prediction IDs must be unique nonempty strings")
        prediction_ids.add(identifier)
        for key in ("model_version", "config_sha256"):
            if not isinstance(row.get(key), str) or not row[key]:
                raise ValueError(f"Predictions require {key}")
        if row.get("predicted_class") not in CLASSES:
            raise ValueError("Unknown predicted class")
        if row.get("label") is not None and row["label"] not in CLASSES:
            raise ValueError("Unknown true class")
        for field in NUMERIC_FIELDS:
            if field in row["features"]:
                _number(row["features"][field], field)
        for field in CATEGORICAL_FIELDS:
            if field in row["features"] and not isinstance(row["features"][field], str):
                raise ValueError(f"{field} must be a string")
        if as_of is not None:
            observed = utc_timestamp(row.get("occurred_at"))
            if observed > as_of:
                raise ValueError("Prediction time must not be later than as_of")
            if row.get("label") is not None:
                available = utc_timestamp(row.get("label_available_at"))
                if available < observed:
                    raise ValueError("Label availability must not precede prediction time")
                if available > as_of:
                    # Store snapshots already enforce this rule. Retain it here
                    # too, so direct callers cannot leak not-yet-released labels.
                    row = dict(row, label=None, label_available_at=None)
        visible_predictions.append(row)
    return dict(value, predictions=visible_predictions)


def percentile(values, fraction):
    """Nearest-rank percentile, so small samples have a documented convention."""
    return values[math.ceil(len(values) * fraction) - 1] if values else None


def _service(requests, minimum_support):
    count = len(requests)
    client = sum(400 <= row["status_code"] < 500 for row in requests)
    server = sum(500 <= row["status_code"] < 600 for row in requests)
    latency = sorted(row["latency_ms"] for row in requests)
    return {
        "status": "no_requests" if not count else (
            "insufficient_support" if count < minimum_support else "evaluated"),
        "request_count": count,
        "success_count": sum(200 <= row["status_code"] < 400 for row in requests),
        "client_error_count": client,
        "server_error_count": server,
        "client_error_rate": client / count if count else None,
        "server_error_rate": server / count if count else None,
        "p50_latency_ms": percentile(latency, .5),
        "p95_latency_ms": percentile(latency, .95),
    }


def _performance(rows, minimum_support, as_of=None, expected_label_delay_seconds=LABEL_GRACE_SECONDS):
    labeled = [row for row in rows if row.get("label") is not None]
    count = len(labeled)
    result = {"status": "awaiting_labels" if not count else (
        "insufficient_support" if count < minimum_support else "evaluated"),
        "prediction_count": len(rows), "n": count,
        "pending_count": len(rows) - count,
        "fallback_ratio": sum(bool(row.get("fallback")) for row in rows) / len(rows) if rows else None,
        "label_coverage": count / len(rows) if rows else None,
        "predicted_class_distribution": {
            name: sum(row["predicted_class"] == name for row in rows) / len(rows)
            for name in CLASSES} if rows else None,
        "actual_class_distribution": {
            name: sum(row["label"] == name for row in labeled) / count
            for name in CLASSES} if count else None,
        "metrics": None,
        "maturity_status": "not_configured", "mature_count": None,
        "mature_labeled_count": None, "mature_label_coverage": None}
    if as_of is not None:
        cutoff = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
        mature = [row for row in rows if (cutoff - datetime.fromisoformat(
            utc_timestamp(row["occurred_at"]).replace("Z", "+00:00"))).total_seconds()
            >= expected_label_delay_seconds]
        mature_labeled = sum(row.get("label") is not None for row in mature)
        result.update(maturity_status="awaiting_maturity" if not mature else (
            "insufficient_support" if len(mature) < minimum_support else "evaluated"),
            mature_count=len(mature), mature_labeled_count=mature_labeled,
            mature_label_coverage=mature_labeled / len(mature) if mature else None)
    if not count:
        return result
    matrix = [[0 for _ in CLASSES] for _ in CLASSES]
    for row in labeled:
        matrix[CLASSES.index(row["label"])][CLASSES.index(row["predicted_class"])] += 1
    result["metrics"] = _matrix_metrics(matrix)
    return result


def _matrix_metrics(matrix):
    """Fixed three-class metrics from a nonempty confusion matrix (rows actual, columns predicted)."""
    support = [sum(values) for values in matrix]
    f1s = []
    for i in range(len(CLASSES)):
        true_positive = matrix[i][i]
        denominator = support[i] + sum(values[i] for values in matrix)
        f1s.append(2 * true_positive / denominator if denominator else 0.0)
    return {
        "class_order": list(CLASSES),
        "support": dict(zip(CLASSES, support)),
        "class_supported": {name: n > 0 for name, n in zip(CLASSES, support)},
        "confusion_matrix": matrix,
        "accuracy": sum(matrix[i][i] for i in range(len(CLASSES))) / sum(support),
        # Macro-F1 always averages the fixed three assignment classes. A missing
        # class has F1=0; class_supported prevents hiding this support limitation.
        "macro_f1": sum(f1s) / len(CLASSES),
        "severe_recall": matrix[2][2] / support[2] if support[2] else None,
    }


def flight_date_report(counts, *, minimum_support=30, max_dates=MAX_FLIGHT_DATES):
    """Performance per flight date (FL_DATE) from grouped store counts.

    Display only: dates never raise alerts, so one bad day cannot multiply notifications.
    Only the most recent dates are kept to bound metric series; rows without a date
    (fallback predictions) stay visible as an explicit missing group.
    """
    models = defaultdict(dict)
    for row in counts:
        group = models[(row["model_version"], row["config_sha256"])].setdefault(
            row["flight_date"] or MISSING_GROUP, {"total": 0, "matrix": [[0] * len(CLASSES) for _ in CLASSES]})
        group["total"] += row["count"]
        if row["label"] is not None:
            group["matrix"][CLASSES.index(row["label"])][CLASSES.index(row["predicted_class"])] += row["count"]
    result = []
    for (model, config), dates in sorted(models.items()):
        kept = sorted((name for name in dates if name != MISSING_GROUP), reverse=True)[:max_dates]
        kept += [MISSING_GROUP] if MISSING_GROUP in dates else []
        entries = {}
        for name in kept:
            total, matrix = dates[name]["total"], dates[name]["matrix"]
            labeled = sum(map(sum, matrix))
            entries[name] = {
                "status": "awaiting_labels" if not labeled else (
                    "insufficient_support" if labeled < minimum_support else "evaluated"),
                "prediction_count": total, "n": labeled, "label_coverage": labeled / total,
                "metrics": _matrix_metrics(matrix) if labeled else None}
        result.append({"model_version": model, "config_sha256": config, "dates": entries,
                       "omitted_dates": len(dates) - len(kept)})
    return result


def _total_variation(current, reference):
    left, right = Counter(current), Counter(reference)
    return .5 * sum(abs(left[key] / len(current) - right[key] / len(reference))
                    for key in left.keys() | right.keys())


def _ks_distance(current, reference):
    """Empirical two-sample CDF distance, without a significance/p-value claim."""
    left, right = sorted(current), sorted(reference)
    return max(abs(bisect_right(left, x) / len(left) - bisect_right(right, x) / len(right))
               for x in set(left) | set(right))


def _drift(current, reference, minimum_support):
    if reference is None:
        return {"status": "no_matching_baseline", "fields": {}}
    fields = {}
    for field in (*CATEGORICAL_FIELDS, *NUMERIC_FIELDS):
        left = [row["features"][field] for row in current if field in row["features"]]
        right = [row["features"][field] for row in reference if field in row["features"]]
        ready = len(left) >= minimum_support and len(right) >= minimum_support
        method = "total_variation" if field in CATEGORICAL_FIELDS else "ks_distance"
        statistic = (_total_variation(left, right) if method == "total_variation" else
                     _ks_distance(left, right)) if ready else None
        fields[field] = {"status": "evaluated" if ready else "insufficient_support",
                         "method": method, "value": statistic,
                         "current_n": len(left), "baseline_n": len(right),
                         "current_missing": len(current) - len(left),
                         "baseline_missing": len(reference) - len(right)}
        if field in CATEGORICAL_FIELDS:
            reference_values = set(right)
            new_count = sum(value not in reference_values for value in left)
            fields[field].update(new_to_baseline_count=new_count,
                                 new_to_baseline_rate=new_count / len(left) if left else None)
    return {"status": "evaluated" if any(
        row["status"] == "evaluated" for row in fields.values()) else "insufficient_support",
        "fields": fields}


def _prediction_drift(current, reference, minimum_support):
    if reference is None:
        return {"status": "no_matching_baseline", "method": "total_variation",
                "value": None, "current_n": len(current), "baseline_n": 0}
    ready = len(current) >= minimum_support and len(reference) >= minimum_support
    return {"status": "evaluated" if ready else "insufficient_support",
            "method": "total_variation", "current_n": len(current), "baseline_n": len(reference),
            "value": _total_variation([row["predicted_class"] for row in current],
                                      [row["predicted_class"] for row in reference]) if ready else None}


def _versions(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["model_version"], row["config_sha256"])].append(row)
    return grouped


def _groups(rows, field):
    grouped = defaultdict(list)
    for row in rows:
        # Missing subgroup keys remain an explicit diagnostic group.
        grouped[row["features"].get(field, "__missing__")].append(row)
    return grouped


def _alert(kind, scope, metric, value, threshold, *, model_version=None,
           config_sha256=None, group=None, baseline_value=None):
    return {"kind": kind, "scope": scope, "group": group,
            "model_version": model_version, "config_sha256": config_sha256,
            "metric": metric, "value": value, "threshold": threshold,
            "baseline_value": baseline_value}


def _performance_alerts(current, reference, scope, group, model, config, thresholds):
    alerts = []
    identity = dict(model_version=model, config_sha256=config, group=group)
    # Label SLA checks use all mature predictions as the denominator, including
    # rows that have no label yet. Gating these on labeled support would hide an
    # entirely broken label feed forever.
    if (current["maturity_status"] == "evaluated" and
            current["mature_label_coverage"] < thresholds["min_mature_label_coverage"]):
        alerts.append(_alert("label_coverage", scope, "mature_label_coverage",
                             current["mature_label_coverage"],
                             thresholds["min_mature_label_coverage"], **identity))
    if current["status"] != "evaluated":
        return alerts
    metrics = current["metrics"]
    if metrics["macro_f1"] < thresholds["min_macro_f1"]:
        alerts.append(_alert("low_macro_f1", scope, "macro_f1", metrics["macro_f1"],
                             thresholds["min_macro_f1"], **identity))
    if (metrics["support"]["severe_delay"] >= thresholds["minimum_severe_support"] and
            metrics["severe_recall"] < thresholds["min_severe_recall"]):
        alerts.append(_alert("low_severe_recall", scope, "severe_recall",
                             metrics["severe_recall"], thresholds["min_severe_recall"], **identity))
    if reference is not None and reference["status"] == "evaluated":
        old = reference["metrics"]["macro_f1"]
        drop = old - metrics["macro_f1"]
        if drop > thresholds["max_f1_drop"]:
            alerts.append(_alert("performance_drop", scope, "macro_f1_drop", drop,
                                 thresholds["max_f1_drop"], baseline_value=old, **identity))
    return alerts


def build_report(snapshot, *, baseline=None, minimum_support=30, minimum_severe_support=5, minimum_service_support=5,
                 max_error_rate=.05, max_client_error_rate=.1, max_latency_ms=1000.0, min_macro_f1=.3,
                 min_severe_recall=.2, max_f1_drop=.1, drift_threshold=.2, as_of=None,
                 expected_label_delay_seconds=LABEL_GRACE_SECONDS, min_mature_label_coverage=.8,
                 validated=False):
    """Calculate windowed service, model, subgroup and drift metrics."""
    _positive_integer(minimum_support, "minimum_support")
    _positive_integer(minimum_severe_support, "minimum_severe_support")
    _positive_integer(minimum_service_support, "minimum_service_support")
    thresholds = dict(minimum_support=minimum_support,
                      minimum_severe_support=minimum_severe_support,
                      minimum_service_support=minimum_service_support,
                      max_error_rate=max_error_rate, max_client_error_rate=max_client_error_rate,
                      max_latency_ms=max_latency_ms,
                      min_macro_f1=min_macro_f1, min_severe_recall=min_severe_recall,
                      max_f1_drop=max_f1_drop, drift_threshold=drift_threshold,
                      expected_label_delay_seconds=expected_label_delay_seconds,
                      min_mature_label_coverage=min_mature_label_coverage)
    for key in ("max_error_rate", "max_client_error_rate", "min_macro_f1", "min_severe_recall", "max_f1_drop",
                "drift_threshold", "min_mature_label_coverage"):
        _number(thresholds[key], key, maximum=1)
    _number(max_latency_ms, "max_latency_ms")
    _number(expected_label_delay_seconds, "expected_label_delay_seconds")
    as_of = utc_timestamp(as_of) if as_of is not None else None
    if not validated:
        snapshot = _snapshot(snapshot, as_of)
        baseline = _snapshot(baseline, as_of) if baseline is not None else None
    service = _service(snapshot["requests"], minimum_service_support)
    report = {"schema_version": 1, "thresholds": thresholds,
              "threshold_policy": "illustrative_local_defaults_not_production_calibrated",
              "as_of": as_of, "service": service,
              "prediction_count": len(snapshot["predictions"]),
              "models": [], "alerts": []}
    if service["status"] == "evaluated":
        for metric, limit, kind in (("server_error_rate", max_error_rate, "service_error_rate"),
                                    ("client_error_rate", max_client_error_rate, "client_error_rate"),
                                    ("p95_latency_ms", max_latency_ms, "p95_latency")):
            if service[metric] > limit:
                report["alerts"].append(_alert(kind, "service", metric, service[metric], limit))
    reference_versions = _versions(baseline["predictions"]) if baseline is not None else {}
    for (model, config), rows in sorted(_versions(snapshot["predictions"]).items()):
        reference_rows = reference_versions.get((model, config))
        overall = _performance(rows, minimum_support, as_of, expected_label_delay_seconds)
        reference_overall = (_performance(reference_rows, minimum_support, as_of, expected_label_delay_seconds)
                             if reference_rows is not None else None)
        model_rows = [row for row in rows if not row.get("fallback")]
        model_reference = ([row for row in reference_rows if not row.get("fallback")]
                           if reference_rows is not None else None)
        drift = _drift(model_rows, model_reference, minimum_support)
        prediction_drift = _prediction_drift(model_rows, model_reference, minimum_support)
        item = {"model_version": model, "config_sha256": config,
                "prediction_count": len(rows), "overall": overall,
                "baseline_status": "matched" if reference_rows is not None else "no_matching_baseline",
                "baseline_overall": reference_overall,
                "subgroups": {}, "drift": drift, "prediction_drift": prediction_drift}
        report["alerts"].extend(_performance_alerts(overall, reference_overall,
                                "overall", None, model, config, thresholds))
        for scope, field in (("airline", "OP_UNIQUE_CARRIER"), ("origin", "ORIGIN")):
            old_groups = _groups(reference_rows, field) if reference_rows is not None else {}
            item["subgroups"][scope] = {}
            for group, values in sorted(_groups(rows, field).items()):
                performance = _performance(values, minimum_support, as_of, expected_label_delay_seconds)
                previous = (_performance(old_groups[group], minimum_support, as_of, expected_label_delay_seconds)
                            if group in old_groups else None)
                performance["baseline_metrics"] = previous["metrics"] if previous is not None else None
                item["subgroups"][scope][group] = performance
                report["alerts"].extend(_performance_alerts(performance, previous,
                                        scope, group, model, config, thresholds))
        for field, values in drift["fields"].items():
            if values["status"] == "evaluated" and values["value"] > drift_threshold:
                report["alerts"].append(_alert("input_drift", "input", values["method"],
                    values["value"], drift_threshold, model_version=model,
                    config_sha256=config, group=field))
        if prediction_drift["status"] == "evaluated" and prediction_drift["value"] > drift_threshold:
            report["alerts"].append(_alert("prediction_drift", "prediction", "total_variation",
                prediction_drift["value"], drift_threshold, model_version=model, config_sha256=config))
        report["models"].append(item)
    return report
