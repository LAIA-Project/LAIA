"""MOCK select_top_models: writes a placeholder output file."""
import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args, _ = parser.parse_known_args()
    Path(args.out).write_text(json.dumps({"mock": True, "step": "select_top_models"}))
    print("MOCK select_top_models: wrote", args.out)


if __name__ == "__main__":
    main()
