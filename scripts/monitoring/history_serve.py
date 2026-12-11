"""Loopback-only historical research serving; never production release admission."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import ipaddress
from pathlib import Path
from tempfile import SpooledTemporaryFile

from laia_flights.checkpoint import digest, file_digest
from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.transport import read_secret
from laia_flights.serving.api import create_app
from scripts.monitoring.history_replay import _existing, _open_release
from scripts.training.history_seed import _sha


@contextmanager
def _verified_model_copy(path, expected_sha256):
    """Unpickle only the exact copied bytes whose hash was checked, not a mutable source."""
    with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as snapshot:
        checksum = hashlib.sha256()
        with _existing(path).open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                checksum.update(block)
                snapshot.write(block)
        if checksum.hexdigest() != _sha(expected_sha256):
            raise ValueError("Selected history model checksum mismatch")
        snapshot.seek(0)
        yield snapshot


def _open_runtime(args):
    """Validate shared research admission without loading a model or writing stores."""
    if args.acknowledge_research_only is not True:
        raise ValueError("Explicit acknowledgement of the research-only historical runtime is required")
    if not isinstance(args.host, str):
        raise ValueError("Historical research runtime requires a loopback IP literal")
    try:
        loopback = ipaddress.ip_address(args.host).is_loopback
    except ValueError:
        raise ValueError("Historical research runtime requires a loopback IP literal") from None
    if not loopback:
        raise ValueError("Historical research runtime requires a loopback IP literal")
    if type(args.port) is not int or not 1 <= args.port <= 65535:
        raise ValueError("A valid research runtime port is required")
    bundle = Path(args.bundle)
    if not bundle.is_dir() or bundle.is_symlink() or any(parent.is_symlink() for parent in bundle.parents):
        raise ValueError("An existing non-symlink history research bundle directory is required")
    manifest = _existing(bundle / "manifest.json")
    pin = _sha(args.manifest_sha256)
    if file_digest(manifest) != pin:
        raise ValueError("History research manifest checksum mismatch")
    monitor, history, config = _open_release(args)
    binding = history.model_binding
    if binding["manifest_sha256"] != pin:
        raise ValueError("History stores differ from the pinned research manifest")
    if not monitor.history_outbox_enabled():
        raise ValueError("History runtime requires an already initialized monitoring outbox")
    if file_digest(manifest) != pin:
        raise ValueError("History research manifest changed during admission")
    return monitor, history, config


def _history_ingestor(monitor, history, config):
    return HistoryIngestor(
        monitor, history.stores, history.timezones, initialize_outbox=False,
        history_validator=lambda mode, db: history._verify(db, mode, config, datetime.now(timezone.utc)))


def create_history_app(args):
    """Admit an explicitly trusted research release; startup never initializes stores."""
    monitor, history, config = _open_runtime(args)
    binding = history.model_binding
    bundle = Path(args.bundle)
    manifest = bundle / "manifest.json"
    pin = _sha(args.manifest_sha256)
    read_token = (read_secret(args.monitor_read_token_file, env_name="MONITORING_READ_TOKEN")
                  if args.monitor_read_token_file is not None else None)
    blob = bundle / "blobs" / _sha(binding["model_sha256"])
    with _verified_model_copy(blob, binding["model_sha256"]) as snapshot:
        if file_digest(manifest) != pin:
            raise ValueError("History research manifest changed before model loading")
        history.check_ready(config, datetime.now(timezone.utc))
        import joblib
        predictor = joblib.load(snapshot)
    if (not callable(getattr(predictor, "predict", None))
            or getattr(predictor, "config", None) != config
            or digest(predictor.config) != binding["model_configuration_sha256"]):
        raise ValueError("Loaded history model configuration differs from the verified release")
    ingestor = _history_ingestor(monitor, history, config)
    app = create_app(predictor, config, monitor=monitor, model_version=binding["model_sha256"],
                     monitor_read_token=read_token, history=history, history_ingestor=ingestor)
    app.logger.warning("Research-only history runtime; production/Delivery release remains blocked")
    return app


def _parser(*, add_help=True):
    parser = argparse.ArgumentParser(description=__doc__, add_help=add_help)
    parser.add_argument("--acknowledge-research-only", action="store_true", required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--features", type=Path, default=Path("configs/flight_features.json"))
    parser.add_argument("--monitor-db", type=Path, required=True)
    for mode in ("live", "sandbox"):
        parser.add_argument("--" + mode + "-history", type=Path, required=True)
        parser.add_argument("--" + mode + "-seed-sha256", required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--airport-source-sha256", required=True)
    parser.add_argument("--monitor-read-token-file", type=Path)
    parser.add_argument("--host", default="127.0.0.1", help="Loopback IP literal only; no external listener")
    parser.add_argument("--port", type=int, default=8002)
    return parser


def main(argv=None):
    args = _parser().parse_args(argv)
    app = create_history_app(args)
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
