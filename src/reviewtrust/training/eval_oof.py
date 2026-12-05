"""N17: private out-of-fold guard logits for VietTrust-Eval and VietTrust-Anchor (ML_SPEC 17.2).

VietTrust-Eval and VietTrust-Anchor rows are ViSpamReviews Train rows. Their
guard predictions are the seed-42 ``gcv3_product`` out-of-fold logits of M4 (N05)
and M5 (N07): the fold model that scores a row never trained on its product
group. The logits stay unscaled; the runtime temperature exists only after E02.
The arrays are private. The summary has counts and hashes only, because the
annotators must not see model output on these rows before A05 and A06 end.
"""

import re
from hashlib import sha256
from pathlib import Path
from typing import Any, cast

import numpy as np
import yaml
from numpy.typing import NDArray

from reviewtrust.data.eval_sets import load_anchor_manifest, load_eval_manifest
from reviewtrust.data.fingerprints import verify_corpora
from reviewtrust.data.groups import product_groups
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.training.group_cv import _verified_summary
from reviewtrust.training.neural_runner import _resource
from reviewtrust.training.registry import code_identity, save_predictions, verify_predictions, write_matching
from reviewtrust.training.screen import _read_verified, _recover_result, _write_result

_FIELDS = {"version", "seed", "m4_dir", "m4_summary_sha256", "m5_dir", "m5_summary_sha256"}
_SETS = ("eval", "anchor")
_TRAIN_ROWS = 14284  # DATA_SPEC: official ViSpamReviews Train


