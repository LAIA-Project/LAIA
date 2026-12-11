"""Build and verify reusable, immutable natural-history databases."""
import hashlib
from importlib import resources
import json
import os
from pathlib import Path, PurePosixPath
import re
import zoneinfo

from laia_flights.checkpoint import canonical, digest, file_digest
from laia_flights.data.airport_timezones import AirportTimezones
from laia_flights.features.historical_rates import NaturalHistoryStore
from laia_flights.training.compact_data import _populate_natural_history_store

FORMAT = 2
SOURCE = "simulated actual arrival"
ROOT = Path(__file__).resolve().parents[2]


def _timezone_hashes(timezones):
    hashes = {}
    for name in sorted(set(timezones.zones.values())):
        parts = PurePosixPath(name).parts
        if (not name or name.startswith("/") or
                any(part in {"", ".", ".."} for part in name.split("/"))):
            raise ValueError("Invalid timezone name in airport mapping")
        for root in zoneinfo.TZPATH:
            path = Path(root).joinpath(*parts)
            if path.is_file():
                hashes[name] = file_digest(path)
                break
        else:
            try:
                data = resources.files("tzdata.zoneinfo").joinpath(*parts).read_bytes()
            except (ModuleNotFoundError, FileNotFoundError) as exc:
                raise ValueError(f"Timezone data is unavailable for {name}") from exc
            hashes[name] = hashlib.sha256(data).hexdigest()
    return hashes


def history_store_identity(paths, features, timezones):
    """Bind the store to archive bytes, schema, source code and timezone data."""
    if not isinstance(timezones, AirportTimezones):
        raise ValueError("History storage requires a pinned airport mapping")
    if not re.fullmatch(r"[a-f0-9]{64}", timezones.sha256):
        raise ValueError("Airport mapping requires a SHA-256 identity")
    paths = sorted(map(Path, paths))
    if not paths or len({str(path.resolve()) for path in paths}) != len(paths):
        raise ValueError("History storage requires unique input archives")
    sources = sorted((ROOT / "laia_flights").rglob("*.py"))
    return {
        "version": FORMAT,
        "availability_source": SOURCE,
        "archives": [{"name": path.name, "sha256": file_digest(path)} for path in paths],
        "features_sha256": digest(features),
        "airport_source_sha256": timezones.sha256,
        "airport_mapping_sha256": digest(dict(timezones.zones)),
        "timezone_data_sha256": digest(_timezone_hashes(timezones)),
        "sources_sha256": digest({
            path.relative_to(ROOT).as_posix(): file_digest(path) for path in sources
        }),
        "history_start": features["splits"]["train"]["start"],
        "history_end": min(features["splits"]["test"]["start"], "2023-01-01"),
    }


def _content_digest(connection):
    value = hashlib.sha256()
    count = 0
    for row in connection.execute("SELECT * FROM history ORDER BY identity"):
        value.update(canonical(tuple(row)).encode("utf-8"))
        value.update(b"\n")
        count += 1
    return count, value.hexdigest()


def build_history_store(paths, destination, features, timezones):
    """Build a complete database and atomically publish it without overwrite."""
    paths = tuple(paths)
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"History store already exists: {destination}")
    if not destination.parent.is_dir():
        raise ValueError("History store parent directory must already exist")
    identity = history_store_identity(paths, features, timezones)
    with NaturalHistoryStore(availability_source=SOURCE, _directory=destination.parent) as store:
        counts = _populate_natural_history_store(paths, features, timezones, store)
        if history_store_identity(paths, features, timezones) != identity:
            raise ValueError("History inputs or source identity changed during construction")
        count, content_sha256 = _content_digest(store._db)
        if count != store.count:
            raise ValueError("History store population count changed during construction")
        metadata = {
            "identity": identity,
            "record_count": count,
            "content_sha256": content_sha256,
            "source_counts": counts,
        }
        encoded = canonical(metadata)
        metadata_sha256 = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        store._db.execute(
            "CREATE TABLE history_metadata (metadata TEXT NOT NULL, sha256 TEXT NOT NULL)")
        store._db.execute("INSERT INTO history_metadata VALUES (?, ?)", (encoded, metadata_sha256))
        store._db.commit()
        if store._db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("History store failed SQLite integrity validation")
        with open(store._temp.name, "rb") as stream:
            os.fsync(stream.fileno())
        os.link(store._temp.name, destination)
        if hasattr(os, "O_DIRECTORY"):
            descriptor = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    return metadata


def open_history_store(paths, destination, features, timezones):
    """Verify provenance and contents, then return a read-only history store."""
    destination = Path(destination)
    if destination.is_symlink() or not destination.is_file():
        raise ValueError("A regular history store file is required")
    identity = history_store_identity(paths, features, timezones)
    store = NaturalHistoryStore._open_readonly(destination, availability_source=SOURCE)
    try:
        store._db.execute("BEGIN")
        if store._db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("History store failed SQLite integrity validation")
        rows = store._db.execute("SELECT metadata, sha256 FROM history_metadata").fetchall()
        if len(rows) != 1:
            raise ValueError("History store metadata is missing or ambiguous")
        if hashlib.sha256(rows[0][0].encode("utf-8")).hexdigest() != rows[0][1]:
            raise ValueError("History store metadata failed integrity verification")
        metadata = json.loads(rows[0][0])
        if metadata["identity"] != identity:
            raise ValueError("History store does not match the current inputs or provenance")
        count, content_sha256 = _content_digest(store._db)
        if count != metadata["record_count"] or content_sha256 != metadata["content_sha256"]:
            raise ValueError("History store contents failed integrity verification")
        store._count = count
    except BaseException:
        store.close()
        raise
    return store, metadata
