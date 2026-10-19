"""MOCK evaluate_candidates: writes a placeholder evaluation and predictor directory."""
import argparse
import json
import os
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args, _ = parser.parse_known_args()
    out = Path(args.out)
    out.write_text(json.dumps({"mock": True, "step": "evaluate_candidates", "passed": True}))
    # The serving image build copies work/predictor. Keep it deletable by the runner user.
    predictor = out.parent / "predictor"
    predictor.mkdir(exist_ok=True)
    (predictor / "predictor.json").write_text(json.dumps({"mock": True}))
    os.chmod(predictor, 0o777)
    os.chmod(predictor / "predictor.json", 0o666)
    os.chmod(out, 0o666)
    print("MOCK evaluate_candidates: wrote", out, "and", predictor)


if __name__ == "__main__":
    main()
