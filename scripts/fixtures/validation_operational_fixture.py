"""Create a synthetic, unfitted operational candidate for local CI checks only."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import tempfile

import joblib

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import fingerprint, load_config
from laia_flights.monitoring.store import MonitoringStore
from laia_flights.training.hierarchical_research import _source_tree_hash
from laia_operational.monitoring import OperationalMonitoringStore
from laia_operational.provenance import operational_source_hash
from laia_operational.serving import build_request_features
from laia_operational.validation_fixture import ValidationEstimator


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create_fixture(output, feature_config=None):
    output = Path(output)
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Fixture output must be a new path in an existing directory")
    output.mkdir()
    zones_file = output / "airport_timezones.csv"
    zones_file.write_text("iata,tz\nJFK,America/New_York\nLAX,America/Los_Angeles\n")
    zones = load_airport_timezones(zones_file, expected_sha256=_sha(zones_file))
    config = load_config(feature_config) if feature_config is not None else load_config()
    config_file = output / "feature_config.json"
    config_file.write_text(json.dumps(config))
    with tempfile.TemporaryDirectory(prefix="laia-operational-fixture-") as directory:
        store = OperationalMonitoringStore(MonitoringStore(Path(directory) / "monitor.sqlite"),
                                           config=config, timezones=zones)
        rows, _ = build_request_features(
            [{"FL_DATE": "2024-01-08", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 1,
              "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800,
              "CRS_ARR_TIME": 1100, "CRS_ELAPSED_TIME": 180, "DISTANCE": 1000}],
            "live", datetime.now(timezone.utc), config, zones, store, max_history_rows=10,
        )
    model = output / "cascade.joblib"
    joblib.dump(ValidationEstimator(), model)
    report = {
        "scope": "local_operational_candidate_not_released",
        "synthetic_fixture": True,
        "runtime": {"python": platform.python_version(), **{
            name: importlib.metadata.version(name) for name in
            ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")
        }},
        "research_source_sha256": _source_tree_hash(),
        "operational_source_sha256": operational_source_hash(),
        "feature_config_file_sha256": _sha(config_file),
        "feature_config_sha256": fingerprint(config),
        "airport_timezone_sha256": zones.sha256,
        "model_sha256": _sha(model),
        "logical_features": sorted(rows[0]),
    }
    report_file = output / "report.json"
    report_file.write_text(json.dumps(report, indent=2) + "\n")
    return _sha(report_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--feature-config", type=Path)
    args = parser.parse_args()
    print(create_fixture(args.output, args.feature_config))
