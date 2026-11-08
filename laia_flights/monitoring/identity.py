"""Canonical scheduled-flight identity for linking released ground truth.

Flight identity is audit metadata, not a new model feature. Only allowlisted
pre-departure fields leave this module; unused BTS columns are discarded.
"""
from datetime import date
import hashlib
import json
import math
import re


IDENTITY_FIELDS = ("FL_DATE", "OP_UNIQUE_CARRIER", "OP_CARRIER_FL_NUM",
                   "ORIGIN", "DEST", "CRS_DEP_TIME")
ALIASES = {
    "FL_DATE": ("FlightDate",),
    "OP_UNIQUE_CARRIER": ("Reporting_Airline",),
    "OP_CARRIER_FL_NUM": ("Flight_Number_Reporting_Airline",),
    "ORIGIN": ("Origin",),
    "DEST": ("Dest",),
    "CRS_DEP_TIME": ("CRSDepTime",),
}
CLASSES = ("on_time", "moderate_delay", "severe_delay")


class IneligibleFlight(ValueError):
    """A well-formed cancelled/diverted outcome: it has no delay class.

    Released BTS files always contain such flights. Importers skip and count
    them; malformed rows still raise an ordinary ValueError.
    """


def _value(record, field, aliases=(), *, required=True):
    present = [name for name in (field, *aliases) if name in record]
    if len(present) > 1:
        raise ValueError(f"Multiple aliases for {field}")
    if not present:
        if required:
            raise ValueError(f"Missing identity field {field}")
        return None
    return record[present[0]]


def _text(value, field, *, csv=False):
    if not isinstance(value, str):
        raise ValueError(f"Invalid identity field {field}")
    if csv:
        value = value.strip()
    if not value or value != value.strip():
        raise ValueError(f"Invalid identity field {field}")
    return value


def _number(value, field, *, csv=False):
    if csv and isinstance(value, str):
        value = value.strip()
        # Converting CSV text is explicit. Do not guess dates or nonfinite,
        # scientific or thousands-separated values from loosely typed inputs.
        if len(value) > 64 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
            raise ValueError(f"Invalid numeric field {field}")
        value = float(value)
    try:
        finite = type(value) in {int, float} and math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"Invalid numeric field {field}")
    return value


def _flight_number(value, *, csv=False):
    field = "OP_CARRIER_FL_NUM"
    if isinstance(value, str):
        value = value.strip() if csv else value
        if len(value) > 32:
            raise ValueError(f"Invalid identity field {field}")
        pattern = r"[0-9]+(?:\.0+)?" if csv else r"[0-9]+"
        if not re.fullmatch(pattern, value):
            raise ValueError(f"Invalid identity field {field}")
        digits = value.split(".")[0].lstrip("0") or "0"
        if digits == "0" or len(digits) > 6:
            raise ValueError(f"Invalid identity field {field}")
        return digits
    number = _number(value, field)
    if not 1 <= number <= 999999 or int(number) != number:
        raise ValueError(f"Invalid identity field {field}")
    return str(int(number))


def extract_flight_identity(record, *, required=False, csv=False):
    """Return a validated scheduled-flight identity, or None when optional.

    Existing requests without a flight number remain valid. Supplying a flight
    number opts into the complete identity contract; partial/conflicting
    identities are not silently guessed. CSV conversion is separate from the
    public JSON/API convention.
    """
    if not isinstance(record, dict) or type(required) is not bool or type(csv) is not bool:
        raise ValueError("Expected a flight object and boolean identity options")
    flight_names = ("OP_CARRIER_FL_NUM", *ALIASES["OP_CARRIER_FL_NUM"])
    if not required and not any(name in record for name in flight_names):
        return None
    values = {field: _value(record, field, ALIASES[field]) for field in IDENTITY_FIELDS}
    day = _text(values["FL_DATE"], "FL_DATE", csv=csv)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("Expected FL_DATE in YYYY-MM-DD format")
    try:
        date.fromisoformat(day)
    except ValueError:
        raise ValueError("Invalid calendar date FL_DATE") from None
    result = {"FL_DATE": day}
    for field in ("OP_UNIQUE_CARRIER", "ORIGIN", "DEST"):
        text = _text(values[field], field, csv=csv)
        pattern = r"[A-Z0-9()]{1,32}" if field == "OP_UNIQUE_CARRIER" else r"[A-Z]{3}"
        if not re.fullmatch(pattern, text):
            raise ValueError(f"Invalid identity field {field}")
        result[field] = text
    result["OP_CARRIER_FL_NUM"] = _flight_number(values["OP_CARRIER_FL_NUM"], csv=csv)
    clock = _number(values["CRS_DEP_TIME"], "CRS_DEP_TIME", csv=csv)
    if int(clock) != clock or not 0 <= clock <= 2359 or int(clock) % 100 >= 60:
        raise ValueError("Invalid scheduled clock CRS_DEP_TIME")
    result["CRS_DEP_TIME"] = int(clock)
    return {field: result[field] for field in IDENTITY_FIELDS}


def flight_key(identity):
    """Hash the complete canonical identity; flight number alone is not unique."""
    canonical = extract_flight_identity(identity, required=True)
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def parse_flight_label(row, *, available_at=None, csv=False):
    """Normalize one eligible flight outcome with an explicit availability time.

    Inputs can contain either a classification, arrival-delay minutes, or both
    when they agree. Optional eligibility flags must explicitly describe a
    completed, nondiverted flight. Omitted flags mean the source was filtered
    before this import; outcome metadata never becomes a predictor feature.
    """
    from laia_flights.monitoring.store import utc_timestamp

    if not isinstance(row, dict) or type(csv) is not bool:
        raise ValueError("Expected a flight label object")
    if "prediction_id" in row:
        raise ValueError("Do not mix prediction_id with flight identity matching")
    identity = extract_flight_identity(row, required=True, csv=csv)
    for field, alias in (("CANCELLED", "Cancelled"), ("DIVERTED", "Diverted")):
        if field in row or alias in row:
            flag = _number(_value(row, field, (alias,)), field, csv=csv)
            if flag != 0:
                raise IneligibleFlight(f"Flight is not eligible: {field}")
    classification = row.get("classification")
    if "classification" in row and (not isinstance(classification, str) or classification not in CLASSES):
        raise ValueError("Invalid true classification")
    delay_present = "ARR_DELAY" in row or "ArrDelay" in row
    if delay_present:
        delay = _number(_value(row, "ARR_DELAY", ("ArrDelay",)), "ARR_DELAY", csv=csv)
        from_delay = "on_time" if delay < 15 else "moderate_delay" if delay < 60 else "severe_delay"
        if classification is not None and classification != from_delay:
            raise ValueError("Classification conflicts with ARR_DELAY")
        classification = from_delay
    if classification is None:
        raise ValueError("Flight label requires classification or ARR_DELAY")
    row_time = row.get("available_at")
    if row_time is None and "available_at" in row:
        raise ValueError("Invalid available_at timestamp")
    if row_time is None and available_at is None:
        raise ValueError("Flight label requires available_at")
    normalized_time = utc_timestamp(row_time if row_time is not None else available_at)
    if row_time is not None and available_at is not None and normalized_time != utc_timestamp(available_at):
        raise ValueError("Conflicting available_at timestamps")
    return {"flight_identity": identity, "classification": classification,
            "available_at": normalized_time}
