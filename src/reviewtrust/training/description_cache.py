"""N06: frozen ``B*`` description-window cache for every Train description.

ML_SPEC 6.2/6.3: the description branch of M5 uses the frozen pretrained
``B*`` (same revision) on the selected ``L=254, K=4`` windows. The cache is
built one time on the GPU and verified by hash on each later load. Dev/Test
descriptions are encoded at E02/E03, not here.
"""

import re
from hashlib import sha256
from pathlib import Path
from typing import Any, cast

import torch
import yaml

from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.storage import json_bytes
from reviewtrust.models.backbones import TokenizerAdapter, load_backbone_specs
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.group_cv import _verified_summary
from reviewtrust.training.neural_runner import _description_cache, _require_cuda, _resource
from reviewtrust.training.registry import code_identity, write_matching
from reviewtrust.training.screen import _read_verified, _recover_result, _write_result

_FIELDS = {
    "version", "backbone", "row_reference_dir", "row_reference_summary_sha256", "device",
    "backbones_config", "segmenter_config", "local_files_only",
}
_EXPECTED = {"version": "description_cache_v1", "backbone": "phobert"}
CACHE_MANIFEST = Path("arrays/description-windows/manifest.json")


def load_cache_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N06 cache recipe for ``B*`` (D-101)."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete description_cache_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N06 must cache descriptions with the registered B* (D-101).")
    if not isinstance(cfg["row_reference_summary_sha256"], str) or not re.fullmatch(
        r"[0-9a-f]{64}", cfg["row_reference_summary_sha256"]
    ):
        raise ValueError("N06 requires the SHA-256 of the N03 summary.")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("N06 flags must be booleans.")
    for name in ("device", "backbones_config", "segmenter_config", "row_reference_dir"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N06 requires explicit device, resource and reference paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N06 encoding requires CUDA.")
    return cast(dict[str, Any], cfg)


def cache_plan(config: Path) -> dict[str, Any]:
    """Describe N06 without loading data, tokenizers or models."""
    cfg = load_cache_config(config)
    return {
        "version": "description_cache_plan_v1", "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": cfg["backbone"], "population": "ViSpamReviews Train descriptions",
        "window_policy": {"L": 254, "K": 4, "index_rounding": "half_up"},
        "fits_started": 0, "held_out_used": False,
    }


def build_description_cache(config: Path, data: Path, output: Path) -> dict[str, Any]:
    """Build or verify the frozen ``B*`` window cache and write an aggregate summary."""
    cfg = load_cache_config(config)
    n03 = _verified_summary(_resource(config, cfg["row_reference_dir"]), cfg["row_reference_summary_sha256"], "N03")
    if n03.get("status") != "complete" or n03.get("B_star") != cfg["backbone"]:
        raise ValueError("The N03 summary does not select the registered B*.")
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N06 output requires a new directory or an existing cache identity.")
    _recover_result(output / "summary.json")
    if (output / "summary.json").exists():
        summary = _read_verified(output / "summary.json")
        manifest = output / CACHE_MANIFEST
        if not manifest.is_file() or sha256(manifest.read_bytes()).hexdigest() != summary["cache_manifest_sha256"]:
            raise ValueError("The N06 description cache differs from its summary.")
        return summary
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    segmenter_path = _resource(config, cfg["segmenter_config"])
    spec = load_backbone_specs(specs_path)[cfg["backbone"]]
    frame = prepared_train(data, config_path=segmenter_path)
    tokenizer, tokenizer_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
    identity = {
        "config": cfg, "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone_revision": spec.revision, "tokenizer_files_sha256": tokenizer_hashes,
        "segmenter_config_sha256": sha256(segmenter_path.read_bytes()).hexdigest(),
        "cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "row_reference_summary_sha256": cfg["row_reference_summary_sha256"],
    }
    write_matching(output / "identity.json", json_bytes(identity))
    caches, meta = _description_cache(
        frame, data, output, TokenizerAdapter(tokenizer, cfg["backbone"]), spec, cfg, segmenter_path, device,
    )
    meta = {name: value for name, value in meta.items() if name not in {"setup_seconds", "temporary_for_timing"}}
    summary = {
        "version": "description_cache_v1", "status": "complete", "task": "N06", "backbone": cfg["backbone"],
        "backbone_revision": spec.revision, **meta,
        # _description_cache stops on any description without a content token, so a
        # complete cache means E(x) holds for every Train row (DATA_SPEC 10).
        "train_rows": len(frame), "context_eligible_rows": len(caches),
        "m4_e_required": len(caches) != len(frame),
        "cache_manifest_sha256": sha256((output / CACHE_MANIFEST).read_bytes()).hexdigest(),
        "identity_sha256": sha256(json_bytes(identity)).hexdigest(), "code_identity": code_identity(),
        "held_out_used": False,
    }
    _write_result(output / "summary.json", summary)
    return summary
