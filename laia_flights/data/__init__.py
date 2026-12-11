"""Explicit CSV conversion, completed-flight labels and disjoint data views."""
import csv
from datetime import date
import math
from pathlib import Path
import random
import zipfile

from laia_flights.features import InputError, input_fields, normalize_record, split_for_date


def canonical_row(row, config):
    """Resolve known BTS aliases, retaining all other fields for audit."""
    result = dict(row)
    for name, spec in config["fields"].items():
        present = [key for key in [name, *spec.get("aliases", [])] if key in row]
        if len(present) > 1:
            raise ValueError(f"Conflicting aliases for {name}")
        if present:
            result[name] = row[present[0]]
            for alias in spec.get("aliases", []):
                result.pop(alias, None)
    return result


def csv_record(row, config):
    """CSV is text; convert only explicitly numeric configured input fields.

    JSON/API deliberately does not perform these conversions. YYYY-MM-DD is
    mandatory in both paths; ambiguous date formats are never guessed.
    """
    canonical = canonical_row(row, config)
    selected = {}
    for name in input_fields(config):
        if name not in canonical:
            continue
        value = canonical[name]
        if config["fields"][name]["type"] in {"number", "hhmm"} and isinstance(value, str):
            try:
                value = float(value)
            except ValueError:
                pass  # shared validator returns the field-specific error
        selected[name] = value
    return normalize_record(selected, config)


def severity(row):
    """Return (label, exclusive exclusion reason); never impute outcomes."""
    # Ordered early returns make exclusion counts mutually exclusive. A row with
    # both flags set is counted as cancelled, rather than being counted twice.
    for field in ("CANCELLED", "DIVERTED"):
        try:
            value = float(row[field])
        except (KeyError, TypeError, ValueError):
            return None, "invalid_" + field.lower()
        if not math.isfinite(value) or value not in {0, 1}:
            return None, "invalid_" + field.lower()
        if value == 1:
            return None, field.lower()
    try:
        delay = float(row["ARR_DELAY"])
    except (KeyError, TypeError, ValueError):
        return None, "invalid_arr_delay"
    if not math.isfinite(delay):
        return None, "invalid_arr_delay"
    # Keep signed/fractional minutes: early arrivals are on-time, and rounding
    # would move observations incorrectly across the 15/60-minute boundaries.
    return ("on_time" if delay < 15 else "moderate_delay" if delay < 60 else "severe_delay"), None


def iter_csv(paths):
    """Stream plain CSV or official ZIP CSV members without extracting."""
    import io
    for path in sorted(map(Path, paths)):
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                members = [n for n in archive.namelist() if n.lower().endswith('.csv')]
                if len(members) != 1:
                    raise ValueError(f"Expected exactly one CSV in {path.name}")
                with archive.open(members[0]) as stream:
                    # Decode and iterate inside the context so neither the ZIP
                    # member nor its parent archive closes before rows are read.
                    yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
        else:
            with path.open(newline='', encoding="utf-8-sig") as stream:
                yield from csv.DictReader(stream)


def development_sample(paths, config, max_per_split=10000, seed=42, *,
                       included_splits=("train", "validation"), audit_fields=False, reject_test_rows=False,
                       retain_flight_identity=False):
    """Reservoir sample train/validation separately; never inspect test outcomes.

    Sample preserves prevalence in expectation (no class balancing). Invalid
    predictors are counted separately from population eligibility exclusions.
    An explicit train-only view skips validation before inspecting its outcomes.
    Optional field-audit counters overlap; they are not population exclusions.
    Opt-in canonical flight identities are audit metadata, never predictors.
    """
    if type(max_per_split) is not int or max_per_split < 1:
        raise ValueError("max_per_split must be positive")
    if type(retain_flight_identity) is not bool:
        raise ValueError("retain_flight_identity must be a boolean")
    if (not included_splits or len(set(included_splits)) != len(included_splits)
            or not set(included_splits) <= {"train", "validation"}):
        raise ValueError("included_splits must be a nonempty unique train/validation subset")
    from collections import Counter
    samples = {name: [] for name in ("train", "validation") if name in included_splits}
    counts, seen = Counter(), Counter()
    rng = {name: random.Random(seed + i) for i, name in enumerate(("train", "validation"))
           if name in samples}
    for raw in iter_csv(paths):
        counts["raw"] += 1
        row = canonical_row(raw, config)
        try:
            raw_date = row["FL_DATE"]
            if date.fromisoformat(raw_date).isoformat() != raw_date:
                raise ValueError("Noncanonical date")
            split = split_for_date(raw_date, config)
        except (KeyError, TypeError, ValueError):
            counts["invalid_or_out_of_scope_date"] += 1
            continue
        if split == "test":
            if reject_test_rows:
                raise ValueError("Local development inputs must exclude Q4 archives")
            # Protect final-test outcomes before eligibility/label construction.
            # Only its date and presence contribute to development bookkeeping.
            counts["protected_test_rows"] += 1
            continue
        if split not in samples:
            counts["withheld_" + split + "_rows"] += 1
            continue
        label, reason = severity(row)
        if reason:
            counts[split + ":" + reason] += 1
            continue
        if audit_fields:
            for field in input_fields(config):
                if field not in row or row[field] is None or row[field] == "":
                    counts[split + ":missing_field:" + field] += 1
        try:
            record = csv_record(row, config)
        except InputError as exc:
            counts[split + ":invalid_predictor"] += 1
            if audit_fields:
                for error in exc.errors:
                    counts[split + ":invalid_field:" + error["field"]] += 1
            continue
        seen[split] += 1
        counts[split + ":eligible_valid_predictor"] += 1
        item = {"record": record, "label": label}
        if retain_flight_identity:
            from laia_flights.monitoring.identity import extract_flight_identity
            item["flight_identity"] = extract_flight_identity(raw, required=True, csv=True)
        if len(samples[split]) < max_per_split:
            samples[split].append(item)
        else:
            # Reservoir sampling gives every eligible row equal inclusion
            # probability with bounded memory. Independent RNGs keep one split's
            # sample from depending on how many rows another split contains.
            index = rng[split].randrange(seen[split])
            if index < max_per_split:
                samples[split][index] = item
    return samples, dict(counts)
