"""Create a new runtime-only context from explicit inputs and a supplied model."""
import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = ("Dockerfile", ".dockerignore", "requirements.txt", "app.py")


def prepare_context(destination, model_path, source=ROOT):
    destination, model_path, source = map(Path, (destination, model_path, source))
    if not model_path.is_file():
        raise ValueError("A freshly trained model file is required")
    if destination.exists():
        raise ValueError("Build context destination must not already exist")
    for name in RUNTIME_FILES:
        if not (source / name).is_file():
            raise ValueError(f"Missing build input: {name}")
    destination.mkdir(parents=True)
    for name in RUNTIME_FILES:
        shutil.copyfile(source / name, destination / name)
    (destination / "model_data").mkdir()
    shutil.copyfile(model_path, destination / "model_data/model.pkl")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    print(prepare_context(args.output, args.model))
