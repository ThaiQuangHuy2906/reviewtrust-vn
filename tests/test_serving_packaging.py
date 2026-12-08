"""Build context integrity without private models, Java or a Docker daemon."""

import hashlib
import json
from importlib.metadata import requires
from pathlib import Path
from types import SimpleNamespace

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from reviewtrust.serving import packaging
from reviewtrust.serving.container import verify_context


def test_staged_context_copies_only_runtime_inputs_and_detects_corruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    files = {
        "Dockerfile": "FROM test", ".dockerignore": "**", "requirements-serving.lock": "",
        "configs/serving/logging_v1.yaml": "{}", "configs/text/segmenter.yaml": "{}",
        "configs/text/tone_v1.yaml": "tone", "src/reviewtrust/__init__.py": "",
        "configs/insight/lexicon_v1.yaml": "reviewed", "configs/insight/lexicon_v1.yaml.sha256": "digest",
        "configs/relevance/matchgate_v1.yaml": "policy", "configs/relevance/product_types_v1.yaml": "types",
        "configs/relevance/product_types_v1.yaml.sha256": "digest",
        "src/reviewtrust/py.typed": "", "web/review.html": "hello",
        "models/private/manifest.json": json.dumps({"card.json": "unused-by-test-loader"}),
        "models/private/card.json": "{}", "models/private/extra-private-file.txt": "no",
        "models/vncorenlp/jar": "resource", "data/private.csv": "no",
        ".env": "no", "web/hidden.log": "no", "models/research/weights.npy": "no",
    }
    for relative, text in files.items():
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    monkeypatch.setattr(packaging, "ROOT", source)
    monkeypatch.setattr(packaging, "load_bundle", lambda _: SimpleNamespace(bundle_id="fixture"))
    config = {
        "resource_dir": "models/vncorenlp", "files": {"jar": hashlib.sha256(b"resource").hexdigest()},
        "tone": {"path": "configs/text/tone_v1.yaml", "sha256": hashlib.sha256(b"tone").hexdigest()},
    }
    monkeypatch.setattr(packaging, "load_segmenter_config", lambda _: config)
    context = tmp_path / "context"
    evidence = packaging.stage_context(context, source / "models/private")
    assert evidence["bundle_id"] == "fixture"
    assert (context / "models/runtime/card.json").read_text() == "{}"
    assert (context / "configs/relevance/matchgate_v1.yaml").read_text() == "policy"
    assert not (context / "models/runtime/extra-private-file.txt").exists()
    assert not (context / "data").exists()
    assert not (context / ".env").exists()
    assert not (context / "web/hidden.log").exists()
    verify_context(context)
    with pytest.raises(FileExistsError):
        packaging.stage_context(context, source / "models/private")
    (context / "web/injected.js").write_text("unexpected")
    with pytest.raises(ValueError, match="Unexpected runtime"):
        verify_context(context)
    (context / "web/injected.js").unlink()
    (context / "models/runtime/card.json").write_text("corrupted")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify_context(context)
    (source / "models/vncorenlp/jar").write_text("corrupted")
    with pytest.raises(ValueError, match="resource hash mismatch"):
        packaging.stage_context(tmp_path / "not-created", source / "models/private")
    assert not (tmp_path / "not-created").exists()


def test_serving_lock_uses_only_registered_pins() -> None:
    root = Path(__file__).resolve().parents[1]
    full = {line for line in (root / "requirements.lock").read_text().splitlines() if "==" in line}
    for line in (root / "requirements-serving.lock").read_text().splitlines():
        if line and not line.startswith(("#", "--")):
            assert line in full


def test_serving_lock_pins_transitive_runtime_dependencies() -> None:
    """Prevent pip from choosing an unregistered dependency during a container build."""
    root = Path(__file__).resolve().parents[1]
    pins = {
        canonicalize_name(line.split("==")[0])
        for line in (root / "requirements-serving.lock").read_text().splitlines()
        if line and not line.startswith(("#", "--"))
    }
    for package in pins:
        for raw in requires(package) or []:
            dependency = Requirement(raw)
            if dependency.marker is None or dependency.marker.evaluate({"extra": ""}):
                assert canonicalize_name(dependency.name) in pins, f"{package} requires {dependency.name}"
