"""MOCK thin entry point for training; logic will live in flight_delay.training."""
import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="ci-small")
    parser.add_argument("--output", required=True)
    args, _ = parser.parse_known_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps({"mock": True, "profile": args.profile}))
    print("MOCK train_model: wrote", out / "model.json")


if __name__ == "__main__":
    main()
