import pytest

from scripts.deployment.prepare_build_context import RUNTIME_FILES, RUNTIME_PACKAGES, prepare_context


def test_context_contains_only_explicit_runtime_inputs(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in RUNTIME_FILES:
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_text("fixture")
    for package in RUNTIME_PACKAGES:
        (source / package).mkdir()
        (source / package / "__init__.py").write_text("fixture")
        (source / package / "notes.md").write_text("excluded sentinel")
        (source / package / "__pycache__").mkdir()
        (source / package / "__pycache__/x.pyc").write_text("excluded sentinel")
        (source / package / "nested").mkdir()
        (source / package / "nested/__init__.py").write_text("fixture")
        (source / package / "nested/module.py").write_text("fixture")
        (source / package / "nested/secret.txt").write_text("excluded sentinel")
    (source / "private-note.txt").write_text("excluded sentinel")
    (source / "docs").mkdir()
    (source / "docs/record.md").write_text("excluded sentinel")
    model = tmp_path / "fresh-model.pkl"
    model.write_bytes(b"fresh fixture model, never deserialized")
    context = prepare_context(tmp_path / "context", model, source)
    files = {p.relative_to(context).as_posix() for p in context.rglob("*") if p.is_file()}
    assert files == {*RUNTIME_FILES, "model_data/model.pkl",
                     *(f"{p}/{file}" for p in RUNTIME_PACKAGES
                       for file in ("__init__.py", "nested/__init__.py", "nested/module.py"))}
    assert (context / "model_data/model.pkl").read_bytes() == model.read_bytes()


def test_context_refuses_existing_destination(tmp_path):
    model = tmp_path / "model"
    model.write_bytes(b"fixture")
    with pytest.raises(ValueError, match="already exist"):
        prepare_context(tmp_path, model)


def test_context_requires_explicit_model(tmp_path):
    with pytest.raises(ValueError, match="model file"):
        prepare_context(tmp_path / "context", tmp_path / "missing")


def test_context_requires_package_modules(tmp_path):
    source = tmp_path / "source"
    for name in RUNTIME_FILES:
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_text("fixture")
    model = tmp_path / "model"
    model.write_bytes(b"fixture")
    with pytest.raises(ValueError, match="laia_flights"):
        prepare_context(tmp_path / "context", model, source)
