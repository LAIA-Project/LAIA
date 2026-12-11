"""Uninstalled research supervisor entrypoint; never production release admission."""
import argparse
import json
import logging
import os
from pathlib import Path
import stat

from laia_flights.monitoring.history_replay import HistoryReplayWorker
from scripts.monitoring.history_replay import _existing, _run_worker
from scripts.monitoring.history_serve import (
    _history_ingestor, _open_runtime, _parser, create_history_app,
)

LOGGER = logging.getLogger(__name__)


def _arguments(path):
    """Read shared CLI arguments as data, never shell commands or environment expansion."""
    if not path.is_absolute():
        raise ValueError("Research service configuration must use an absolute path")
    metadata = _existing(path).stat()
    if metadata.st_uid not in {0, os.geteuid()} or stat.S_IMODE(metadata.st_mode) not in {0o400, 0o440, 0o600, 0o640}:
        raise ValueError("Research service configuration requires trusted ownership and mode 0400/0440/0600/0640")
    values = json.loads(path.read_text())
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        raise ValueError("Research service configuration must be a JSON array of CLI argument strings")
    args = _parser(add_help=False).parse_args(values)
    for name, value in vars(args).items():
        if isinstance(value, Path) and not value.is_absolute():
            raise ValueError(f"Research service path must be absolute: {name}")
    return args


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("check", "serve", "replay"))
    parser.add_argument("--config", type=Path, required=True)
    options = parser.parse_args(argv)
    args = _arguments(options.config)
    logging.basicConfig(level=logging.INFO)
    LOGGER.warning("Research-only history service; production/Delivery admission remains blocked")
    if options.operation == "serve":
        app = create_history_app(args)
        app.run(host=args.host, port=args.port, debug=False, use_reloader=False)
        return 0
    monitor, history, config = _open_runtime(args)
    if options.operation == "check":
        print(json.dumps(dict(
            status="compatible_research_state", production_admitted=False,
            stores_initialized=False, model_deserialized=False,
            listener_started=False, worker_started=False)))
        return 0
    worker = HistoryReplayWorker(_history_ingestor(monitor, history, config))
    _run_worker(worker)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
