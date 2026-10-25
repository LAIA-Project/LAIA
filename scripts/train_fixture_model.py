"""Run the existing train.py in temporary storage without replacing tracked data."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def train_model(output):
    output = Path(output).resolve()
    if output == (ROOT / "model_data/model.pkl").resolve():
        raise ValueError("Use a temporary output; do not overwrite the tracked model")
    with tempfile.TemporaryDirectory(prefix="laia-training-") as work:
        (Path(work) / "model_data").mkdir()
        env = dict(os.environ, PYTHONIOENCODING="utf-8", OPENBLAS_NUM_THREADS="1")
        subprocess.run([sys.executable, str(ROOT / "train.py")], cwd=work,
                       env=env, check=True, timeout=120)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(work) / "model_data/model.pkl", output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(train_model(parser.parse_args().output))
