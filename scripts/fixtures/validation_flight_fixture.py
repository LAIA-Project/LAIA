"""Create a deterministic CI inference fixture without fitting a model."""
import argparse
from pathlib import Path

import joblib

from laia_flights.features import load_config
from laia_flights.models.predictor import FlightPredictor
from laia_operational.validation_fixture import ValidationEstimator


def create_fixture(output):
    """Write a synthetic predictor to a new path; no data or fit is involved."""
    output = Path(output)
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Fixture output must be a new path in an existing directory")
    predictor = FlightPredictor(load_config(), ValidationEstimator())
    with output.open("xb") as stream:
        joblib.dump(predictor, stream)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(create_fixture(parser.parse_args().output))
