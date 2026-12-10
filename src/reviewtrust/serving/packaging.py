"""Stage only verified serving artifacts without changing their source bytes."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any, Literal

import yaml

from reviewtrust.serving.bundle import default_bundle_path, load_bundle
from reviewtrust.serving.release_bundle import verify_neural_bundle
from reviewtrust.text.segment import load_segmenter_config

ROOT = Path(__file__).resolve().parents[3]
BundleMode = Literal["release", "legacy"]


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
    if mode == "release":
        raw_path = bundle_path or (Path(env) if (env := os.environ.get("VIETTRUST_BUNDLE")) else None)
        if raw_path is None:
            raise ValueError("A verified G4 release bundle path is required.")
        selected = raw_path.resolve(strict=True)
        verified_release = verify_neural_bundle(selected, allow_candidate=False)
        bundle_id = verified_release.bundle_id
        legacy_resources: tuple[dict[str, Any], Path] | None = None
    else:
        selected = (bundle_path or Path(os.environ.get("VIETTRUST_BUNDLE") or default_bundle_path())).resolve(
            strict=True
        )
        legacy_bundle = load_bundle(selected)
        bundle_id = legacy_bundle.bundle_id
        legacy_resources = _stage_legacy_resources(ROOT)

    manifest = json.loads((selected / "manifest.json").read_text(encoding="utf-8"))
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
    for directory, suffixes in (
        ("src/reviewtrust", {".py", ".typed"}),
        ("web", {".html", ".css", ".js", ".mjs"}),
    ):
        for path in (ROOT / directory).rglob("*"):
            if path.is_file() and path.suffix in suffixes:
                _copy(path, destination / path.relative_to(ROOT), ROOT)
    for name in ("manifest.json", *manifest):
        _copy(selected / name, destination / "models/runtime" / name, selected)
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
    (destination / "runtime-manifest.json").write_text(
        json.dumps(hashes, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "bundle_id": bundle_id,
        "bundle_mode": mode,
        "manifest_sha256": hashlib.sha256((selected / "manifest.json").read_bytes()).hexdigest(),
        "files": len(hashes),
        "predictions_saved": False,
    }
