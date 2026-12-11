"""Load a pinned airport/timezone CSV and audit development-origin coverage."""
from collections import Counter
from collections.abc import Iterable, Mapping
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import io
from pathlib import Path
import re
from types import MappingProxyType
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class AirportTimezones:
    sha256: str
    zones: Mapping[str, str]


def load_airport_timezones(path: Path, *, expected_sha256: str) -> AirportTimezones:
    """Load exact source bytes; reject ambiguous identifiers or invalid zones."""
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("Expected lowercase SHA-256 digest")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_sha256:
        raise ValueError("Airport source SHA-256 does not match")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if reader.fieldnames is None or not {"iata", "tz"} <= set(reader.fieldnames):
        raise ValueError("Airport source requires iata and tz columns")
    if len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("Airport source has duplicate columns")
    zones: dict[str, str] = {}
    checked: set[str] = set()
    for row in reader:
        code, name = row["iata"], row["tz"]
        if not isinstance(code, str) or not isinstance(name, str) or None in row:
            raise ValueError("Malformed airport source row")
        if not code:
            continue
        if not re.fullmatch(r"[A-Z]{3}", code):
            raise ValueError(f"Invalid IATA airport code: {code}")
        if code in zones:
            raise ValueError(f"Duplicate IATA airport code: {code}")
        if not name or name != name.strip():
            raise ValueError(f"Missing or invalid timezone for {code}")
        if name not in checked:
            try:
                ZoneInfo(name)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError(f"Invalid timezone for {code}: {name}") from exc
            checked.add(name)
        zones[code] = name
    if not zones:
        raise ValueError("Airport source contains no IATA mappings")
    return AirportTimezones(digest, MappingProxyType(zones))


@dataclass(frozen=True)
class OriginCoverage:
    total_rows: int
    development_rows: int
    outside_rows: int
    invalid_date_rows: int
    invalid_origin_rows: int
    mapped_rows: int
    unmapped_origins: Mapping[str, int]
    mapped_origins: tuple[str, ...]


def audit_origin_coverage(
    rows: Iterable[dict[str, str]], *,
    zones: Mapping[str, str], start: date, end: date, config: dict,
) -> OriginCoverage:
    """Count development origins without reading outcome fields."""
    if (type(start) is not date or type(end) is not date or start >= end
            or start < date.fromisoformat(config["splits"]["train"]["start"])
            or end > date.fromisoformat(config["splits"]["test"]["start"])):
        raise ValueError("Coverage interval must remain within development dates")
    total = development = outside = invalid_date = invalid_origin = mapped = 0
    missing: Counter[str] = Counter()
    seen: set[str] = set()
    for row in rows:
        total += 1
        day_fields = [key for key in ("FL_DATE", "FlightDate") if key in row]
        if len(day_fields) != 1:
            invalid_date += 1
            continue
        raw_day = row[day_fields[0]]
        try:
            day = date.fromisoformat(raw_day)
        except (TypeError, ValueError):
            invalid_date += 1
            continue
        if day.isoformat() != raw_day:
            invalid_date += 1
            continue
        if not start <= day < end:
            outside += 1
            continue
        development += 1
        origin_fields = [key for key in ("ORIGIN", "Origin") if key in row]
        if len(origin_fields) != 1:
            invalid_origin += 1
            continue
        origin = row[origin_fields[0]]
        if not isinstance(origin, str) or not re.fullmatch(r"[A-Z]{3}", origin):
            invalid_origin += 1
            continue
        if origin in zones:
            mapped += 1
            seen.add(origin)
        else:
            missing[origin] += 1
    return OriginCoverage(total, development, outside, invalid_date, invalid_origin,
                          mapped, MappingProxyType(dict(sorted(missing.items()))),
                          tuple(sorted(seen)))
