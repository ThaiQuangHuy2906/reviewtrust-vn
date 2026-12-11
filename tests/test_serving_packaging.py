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
from reviewtrust.serving.container import baked_bundle_mode, verify_context

_TRACKED_APP_SOURCES = ("src/reviewtrust/__init__.py", "src/reviewtrust/py.typed", "web/review.html")


def _make_source_tree(root: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    files = {
        "Dockerfile": "FROM test",
        ".dockerignore": "**",
        "requirements.lock": "",
        "requirements-serving.lock": "",
        "scripts/build_bundle.py": "",
        "configs/serving/logging_v1.yaml": "{}",
        "configs/text/segmenter.yaml": "{}",
        "configs/text/tone_v1.yaml": "tone",
        "src/reviewtrust/__init__.py": "",
        "configs/insight/lexicon_v1.yaml": "reviewed",
        "configs/insight/lexicon_v1.yaml.sha256": "digest",
        "configs/relevance/matchgate_v1.yaml": "policy",
        "configs/relevance/product_types_v1.yaml": "types",
        "configs/relevance/product_types_v1.yaml.sha256": "digest",
        "src/reviewtrust/py.typed": "",
        "web/review.html": "hello",
        "models/private/card.json": "{}",
        "models/private/extra-private-file.txt": "no",
        "models/vncorenlp/jar": "resource",
        "data/private.csv": "no",
        ".env": "no",
        "web/hidden.log": "no",
        "web/scratch.js": "ignored source-like file",
        "models/research/weights.npy": "no",
    }
    for relative, text in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    monkeypatch.setattr(packaging, "ROOT", root)
    monkeypatch.setattr(packaging, "tracked_app_sources", lambda _: _TRACKED_APP_SOURCES)
    card: dict[str, object] = {"code": {"source_sha256": packaging.bundle_source_fingerprints(root, _TRACKED_APP_SOURCES)}}
    card_path = root / "models/private/card.json"
    card_path.write_text(json.dumps(card), encoding="utf-8")
    card_path.with_name("manifest.json").write_text(
        json.dumps({"card.json": hashlib.sha256(card_path.read_bytes()).hexdigest()}), encoding="utf-8"
    )
    return card


def test_staged_release_context_copies_only_runtime_inputs_and_rejects_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    card = _make_source_tree(source, monkeypatch)

    calls: list[bool] = []

    def fake_verify(path: Path, *, allow_candidate: bool = False):
        calls.append(allow_candidate)
        if allow_candidate:
            raise AssertionError("Release staging must never allow candidate bundles.")
        manifest_sha = hashlib.sha256((path / "manifest.json").read_bytes()).hexdigest()
        return SimpleNamespace(bundle_id="release12345", card=card, manifest_sha256=manifest_sha)

    monkeypatch.setattr(packaging, "verify_neural_bundle", fake_verify)
    context = tmp_path / "release-context"
    evidence = packaging.stage_context(context, source / "models/private")
    assert calls == [False]
    assert evidence["bundle_id"] == "release12345"
    assert evidence["bundle_mode"] == "release"
    assert baked_bundle_mode(context) == "release"
    assert json.loads((context / "models/runtime/card.json").read_text(encoding="utf-8")) == card
    assert not (context / "models/runtime/extra-private-file.txt").exists()
    assert not (context / "models/vncorenlp").exists()
    assert not (context / "data").exists()
    assert not (context / ".env").exists()
    assert not (context / "web/hidden.log").exists()
    assert not (context / "web/scratch.js").exists()
    verify_context(context)

    with pytest.raises(FileExistsError):
        packaging.stage_context(context, source / "models/private")
    (context / "web/injected.js").write_text("unexpected", encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected runtime"):
        verify_context(context)
    (context / "web/injected.js").unlink()
    (context / "models/runtime/card.json").write_text("corrupted", encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify_context(context)

    def reject_candidate(_path: Path, *, allow_candidate: bool = False):
        raise ValueError("Only an accepted release bundle is permitted.")

    monkeypatch.setattr(packaging, "verify_neural_bundle", reject_candidate)
    with pytest.raises(ValueError, match="accepted release"):
        packaging.stage_context(tmp_path / "rejected", source / "models/private")
    assert not (tmp_path / "rejected").exists()


def test_staged_legacy_context_retains_b11_compatibility_and_detects_corruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    _make_source_tree(source, monkeypatch)
    monkeypatch.setattr(packaging, "load_bundle", lambda _: SimpleNamespace(bundle_id="fixture"))
    config = {
        "resource_dir": "models/vncorenlp",
        "files": {"jar": hashlib.sha256(b"resource").hexdigest()},
        "tone": {"path": "configs/text/tone_v1.yaml", "sha256": hashlib.sha256(b"tone").hexdigest()},
    }
    monkeypatch.setattr(packaging, "load_segmenter_config", lambda _: config)
    context = tmp_path / "legacy-context"
    evidence = packaging.stage_context(context, source / "models/private", mode="legacy")
    assert evidence["bundle_id"] == "fixture"
    assert evidence["bundle_mode"] == "legacy"
    assert baked_bundle_mode(context) == "legacy"
    assert (context / "models/vncorenlp/jar").read_text(encoding="utf-8") == "resource"
    verify_context(context)

    (source / "models/vncorenlp/jar").write_text("corrupted", encoding="utf-8")
    with pytest.raises(ValueError, match="resource hash mismatch"):
        packaging.stage_context(tmp_path / "not-created", source / "models/private", mode="legacy")
    assert not (tmp_path / "not-created").exists()


def test_release_context_rejects_app_source_from_another_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    card = _make_source_tree(source, monkeypatch)
    bundle = source / "models/private"
    manifest_sha = hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest()
    monkeypatch.setattr(
        packaging, "verify_neural_bundle",
        lambda *_, **__: SimpleNamespace(bundle_id="release12345", card=card, manifest_sha256=manifest_sha),
    )
    (source / "web/review.html").write_text("page from a later checkout", encoding="utf-8")

    context = tmp_path / "wrong-release-context"
    with pytest.raises(ValueError, match="source fingerprint"):
        packaging.stage_context(context, source / "models/private")
    assert not context.exists()


@pytest.mark.parametrize("changed", ["manifest", "payload"])
def test_release_context_rejects_bundle_changes_after_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, changed: str,
) -> None:
    source = tmp_path / "source"
    card = _make_source_tree(source, monkeypatch)
    bundle = source / "models/private"
    manifest = bundle / "manifest.json"
    manifest_sha = hashlib.sha256(manifest.read_bytes()).hexdigest()

    def verify_then_change(_path: Path, *, allow_candidate: bool):
        assert not allow_candidate
        if changed == "manifest":
            payloads = json.loads(manifest.read_bytes())
            extra_sha = hashlib.sha256((bundle / "extra-private-file.txt").read_bytes()).hexdigest()
            manifest.write_text(json.dumps({**payloads, "extra-private-file.txt": extra_sha}), encoding="utf-8")
        else:
            (bundle / "card.json").write_text("changed between verification and staging", encoding="utf-8")
        return SimpleNamespace(bundle_id=manifest_sha[:12], manifest_sha256=manifest_sha, card=card)

    monkeypatch.setattr(packaging, "verify_neural_bundle", verify_then_change)
    context = tmp_path / "rejected-context"
    with pytest.raises(ValueError, match="Bundle .* changed"):
        packaging.stage_context(context, bundle)
    assert not (context / "models/runtime/extra-private-file.txt").exists()
    assert not (context / "runtime-manifest.json").exists()


def test_serving_lock_uses_only_registered_pins() -> None:
    root = Path(__file__).resolve().parents[1]
    full = {line for line in (root / "requirements.lock").read_text(encoding="utf-8").splitlines() if "==" in line}
    serving = {
        line for line in (root / "requirements-serving.lock").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith(("#", "--"))
    }
    research_pins = {"filelock==4.2.4", "transformers==5.5.0"}
    assert research_pins <= full
    assert serving - full == {"filelock==4.3.0", "transformers==5.10.2"}  # D-124: serving-only pins
    assert serving.isdisjoint(research_pins)


def test_serving_lock_pins_transitive_runtime_dependencies() -> None:
    """Prevent pip from choosing an unregistered dependency during a container build."""
    root = Path(__file__).resolve().parents[1]
    pins = {
        canonicalize_name(line.split("==")[0])
        for line in (root / "requirements-serving.lock").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith(("#", "--"))
    }
    for package in pins:
        for raw in requires(package) or []:
            dependency = Requirement(raw)
            if dependency.marker is None or dependency.marker.evaluate({"extra": ""}):
                assert canonicalize_name(dependency.name) in pins, f"{package} requires {dependency.name}"
