"""Reconstruct model-bound simulation seeds and activate fresh writable history stores."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

from laia_flights.checkpoint import canonical, digest, file_digest
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config, with_profile
from laia_flights.features.historical_rates import Flight
from laia_flights.features.history_events import HistoryEventStore, read_seed_metadata as _metadata
from laia_flights.monitoring.identity import extract_flight_identity
from laia_flights.monitoring.store import utc_timestamp
from laia_flights.training.compact_data import _natural_history_rows
from laia_flights.training.history_store import _content_digest, history_store_identity, open_history_store
from scripts.training.finalist_contract import _read_audit, validate_bundle


def _sha(value):
    if not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError("An explicit SHA-256 identity is required")
    return value


def _destination(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"History seed destination already exists: {path}")
    if not path.parent.is_dir() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("An existing non-symlink parent directory is required")
    return path


def _model_binding(bundle, model, features):
    bundle = Path(bundle)
    path = bundle / "manifest.json"
    if bundle.is_symlink() or path.is_symlink():
        raise ValueError("History model bundle cannot be a symbolic link")
    checksum = file_digest(path)
    manifest = json.loads(path.read_text())
    validate_bundle(manifest, bundle / "blobs", manifest["experiment"], features)
    natural = manifest["experiment"].get("compact_search", {}).get("natural_history_features")
    if natural is None:
        raise ValueError("History seeding requires a verified history-aware model bundle")
    candidates = [item for item in manifest["finalists"] if item["model"] == model]
    if len(candidates) != 1:
        raise ValueError("Exactly one requested history model is required")
    finalist = candidates[0]
    member = next(item for item in finalist["members"] if item["seed"] == finalist["selected_member"]["seed"])
    provenance = _read_audit(bundle, "pairing_provenance.json",
                             manifest["population_evidence"]["pairing_provenance.json"])
    if file_digest(path) != checksum:
        raise ValueError("History model manifest changed during verification")
    history_options = {key: natural[key] for key in ("sigma_time", "sigma_duration", "m")}
    return dict(model=model, seed=member["seed"], model_sha256=member["sha256"],
                model_configuration_sha256=digest(member["configuration"]),
                manifest_sha256=checksum, natural_history_features=history_options,
                history_identity=provenance["history"]["identity"])


def _receipts_digest(db):
    checksum = hashlib.sha256()
    count = 0
    for row in db.execute(
            "SELECT identity, event_id, flight_identity, scheduled_local, label, available_at, "
            "outcome_at, provenance FROM receipts ORDER BY identity, event_id"):
        checksum.update((canonical(tuple(row)) + "\n").encode())
        count += 1
    return count, checksum.hexdigest()


def _publish(store, destination, metadata):
    encoded = canonical(metadata)
    with store._connection() as db:
        db.execute("CREATE TABLE history_seed_metadata (metadata TEXT NOT NULL, sha256 TEXT NOT NULL)")
        db.execute("INSERT INTO history_seed_metadata VALUES (?, ?)",
                   (encoded, hashlib.sha256(encoded.encode()).hexdigest()))
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("History seed failed SQLite integrity validation")
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        db.execute("PRAGMA journal_mode=DELETE").fetchone()
    with store.path.open("rb") as stream:
        os.fsync(stream.fileno())
    os.link(store.path, destination)
    if hasattr(os, "O_DIRECTORY"):
        descriptor = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    return dict(sha256=file_digest(destination), metadata=metadata)


def build_history_seed(paths, destination, history_store, bundle, model, features, timezones):
    """Reconstruct complete identities and prove equality with verified training history."""
    destination = _destination(destination)
    paths = tuple(sorted(map(Path, paths)))
    binding = _model_binding(bundle, model, features)
    sampler_features = with_profile(features, "cyclical_with_arrival")
    source, metadata = open_history_store(paths, history_store, sampler_features, timezones)
    with source:
        if metadata["identity"] != binding["history_identity"] or metadata["record_count"] < 1:
            raise ValueError("Seed source differs from the model's training history")
        counts = Counter()
        provenance = "training-history:" + digest(metadata["identity"])

        def events():
            for raw, item in _natural_history_rows(paths, sampler_features, timezones, counts):
                yield dict(identity=extract_flight_identity(raw, required=True, csv=True),
                           flight=item.flight, label=item.label, available_at=item.available_at,
                           outcome_at=item.outcome_at, event_id="seed:" + item.flight.identity,
                           provenance=provenance)

        with TemporaryDirectory(prefix=".history-seed-", dir=destination.parent) as directory:
            store = HistoryEventStore(Path(directory) / "seed.sqlite3", namespace="simulation")
            result = store.record_batch(events())
            with store._connection() as db:
                count, content = _content_digest(db)
                receipts, receipts_sha = _receipts_digest(db)
            if (count != metadata["record_count"] or content != metadata["content_sha256"]
                    or receipts != count or result != {"inserted": count}
                    or dict(counts) != metadata["source_counts"]):
                raise ValueError("Reconstructed seed differs from the verified training population")
            if (history_store_identity(paths, sampler_features, timezones) != metadata["identity"]
                    or _model_binding(bundle, model, features) != binding):
                raise ValueError("Seed inputs changed during construction")
            audit = dict(version=1, kind="simulation_seed", namespace="simulation",
                         availability_policy="simulated_actual_arrival", model=binding,
                         source=metadata, simulation_receipts_sha256=receipts_sha)
            return _publish(store, destination, audit)


def activate_history_seed(seed, destination, bundle, model, features, *,
                          expected_sha256, activated_at, namespace):
    """Publish a new live/sandbox store; seeded labels become known only at activation."""
    destination = _destination(destination)
    seed = Path(seed)
    expected_sha256 = _sha(expected_sha256)
    if seed.is_symlink() or not seed.is_file() or file_digest(seed) != expected_sha256:
        raise ValueError("History seed checksum mismatch")
    if namespace not in {"live", "sandbox"}:
        raise ValueError("Activation requires an explicit live or sandbox namespace")
    activation = utc_timestamp(activated_at)
    binding = _model_binding(bundle, model, features)
    with closing(sqlite3.connect(seed.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        metadata = _metadata(db)
        if (metadata.get("kind") != "simulation_seed" or metadata.get("namespace") != "simulation"
                or metadata.get("availability_policy") != "simulated_actual_arrival"
                or metadata["model"] != binding):
            raise ValueError("History seed does not match the selected model release")
        count, content = _content_digest(db)
        receipts, receipts_sha = _receipts_digest(db)
        if ((count, content) != (metadata["source"]["record_count"], metadata["source"]["content_sha256"])
                or count < 1 or receipts != count or receipts_sha != metadata["simulation_receipts_sha256"]):
            raise ValueError("History seed contents failed integrity verification")

        def events():
            for row in db.execute(
                    "SELECT receipts.*, history.predicted_duration "
                    "FROM receipts JOIN history USING(identity) ORDER BY receipts.identity"):
                if row["available_at"] > activation:
                    raise ValueError("Seed activation precedes a simulated source outcome")
                identity = json.loads(row["flight_identity"])
                yield dict(
                    identity=identity,
                    flight=Flight(row["identity"], identity["ORIGIN"], identity["DEST"],
                                  datetime.fromisoformat(row["scheduled_local"]),
                                  row["predicted_duration"]),
                    label=row["label"], available_at=activation,
                    event_id="seed:" + digest([expected_sha256, row["identity"]]),
                    provenance=canonical(dict(seed_sha256=expected_sha256,
                                              simulated_available_at=row["available_at"],
                                              simulated_outcome_at=row["outcome_at"])),
                )

        with TemporaryDirectory(prefix=".history-activation-", dir=destination.parent) as directory:
            store = HistoryEventStore(Path(directory) / "history.sqlite3", namespace=namespace)
            if store.record_batch(events()) != {"inserted": count}:
                raise ValueError("Incomplete history seed activation")
            if (file_digest(seed) != expected_sha256
                    or _model_binding(bundle, model, features) != binding):
                raise ValueError("Seed or model changed during activation")
            audit = dict(metadata, kind="activated_seed", namespace=namespace,
                         availability_policy="seed_activation", activated_at=activation,
                         seed_sha256=expected_sha256)
            return _publish(store, destination, audit)


def verify_history_release(store, bundle, model, features, *, expected_seed_sha256):
    """Check release binding without freezing or rehashing subsequent live receipts."""
    binding = _model_binding(bundle, model, features)
    with store._connection() as db:
        metadata = _metadata(db)
    if (metadata.get("kind") != "activated_seed" or metadata.get("namespace") != store.namespace
            or metadata.get("availability_policy") != "seed_activation"
            or metadata.get("seed_sha256") != _sha(expected_seed_sha256) or metadata["model"] != binding):
        raise ValueError("Writable history does not match the expected model/seed release")
    utc_timestamp(metadata["activated_at"])
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    build = commands.add_parser("build")
    activate = commands.add_parser("activate")
    for command in (build, activate):
        command.add_argument("--bundle", type=Path, required=True)
        command.add_argument("--model", required=True)
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--features", type=Path, default=Path("configs/flight_features.json"))
    build.add_argument("--data", type=Path, nargs="+", required=True)
    build.add_argument("--history-store", type=Path, required=True)
    build.add_argument("--airport-timezones", type=Path, required=True)
    build.add_argument("--airport-source-sha256", required=True)
    activate.add_argument("--seed", type=Path, required=True)
    activate.add_argument("--seed-sha256", required=True)
    activate.add_argument("--activated-at", required=True)
    activate.add_argument("--namespace", choices=("live", "sandbox"), required=True)
    args = parser.parse_args()
    features = load_config(args.features)
    if args.operation == "build":
        timezones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
        result = build_history_seed(args.data, args.output, args.history_store, args.bundle,
                                    args.model, features, timezones)
    else:
        result = activate_history_seed(args.seed, args.output, args.bundle, args.model, features,
                                       expected_sha256=args.seed_sha256, activated_at=args.activated_at,
                                       namespace=args.namespace)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