def load_oof_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N17 extraction (seed 42, both guard models)."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS or cfg["version"] != "eval_oof_v1" or cfg["seed"] != 42:
        raise ValueError("Expected the complete eval_oof_v1 config with seed 42.")
    for model in ("m4", "m5"):
        digest, directory = cfg[f"{model}_summary_sha256"], cfg[f"{model}_dir"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("N17 requires the SHA-256 of the N05 and N07 summaries.")
        if not isinstance(directory, str) or not directory.strip():
            raise ValueError("N17 requires explicit N05 and N07 directories.")
    return cast(dict[str, Any], cfg)


def _seed42_folds(config: Path, cfg: dict[str, Any]) -> dict[str, tuple[Path, list[dict[str, Any]]]]:
    n05 = _verified_summary(_resource(config, cfg["m4_dir"]), cfg["m4_summary_sha256"], "N05")
    n07 = _verified_summary(_resource(config, cfg["m5_dir"]), cfg["m5_summary_sha256"], "N07")
    if (n05.get("status"), n05.get("task"), n05.get("manifest")) != ("complete", "N05", "gcv3_product"):
        raise ValueError("The N05 summary is not the complete M4 gcv3_product run.")
    if n07.get("status") != "complete" or "gcv3_product" not in n07:
        raise ValueError("The N07 summary is not the complete M5 run.")
    return {
        "M4": (_resource(config, cfg["m4_dir"]), n05["seeds"][str(cfg["seed"])]["folds"]),
        "M5": (_resource(config, cfg["m5_dir"]), n07["gcv3_product"][str(cfg["seed"])]["folds"]),
    }


def extract_eval_oof(config: Path, data: Path, output: Path) -> dict[str, Any]:
    """Write private seed-42 ``gcv3_product`` OOF logits for both sets and an aggregate summary."""
    cfg = load_oof_config(config)
    sources = _seed42_folds(config, cfg)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "config.yaml").is_file())
    )):
        raise ValueError("N17 output requires a new directory or an existing N17 run.")
    write_matching(output / "config.yaml", config.read_bytes())
    _recover_result(output / "summary.json")
    if (output / "summary.json").exists():
        done = _read_verified(output / "summary.json")
        for run_id, hashes in done["prediction_hashes"].items():
            if verify_predictions(run_id, directory=output / "predictions") != hashes:
                raise ValueError("N17 private predictions differ from their summary.")
        return done
    verify_corpora(data)
    frame = load_benchmark(data / "raw/vispamdetection", with_labels=False)
    if len(frame) != _TRAIN_ROWS:
        raise ValueError("Unexpected official Train population.")
    manifest = load_manifest("gcv3_product", directory=data / "manifests")
    groups = dict(zip(frame["row_id"], product_groups(frame), strict=True))
    folds_of_group: dict[str, set[int]] = {}
    for row_id, group in groups.items():
        folds_of_group.setdefault(group, set()).add(manifest[row_id])
    if any(len(folds) != 1 for folds in folds_of_group.values()):
        raise ValueError("A product group spans gcv3_product folds; the OOF guarantee fails.")
    evaluation = load_eval_manifest(data)
    anchor = load_anchor_manifest(data)
    selected = {"eval": [row["row_id"] for row in evaluation], "anchor": [row["row_id"] for row in anchor]}
    subsets = {row["row_id"]: row["subset"] for row in evaluation}
    if set(selected["eval"]) & set(selected["anchor"]):
        raise ValueError("VietTrust-Eval and VietTrust-Anchor must not share rows.")

    # Verify every source before writing anything, so a failed check leaves no partial output.
    scored: dict[str, dict[str, tuple[int, NDArray[np.float32]]]] = {}
    for model, (directory, folds) in sources.items():
        scored[model] = {}
        for fold, item in enumerate(folds):
            if item["fold"] != fold:
                raise ValueError("Seed-42 fold records are out of order.")
            if verify_predictions(item["run_id"], directory=directory / "predictions") != item["prediction_hashes"]:
                raise ValueError(f"{model} fold predictions differ from their summary.")
            arrays = directory / "predictions" / item["run_id"]
            ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
            logits = np.load(arrays / "logits.npy", allow_pickle=False)
            for row_id, values in zip(ids, logits, strict=True):
                if manifest[row_id] != fold or row_id in scored[model]:
                    raise ValueError(f"{model} scoring rows do not match the frozen gcv3_product folds.")
                scored[model][row_id] = (fold, values)
        if any(row not in scored[model] for name in _SETS for row in selected[name]):
            raise ValueError(f"{model} has no out-of-fold logit for a selected row.")
    counts: dict[str, Any] = {}
    prediction_hashes: dict[str, dict[str, str]] = {}
    for model, rows_of in scored.items():
        for name in _SETS:
            rows = selected[name]
            run_id = f"N17.{model}.gcv3_product.seed{cfg['seed']}.{name}"
            prediction_hashes[run_id] = save_predictions(
                run_id, directory=output / "predictions", row_ids=np.asarray(rows),
                logits=np.stack([rows_of[row][1] for row in rows]).astype(np.float32),
                folds=np.asarray([rows_of[row][0] for row in rows], dtype=np.int64),
            )
            counts.setdefault(name, {"rows": len(rows), "rows_per_fold": [
                sum(rows_of[row][0] == fold for row in rows) for fold in range(3)
            ]})
    counts["eval"]["subsets"] = {subset: sum(value == subset for value in subsets.values())
                                 for subset in sorted(set(subsets.values()))}
    summary: dict[str, Any] = {
        "version": "eval_oof_v1", "status": "complete", "task": "N17", "seed": cfg["seed"],
        "manifest": "gcv3_product", "manifest_sha256": FOLD_HASHES["gcv3_product"], "models": sorted(sources),
        "sets": counts, "prediction_hashes": prediction_hashes,
        "source_summaries_sha256": {"N05": cfg["m4_summary_sha256"], "N07": cfg["m5_summary_sha256"]},
        "config_sha256": sha256(config.read_bytes()).hexdigest(), "temperature_applied": False,
        "product_groups_single_fold": True, "labels_used": False, "held_out_used": False,
        "code_identity": code_identity(),
    }
    _write_result(output / "summary.json", summary)
    return summary
