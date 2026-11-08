"""Flight serving entry point with optional durable local monitoring.

Only load artifacts from your own trusted training runs. Pickle/joblib can
execute code. The default starts without loading any historical model.
"""
import argparse
import hashlib
from pathlib import Path
from laia_flights.serving.api import create_app
from laia_flights.features import load_config


def main():
    """Start serving; monitoring remains opt-in and needs writable runtime storage."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Trusted complete flight predictor from a local training run")
    parser.add_argument("--config", help="Optional explicit config; must match the model exactly")
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 only inside a container")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--monitor-db", type=Path, help="Opt-in SQLite prediction/event database")
    parser.add_argument("--monitor-read-token-file", type=Path,
                        help="Enable protected producer /metrics for queue monitoring")
    args = parser.parse_args()
    predictor = None
    if args.model:
        # Loading is an explicit operator action: only use artifacts produced by
        # a trusted training run. Never substitute the historical Iris pickle.
        import joblib
        predictor = joblib.load(args.model)
    config = load_config(args.config) if args.config else None
    monitor, version, read_token = None, None, None
    if args.monitor_read_token_file and not args.monitor_db:
        parser.error("--monitor-read-token-file requires --monitor-db")
    if args.monitor_db:
        if not args.model:
            parser.error("--monitor-db requires --model to identify the monitored artifact")
        from laia_flights.monitoring.store import MonitoringStore
        with Path(args.model).open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        version = digest.hexdigest()
        monitor = MonitoringStore(args.monitor_db)
        if args.monitor_read_token_file:
            from laia_flights.monitoring.transport import read_secret
            read_token = read_secret(args.monitor_read_token_file, env_name="MONITORING_READ_TOKEN")
    create_app(predictor, config, monitor=monitor, model_version=version,
               monitor_read_token=read_token).run(
        host=args.host, port=args.port)


if __name__ == "__main__":
    main()
