"""Stage only verified serving artifacts without changing their source bytes."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Literal

import yaml

from reviewtrust.serving.bundle import default_bundle_path, load_bundle
from reviewtrust.serving.release_bundle import verify_neural_bundle
from reviewtrust.text.segment import load_segmenter_config, sha256_file

ROOT = Path(__file__).resolve().parents[3]
BundleMode = Literal["release", "legacy"]
_APP_EXTENSIONS = {
    "src/reviewtrust/": {".py", ".typed"},
    "web/": {".html", ".css", ".js", ".mjs"},
    "web/fonts/": {".woff2"},
}
_APP_EXACT_FILES = frozenset({"web/fonts/OFL-1.1.txt"})
_BUNDLE_SOURCE_FILES = ("scripts/build_bundle.py", "requirements.lock", "requirements-serving.lock")


def _is_app_source(name: str) -> bool:
    if name in _APP_EXACT_FILES:
        return True
    return any(
        name.startswith(prefix) and Path(name).suffix in suffixes
        for prefix, suffixes in _APP_EXTENSIONS.items()
    )


def tracked_app_sources(root: Path) -> tuple[str, ...]:
    """List Git-tracked Python and web assets eligible for the staged application."""
    names = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z", "--", "src/reviewtrust", "web"]
    ).decode("utf-8")
    return tuple(name for name in names.split("\0") if _is_app_source(name))


def bundle_source_fingerprints(root: Path, sources: tuple[str, ...]) -> dict[str, str]:
    """Bind a bundle to its Git-tracked application sources and dependency locks."""
    return {name: sha256_file(root / name) for name in (*sources, *_BUNDLE_SOURCE_FILES)}


def _copy(source: Path, destination: Path, allowed_root: Path) -> None:
    if source.is_symlink() or not source.resolve().is_relative_to(allowed_root.resolve()):
        raise ValueError("Refuse a linked or external build input.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def _stage_legacy_resources(root: Path) -> tuple[dict[str, Any], Path]:
    config_path = root / "configs/text/segmenter.yaml"
    config = load_segmenter_config(config_path)
    resources = (root / config["resource_dir"]).resolve(strict=True)
    for name, expected in config["files"].items():
        path = resources / name
        if not path.resolve().is_relative_to(resources) or path.is_symlink():
            raise ValueError("Invalid segmenter resource path.")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Segmenter resource hash mismatch.")
    tone = root / config["tone"]["path"]
    if hashlib.sha256(tone.read_bytes()).hexdigest() != config["tone"]["sha256"]:
        raise ValueError("Tone resource hash mismatch.")
    return config, resources


def stage_context(
    destination: Path,
    bundle_path: Path | None = None,
    *,
    mode: BundleMode = "release",
) -> dict[str, Any]:
    """Create a new private context; fail on invalid artifacts or an existing path."""
    if mode not in {"release", "legacy"}:
        raise ValueError("Unsupported container bundle mode.")
    sources = tracked_app_sources(ROOT)
    release_fingerprints: dict[str, str] | None = None
    verified_manifest_sha: str | None = None
    if mode == "release":
        raw_path = bundle_path or (Path(env) if (env := os.environ.get("VIETTRUST_BUNDLE")) else None)
        if raw_path is None:
            raise ValueError("A verified G4 release bundle path is required.")
        selected = raw_path.resolve(strict=True)
        verified_release = verify_neural_bundle(selected, allow_candidate=False)
        bundle_id = verified_release.bundle_id
        verified_manifest_sha = verified_release.manifest_sha256
        code = verified_release.card.get("code", {})
        release_fingerprints = bundle_source_fingerprints(ROOT, sources)
        if code.get("source_sha256") != release_fingerprints:
            raise ValueError("Release source fingerprints differ from this checkout.")
        legacy_resources: tuple[dict[str, Any], Path] | None = None
    else:
        selected = (bundle_path or Path(os.environ.get("VIETTRUST_BUNDLE") or default_bundle_path())).resolve(
            strict=True
        )
        legacy_bundle = load_bundle(selected)
        bundle_id = legacy_bundle.bundle_id
        legacy_resources = _stage_legacy_resources(ROOT)

    manifest_bytes = (selected / "manifest.json").read_bytes()
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    if verified_manifest_sha is not None and manifest_sha != verified_manifest_sha:
        raise ValueError("Bundle manifest changed after verification.")
    manifest = json.loads(manifest_bytes)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Build context must be a new directory.")
    destination.mkdir(parents=True)
    for name in (
        "Dockerfile",
        ".dockerignore",
        "requirements-serving.lock",
        "configs/serving/logging_v1.yaml",
        "configs/text/segmenter.yaml",
        "configs/text/tone_v1.yaml",
        "configs/insight/lexicon_v1.yaml",
        "configs/insight/lexicon_v1.yaml.sha256",
        "configs/relevance/matchgate_v1.yaml",
        "configs/relevance/product_types_v1.yaml",
        "configs/relevance/product_types_v1.yaml.sha256",
    ):
        _copy(ROOT / name, destination / name, ROOT)
    for name in sources:
        _copy(ROOT / name, destination / name, ROOT)
    runtime_bundle = destination / "models/runtime"
    for name in manifest:
        _copy(selected / name, runtime_bundle / name, selected)
    (runtime_bundle / "manifest.json").write_bytes(manifest_bytes)
    if legacy_resources is not None:
        config, resources = legacy_resources
        for name in config["files"]:
            _copy(resources / name, destination / "models/vncorenlp" / name, resources)
    (destination / "configs/serving/model_v1.yaml").write_text(
        yaml.safe_dump(
            {
                "version": "g5_release_v1" if mode == "release" else "b04_model_v1",
                "bundle_mode": mode,
                "bundle_path": "models/runtime",
            }
        ),
        encoding="utf-8",
    )
    hashes = {
        path.relative_to(destination).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(destination.rglob("*"))
        if path.is_file()
    }
    if release_fingerprints is not None and any(
        hashes[name] != release_fingerprints[name] for name in (*sources, "requirements-serving.lock")
    ):
        raise ValueError("Release source fingerprints changed while staging the context.")
    if verified_manifest_sha is not None and any(
        hashes[f"models/runtime/{name}"] != digest for name, digest in manifest.items()
    ):
        raise ValueError("Bundle payload changed after verification.")
    (destination / "runtime-manifest.json").write_text(
        json.dumps(hashes, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "bundle_id": bundle_id,
        "bundle_mode": mode,
        "manifest_sha256": manifest_sha,
        "files": len(hashes),
        "predictions_saved": False,
    }
