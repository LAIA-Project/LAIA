"""MOCK load test: writes a placeholder report."""
import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args, _ = parser.parse_known_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"mock": True, "step": "load_test"}))
    print("MOCK load_test: wrote", out)


if __name__ == "__main__":
    main()
