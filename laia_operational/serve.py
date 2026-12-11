"""Start operational inference from an independently trusted candidate report."""
import argparse
from pathlib import Path

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.monitoring.store import MonitoringStore
from laia_operational.api import create_app
from laia_operational.candidate import load_candidate
from laia_operational.monitoring import OperationalMonitoringStore


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--trusted-report-sha256", required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--monitor-db", type=Path, required=True)
    parser.add_argument("--max-history-rows", type=int, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args(argv)
    predictor, config, report = load_candidate(args.candidate, trusted_report_sha256=args.trusted_report_sha256)
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=report["airport_timezone_sha256"])
    store = OperationalMonitoringStore(MonitoringStore(args.monitor_db), config=config, timezones=zones)
    app = create_app(
        predictor, config, zones, store, model_version=report["model_sha256"],
        expected_features=report["logical_features"], max_history_rows=args.max_history_rows,
    )
    app.run(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
