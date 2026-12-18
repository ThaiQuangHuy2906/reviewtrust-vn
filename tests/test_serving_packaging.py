"""Build context integrity without private models, Java or a Docker daemon."""

import hashlib
import json
import re
import subprocess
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


def _extract_css_font_paths(fonts_css: str) -> list[str]:
    return re.findall(r'url\("/(fonts/[^"]+\.woff2)"\)', fonts_css)


def test_tracked_app_sources_includes_all_web_fonts_referenced_by_css() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    css_fonts = _extract_css_font_paths((repo_root / "web/css/fonts.css").read_text(encoding="utf-8"))
    assert len(css_fonts) == 22

    sources = set(packaging.tracked_app_sources(repo_root))
    expected_fonts = {f"web/{rel}" for rel in css_fonts}
    actual_fonts = {name for name in sources if name.startswith("web/fonts/") and name.endswith(".woff2")}
    assert actual_fonts == expected_fonts
    assert "web/css/fonts.css" in sources
    assert "web/fonts/OFL-1.1.txt" in sources


def test_tracked_app_sources_allows_font_license_and_rejects_disallowed_files(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)

    tracked_files: dict[str, bytes] = {
        "src/reviewtrust/__init__.py": b"",
        "src/reviewtrust/py.typed": b"",
        "web/index.html": b"<!doctype html>",
        "web/css/fonts.css": b'@font-face { src: url("/fonts/sample.woff2") format("woff2"); }\n',
        "web/fonts/sample.woff2": b"wOF2sample",
        "web/fonts/OFL-1.1.txt": b"SIL OPEN FONT LICENSE Version 1.1\n",
        "web/hidden.log": b"no",
        "web/notes.txt": b"no",
        "web/fonts/notes.txt": b"no",
        "web/fonts/evil.exe": b"no",
        "web/rogue.woff2": b"wOF2rogue",
        ".env": b"SECRET=1",
        "data/raw.csv": b"a,b\n",
    }
    for rel, payload in tracked_files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)

    # Untracked assets must never enter tracked_app_sources even if their extension is allowed.
    (repo / "web/fonts/untracked.woff2").write_bytes(b"wOF2untracked")
    (repo / "web/untracked.js").write_text("console.log('x');", encoding="utf-8")

    selected = set(packaging.tracked_app_sources(repo))
    assert selected == {
        "src/reviewtrust/__init__.py",
        "src/reviewtrust/py.typed",
        "web/index.html",
        "web/css/fonts.css",
        "web/fonts/sample.woff2",
        "web/fonts/OFL-1.1.txt",
    }


def test_stage_context_stages_web_fonts_license_and_resolves_fonts_css(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    source = tmp_path / "source"
    source.mkdir()
    subprocess.run(["git", "init", "-q", str(source)], check=True)

    base_files = {
        "Dockerfile": "FROM test",
        ".dockerignore": (repo_root / ".dockerignore").read_text(encoding="utf-8"),
        "requirements.lock": "",
        "requirements-serving.lock": "",
        "scripts/build_bundle.py": "",
        "configs/serving/logging_v1.yaml": "{}",
        "configs/text/segmenter.yaml": "{}",
        "configs/text/tone_v1.yaml": "tone",
        "configs/insight/lexicon_v1.yaml": "reviewed",
        "configs/insight/lexicon_v1.yaml.sha256": "digest",
        "configs/relevance/matchgate_v1.yaml": "policy",
        "configs/relevance/product_types_v1.yaml": "types",
        "configs/relevance/product_types_v1.yaml.sha256": "digest",
        "src/reviewtrust/__init__.py": "",
        "src/reviewtrust/py.typed": "",
        "web/review.html": "hello",
        "web/hidden.log": "no",
        "web/notes.txt": "no",
        "web/fonts/evil.exe": "no",
        ".env": "no",
        "data/private.csv": "no",
    }
    for rel, text in base_files.items():
        target = source / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    fonts_css_text = (repo_root / "web/css/fonts.css").read_text(encoding="utf-8")
    css_target = source / "web/css/fonts.css"
    css_target.parent.mkdir(parents=True, exist_ok=True)
    css_target.write_text(fonts_css_text, encoding="utf-8")

    css_font_paths = _extract_css_font_paths(fonts_css_text)
    assert len(css_font_paths) == 22
    for rel in css_font_paths:
        src_font = repo_root / "web" / rel
        dst_font = source / "web" / rel
        dst_font.parent.mkdir(parents=True, exist_ok=True)
        dst_font.write_bytes(src_font.read_bytes())

    license_src = repo_root / "web/fonts/OFL-1.1.txt"
    (source / "web/fonts/OFL-1.1.txt").write_bytes(license_src.read_bytes())

    subprocess.run(["git", "-C", str(source), "add", "-A"], check=True)

    sources = packaging.tracked_app_sources(source)
    card: dict[str, object] = {"code": {"source_sha256": packaging.bundle_source_fingerprints(source, sources)}}
    card_path = source / "models/private/card.json"
    card_path.parent.mkdir(parents=True, exist_ok=True)
    card_path.write_text(json.dumps(card), encoding="utf-8")
    manifest_path = card_path.with_name("manifest.json")
    manifest_path.write_text(
        json.dumps({"card.json": hashlib.sha256(card_path.read_bytes()).hexdigest()}), encoding="utf-8"
    )
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    monkeypatch.setattr(packaging, "ROOT", source)
    monkeypatch.setattr(
        packaging,
        "verify_neural_bundle",
        lambda *_args, **_kwargs: SimpleNamespace(bundle_id="releasefonts", card=card, manifest_sha256=manifest_sha),
    )

    context = tmp_path / "release-fonts-context"
    packaging.stage_context(context, source / "models/private")
    verify_context(context)

    runtime_manifest = json.loads((context / "runtime-manifest.json").read_text(encoding="utf-8"))
    staged_css = (context / "web/css/fonts.css").read_text(encoding="utf-8")
    for rel in _extract_css_font_paths(staged_css):
        staged_font = context / "web" / rel
        assert staged_font.is_file(), f"Missing staged font: {rel}"
        assert staged_font.read_bytes()[:4] == b"wOF2"
        assert runtime_manifest[f"web/{rel}"] == hashlib.sha256(staged_font.read_bytes()).hexdigest()

    staged_license = context / "web/fonts/OFL-1.1.txt"
    assert staged_license.is_file()
    assert runtime_manifest["web/fonts/OFL-1.1.txt"] == hashlib.sha256(staged_license.read_bytes()).hexdigest()

    for forbidden in ("web/hidden.log", "web/notes.txt", "web/fonts/evil.exe", ".env", "data"):
        assert not (context / forbidden).exists()


def test_dockerignore_allows_web_fonts_and_license_narrowly() -> None:
    root = Path(__file__).resolve().parents[1]
    entries = {
        line.strip()
        for line in (root / ".dockerignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    assert "!web/fonts/*.woff2" in entries
    assert "!web/fonts/OFL-1.1.txt" in entries
    assert "!web/**/*" not in entries
    assert "!**/*.txt" not in entries
    assert "!web/**/*.txt" not in entries
