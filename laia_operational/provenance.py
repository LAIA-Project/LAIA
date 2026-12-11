"""Operational source identity shared by training and inference."""
import hashlib
from pathlib import Path


def operational_source_hash():
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for path in sorted((root / "laia_operational").glob("*.py")):
        if path.is_symlink():
            raise ValueError("Operational Python source cannot be a symbolic link")
        name, contents = path.relative_to(root).as_posix().encode(), path.read_bytes()
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        digest.update(len(contents).to_bytes(8, "big"))
        digest.update(contents)
    return digest.hexdigest()
