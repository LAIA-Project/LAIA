"""Configuration-driven validation and deterministic pre-departure features.

API JSON is strict. CSV text conversion is a separate, explicit ingestion step.
No learned statistics or category vocabularies are fitted here.
"""
import calendar
from copy import deepcopy
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs/flight_features.json"
FROZEN_PROFILE = "categorical_robust"
# Availability is a safety boundary, separate from configurable feature selection.
# A profile cannot make a retrospective outcome or unverified tail assignment
# legal merely by changing its metadata in the JSON file.
LEGAL_INPUTS = {"FL_DATE", "OP_UNIQUE_CARRIER", "ORIGIN", "DEST", "CRS_DEP_TIME",
                "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE",
                "HISTORY_P_ON_TIME", "HISTORY_P_MODERATE_DELAY", "HISTORY_P_SEVERE_DELAY"}
DATE_PARTS = {"year", "month", "day", "weekday", "month_name", "weekday_name", "ordinal_day"}
TIME_PARTS = {"hour", "minute", "minutes_since_midnight"}


class InputError(ValueError):
    """Carry row/field diagnostics without exposing request data in the response."""
    def __init__(self, errors):
        self.errors = errors
        super().__init__("Invalid flight inputs")


def fingerprint(config):
    """Hash canonical JSON so dictionary ordering does not change model identity."""
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":"))
                          .encode()).hexdigest()


def load_config(path=DEFAULT_CONFIG):
    """Load and validate the shared training/serving contract before using it."""
    config = json.loads(Path(path).read_text())
    validate_config(config)
    return config


def validate_config(config):
    """Reject ambiguous schemas, illegal sources and invalid split definitions.

    Validate every profile, not just the active one: switching profiles must not
    activate a latent leakage path or conflicting output feature names.
    """
    if config.get("version") != 1:
        raise ValueError("Unsupported feature configuration version")
    if config.get("extra_fields") not in {"ignore", "reject"}:
        raise ValueError("extra_fields must be ignore or reject")
    if type(config.get("max_batch_size")) is not int or config["max_batch_size"] < 1:
        raise ValueError("max_batch_size must be a positive integer")
    if type(config.get("max_request_bytes")) is not int or config["max_request_bytes"] < 1:
        raise ValueError("max_request_bytes must be a positive integer")
    if config.get("classes") != ["on_time", "moderate_delay", "severe_delay"]:
        raise ValueError("Class order must match the flight severity contract")
    for name, spec in config["fields"].items():
        if spec["type"] not in {"date", "hhmm", "number", "string"}:
            raise ValueError(f"Unsupported input type: {name}")
    seen = set()
    for name, spec in config["fields"].items():
        for alias in [name, *spec.get("aliases", [])]:
            if alias in seen:
                raise ValueError(f"Duplicate field alias: {alias}")
            seen.add(alias)
    if config["active_profile"] not in config["profiles"]:
        raise ValueError("Unknown active profile")
    for profile in config["profiles"].values():
        if not profile:
            raise ValueError("A feature profile cannot be empty")
        outputs = set()
        for feature in profile:
            source, part = feature["source"], feature["extract"]
            if source not in LEGAL_INPUTS:
                raise ValueError(f"Input not cleared for pre-departure modeling: {source}")
            spec = config["fields"][source]
            if spec["availability"] != "before_scheduled_departure":
                raise ValueError(f"Availability not established: {source}")
            if part != "identity" and not (
                spec["type"] == "date" and part in DATE_PARTS or
                spec["type"] == "hhmm" and part in TIME_PARTS
            ):
                raise ValueError(f"Invalid extractor {part} for {source}")
            if part == "identity" and spec["type"] in {"date", "hhmm"}:
                raise ValueError("Dates/HHMM require an explicit extractor")
            encoding = feature["encoding"]
            if encoding not in {"numeric", "categorical", "cyclic"}:
                raise ValueError(f"Unknown encoding: {encoding}")
            if encoding in {"numeric", "cyclic"} and (part.endswith("_name") or spec["type"] == "string"):
                raise ValueError("Text features require categorical encoding")
            if encoding == "cyclic":
                period = feature.get("period")
                if period != "days_in_month" and (type(period) not in {int, float} or period <= 0):
                    raise ValueError("Cyclic period must be positive")
            names = ([feature["name"] + "_sin", feature["name"] + "_cos"]
                     if encoding == "cyclic" else [feature["name"]])
            if outputs.intersection(names):
                raise ValueError("Duplicate output feature name")
            outputs.update(names)
    validate_splits(config["splits"])


def validate_splits(splits):
    """Require ordered, nonoverlapping [start, end) train/validation/test windows."""
    if set(splits) != {"train", "validation", "test"}:
        raise ValueError("Exactly train, validation and test windows are required")
    windows = [(name, date.fromisoformat(splits[name]["start"]),
                date.fromisoformat(splits[name]["end"]))
               for name in ("train", "validation", "test")]
    for _, start, end in windows:
        if start >= end:
            raise ValueError("Split windows use start-inclusive, end-exclusive bounds")
    for left, right in zip(windows, windows[1:]):
        if left[2] > right[1]:
            raise ValueError("Train, validation and test windows must be ordered and disjoint")


def split_for_date(value, config):
    """Assign a flight to one configured period without random reassignment."""
    day = date.fromisoformat(value)
    for name, bounds in config["splits"].items():
        if date.fromisoformat(bounds["start"]) <= day < date.fromisoformat(bounds["end"]):
            return name
    raise ValueError("Flight date outside configured development periods")


