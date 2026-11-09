"""Train a tiny synthetic flight predictor for CI/packaging checks; never a real model."""
import argparse
import csv
from pathlib import Path
import shutil
import tempfile

from laia_flights.features import load_config
from scripts.training.train_flights import train

FIELDS = ("FL_DATE", "OP_UNIQUE_CARRIER", "ORIGIN", "DEST", "CRS_DEP_TIME",
          "CRS_ARR_TIME", "CRS_ELAPSED_TIME", "DISTANCE", "ARR_DELAY", "CANCELLED", "DIVERTED")


def fixture_rows():
    """Deterministic rows covering all three classes in train and validation periods."""
    routes = (("AA", "JFK", "LAX", 350, 2475), ("DL", "ATL", "ORD", 125, 606))
    return [dict(zip(FIELDS, (day, *route[:3], 600 + 100 * i, 1000 + 100 * i, *route[3:], delay, 0, 0)))
            for day in ("2022-02-01", "2022-06-15", "2023-02-01")
            for route in routes for i, delay in enumerate((-5, 30, 90))]


def train_fixture(output):
    output = Path(output).resolve()
    with tempfile.TemporaryDirectory(prefix="laia-fixture-") as work:
        data = Path(work) / "fixture.csv"
        with data.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(fixture_rows())
        train([data], Path(work) / "run", load_config(), model="logistic", limit=100)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(work) / "run/predictor.joblib", output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(train_fixture(parser.parse_args().output))
