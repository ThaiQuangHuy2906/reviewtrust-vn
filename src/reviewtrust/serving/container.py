"""Verify the private build context and run one privacy-configured worker."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import urlopen

import uvicorn
import yaml

ROOT = Path(__file__).resolve().parents[3]


def verify_context(root: Path = ROOT) -> None:
    """Reject changed, added or removed files in the baked application tree."""
    manifest = json.loads((root / "runtime-manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not manifest:
        raise ValueError("Invalid runtime manifest.")
    for name, expected in manifest.items():
        target = root / name
        if target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
            raise ValueError("Invalid runtime path.")
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError("Runtime hash mismatch.")
    actual = {
        path.relative_to(root).as_posix()
        for directory in ("src", "configs", "web", "models")
        for path in (root / directory).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    if actual != {name for name in manifest if name.startswith(("src/", "configs/", "web/", "models/"))}:
        raise ValueError("Unexpected runtime files.")


def baked_bundle_mode(root: Path = ROOT) -> str:
    """Read the baked startup profile; reject unknown or missing container modes."""
    config = yaml.safe_load((root / "configs/serving/model_v1.yaml").read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise TypeError("Invalid baked serving configuration.")
    mode = config.get("bundle_mode", "legacy")
    if mode not in {"release", "legacy"}:
        raise ValueError("Unsupported baked bundle mode.")
    return str(mode)


def main() -> None:
    """Use a single worker, PORT and the metadata-only logging config."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--healthcheck", action="store_true")
    args = parser.parse_args()
    port = int(os.environ.get("PORT", "8080"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid PORT.")
    if args.healthcheck:
        with urlopen(f"http://127.0.0.1:{port}/readyz", timeout=4) as response:
            if response.status != 200:
                raise RuntimeError("Service is not ready.")
        return
    verify_context()
    mode = baked_bundle_mode()
    if args.verify_only:
        return
    # A container accepts no external bundle or mode override.
    os.environ["VIETTRUST_BUNDLE"] = str(ROOT / "models/runtime")
    os.environ["VIETTRUST_BUNDLE_MODE"] = mode
    uvicorn.run(
        "reviewtrust.serving.app:create_app",
        factory=True,
        host="0.0.0.0",
        port=port,
        workers=1,
        access_log=False,
        proxy_headers=False,
        log_config=str(ROOT / "configs/serving/logging_v1.yaml"),
    )


if __name__ == "__main__":
    main()
