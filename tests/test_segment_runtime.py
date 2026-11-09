"""Synthetic resource paths isolate JVM classpath encoding from model bytes."""

import hashlib
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from reviewtrust.data.errors import DataIntegrityError
from reviewtrust.text import segment as module


@pytest.fixture
def safe_temporary_directory():
    with tempfile.TemporaryDirectory(prefix="viettrust-runtime-tests-") as name:
        path = Path(name)
        if not path.as_posix().isascii() or " " in path.as_posix():
            pytest.skip("This test requires an ASCII operating-system temporary directory without spaces.")
        yield path


def synthetic_resources(tmp_path, monkeypatch):
    source = tmp_path / "Mô hình có khoảng trắng"
    config = module.load_segmenter_config()
    for name in config["files"]:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = ("synthetic-runtime:" + name).encode("ascii")
        path.write_bytes(payload)
        config["files"][name] = hashlib.sha256(payload).hexdigest()
    config_path = tmp_path / "segmenter.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    monkeypatch.setattr(module, "_MODEL", None)
    monkeypatch.setattr(module, "_MODEL_ID", None)
    monkeypatch.setattr(module.importlib.metadata, "version", lambda name: "0.1.4")
    return source, config, config_path


def test_segmenter_stages_unsafe_path_without_changing_bytes_or_metadata(
    tmp_path, monkeypatch, safe_temporary_directory
):
    source, config, config_path = synthetic_resources(tmp_path, monkeypatch)
    monkeypatch.setattr(module.tempfile, "gettempdir", lambda: str(safe_temporary_directory))
    staged_paths = []

    class FakeJava:
        javaclass_String = staticmethod(lambda *args: None)

        def __init__(self, *, save_dir, **kwargs):
            # Real pyjnius/Java fails when this classpath contains Unicode or spaces.
            assert save_dir.isascii() and " " not in save_dir
            staged_paths.append(Path(save_dir))

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=FakeJava))
    first = module.Segmenter(config_path, resource_dir=source)
    assert first.resource_dir == source.resolve()
    assert module.resource_metadata(first.config) == module.resource_metadata(config)
    for name in config["files"]:
        assert (staged_paths[0] / name).read_bytes() == (source / name).read_bytes()
    monkeypatch.setattr(module, "_MODEL", None)
    module.Segmenter(config_path, resource_dir=source)
    assert staged_paths[0] == staged_paths[1]


def test_staged_resource_corruption_is_refused_without_overwriting(
    tmp_path, monkeypatch, safe_temporary_directory
):
    source, config, _ = synthetic_resources(tmp_path, monkeypatch)
    # Isolate this deliberately corrupted public-resource fixture in pytest storage.
    monkeypatch.setattr(module.tempfile, "gettempdir", lambda: str(safe_temporary_directory))
    staged = module._jvm_resource_directory(source, config["files"])
    path = staged / "VnCoreNLP-1.2.jar"
    path.write_bytes(b"corrupt synthetic jar")
    with pytest.raises(DataIntegrityError):
        module._jvm_resource_directory(source, config["files"])
    assert path.read_bytes() == b"corrupt synthetic jar"


def test_safe_resource_directory_is_used_in_place_without_staging(monkeypatch, safe_temporary_directory):
    source = safe_temporary_directory / "safe-model"
    source.mkdir()
    assert source.as_posix().isascii() and " " not in source.as_posix()
    monkeypatch.setattr(module.tempfile, "gettempdir", lambda: pytest.fail("Safe paths need no staging."))
    assert module._jvm_resource_directory(source, {}) == source.resolve()


def test_unsafe_temp_root_does_not_silently_change_resource_location(tmp_path, monkeypatch):
    source, config, _ = synthetic_resources(tmp_path, monkeypatch)
    monkeypatch.setattr(module.tempfile, "gettempdir", lambda: str(tmp_path / "temp with spaces"))
    with pytest.raises(RuntimeError, match="ASCII"):
        module._jvm_resource_directory(source, config["files"])
