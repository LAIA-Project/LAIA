import os
from pathlib import Path


def test_ci_model_was_produced():
    assert (Path(os.environ["CI_MODEL_DIR"]) / "model.json").is_file()
