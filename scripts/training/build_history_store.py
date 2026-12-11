"""Build a verified, reusable local natural-history database."""
import argparse
import json
from pathlib import Path

from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.features import load_config, with_profile
from laia_flights.training.history_store import build_history_store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--features", type=Path, default=Path("configs/flight_features.json"))
    parser.add_argument("--profile", default="cyclical_with_arrival",
                        help="Feature profile; defaults to the compact sampler profile")
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--airport-source-sha256", required=True)
    args = parser.parse_args()
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
    features = with_profile(load_config(args.features), args.profile)
    metadata = build_history_store(args.data, args.output, features, zones)
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
