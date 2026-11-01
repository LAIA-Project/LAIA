"""Local flight service, separate from the existing Iris delivery entry point.

Only load artifacts from your own trusted training runs. Pickle/joblib can
execute code. The default starts without loading any historical model.
"""
import argparse
from laia_flights.api import create_app
from laia_flights.features import load_config


def main():
    """Start the local review service without changing the Iris deployment path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Trusted complete flight predictor from a local training run")
    parser.add_argument("--config", help="Optional explicit config; must match the model exactly")
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 only inside a container")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    predictor = None
    if args.model:
        # Loading is an explicit operator action: only use artifacts produced by
        # a trusted training run. Never substitute the historical Iris pickle.
        import joblib
        predictor = joblib.load(args.model)
    config = load_config(args.config) if args.config else None
    create_app(predictor, config).run(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