def with_profile(config, profile):
    """Create an independent experiment configuration; leave the original intact."""
    result = deepcopy(config)
    result["active_profile"] = profile
    validate_config(result)
    return result


def input_fields(config):
    """Derive required raw inputs from feature sources, not from downloaded columns."""
    return sorted({f["source"] for f in config["profiles"][config["active_profile"]]})


def parse_value(value, spec):
    """Validate one raw value strictly; CSV conversion belongs to ingestion.

    Python booleans are numeric subclasses, so exact type checks intentionally
    exclude them. HHMM is a local clock encoding, not decimal hours or UTC.
    """
    kind = spec["type"]
    if kind in {"number", "hhmm"}:
        try:
            finite = type(value) in {int, float} and math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError("expected a finite JSON number (numeric strings and booleans rejected)")
        if kind == "number":
            if "minimum" in spec and value < spec["minimum"]:
                raise ValueError(f"must be >= {spec['minimum']}")
            if "maximum" in spec and value > spec["maximum"]:
                raise ValueError(f"must be <= {spec['maximum']}")
            return value
        if int(value) != value or not 0 <= value <= 2359 or int(value) % 100 >= 60:
            raise ValueError("expected integral local HHMM from 0000 to 2359; 2400 is rejected")
        return int(value)
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("expected a nonempty string without surrounding whitespace")
    if kind == "date":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("expected YYYY-MM-DD")
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("invalid calendar date") from exc
    elif "pattern" in spec and not re.fullmatch(spec["pattern"], value):
        raise ValueError(f"must match {spec['pattern']}")
    return value


def normalize_record(record, config, row=0):
    """Resolve exactly one alias per required field and discard unused inputs.

    Full BTS rows can contain labels and diagnostics. Even when extra fields
    are accepted, only sources required by the active profile enter the result.
    """
    if not isinstance(record, dict):
        raise InputError([{"row": row, "field": None, "message": "expected a flight object"}])
    fields = input_fields(config)
    accepted = {alias for name in fields
                for alias in [name, *config["fields"][name].get("aliases", [])]}
    result, errors = {}, []
    if config["extra_fields"] == "reject":
        for name in record.keys() - accepted:
            errors.append({"row": row, "field": name, "message": "unexpected field"})
    for name in fields:
        spec = config["fields"][name]
        present = [alias for alias in [name, *spec.get("aliases", [])] if alias in record]
        if len(present) != 1:
            message = "required field missing" if not present else "multiple aliases for the same field"
            errors.append({"row": row, "field": name, "message": message})
            continue
        try:
            result[name] = parse_value(record[present[0]], spec)
        except ValueError as exc:
            errors.append({"row": row, "field": name, "message": str(exc)})
    if errors:
        raise InputError(errors)
    return result


def validate_batch(instances, config):
    """Validate atomically while preserving input positions in error diagnostics."""
    if not isinstance(instances, list) or not 1 <= len(instances) <= config["max_batch_size"]:
        raise InputError([{"row": None, "field": "instances", "message":
                           f"expected an array of 1–{config['max_batch_size']} flight objects"}])
    normalized, errors = [], []
    for i, row in enumerate(instances):
        try:
            normalized.append(normalize_record(row, config, i))
        except InputError as exc:
            errors.extend(exc.errors)
    if errors:
        raise InputError(errors)
    return normalized


def feature_rows(instances, config):
    """Produce deterministic model features from validated raw flight records.

    No vocabulary, imputer or scaler is fitted here. The same extraction runs
    offline and in the API, independently of the composition of each batch.
    """
    rows = validate_batch(instances, config)
    output = []
    for row in rows:
        values = {}
        for feature in config["profiles"][config["active_profile"]]:
            raw = row[feature["source"]]
            part = feature["extract"]
            if part in DATE_PARTS:
                day = date.fromisoformat(raw)
                value = {"year": day.year, "month": day.month, "day": day.day,
                         "weekday": day.isoweekday(),
                         "ordinal_day": (day - date(2022, 1, 1)).days,
                         "month_name": calendar.month_name[day.month],
                         "weekday_name": calendar.day_name[day.weekday()]}[part]
            elif part in TIME_PARTS:
                # Integer HHMM must be decomposed before arithmetic: 0930 means
                # 9*60+30 minutes, not 9.30 hours. No timezone conversion occurs.
                hour, minute = divmod(raw, 100)
                value = {"hour": hour, "minute": minute,
                         "minutes_since_midnight": hour * 60 + minute}[part]
            else:
                value = raw
            if feature["encoding"] == "cyclic":
                # Two coordinates keep neighboring clock/calendar values close
                # across a cycle boundary. One-based components use an offset;
                # day-of-month uses the actual month length, including leap years.
                period = feature["period"]
                if period == "days_in_month":
                    day = date.fromisoformat(row[feature["source"]])
                    period = calendar.monthrange(day.year, day.month)[1]
                angle = 2 * math.pi * (value - feature.get("offset", 0)) / period
                values[feature["name"] + "_sin"] = math.sin(angle)
                values[feature["name"] + "_cos"] = math.cos(angle)
            elif feature["encoding"] == "categorical":
                values[feature["name"]] = str(value)
            else:
                values[feature["name"]] = value
        output.append(values)
    return output


def extract_rows(records, config):
    """Use the serving extractor in bounded batches, retaining record order."""
    result = []
    size = config["max_batch_size"]
    for start in range(0, len(records), size):
        result.extend(feature_rows(records[start:start + size], config))
    return result
