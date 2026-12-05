"""N18: plan, build or summarize the manual spot check of the robustness transforms (Train only)."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.constants import LABELS
from reviewtrust.data.eval_sets import ProtectedRows, exclude_eval_rows
from reviewtrust.data.fingerprints import verify_corpora
from reviewtrust.data.storage import json_bytes
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.robustness import (
    TRANSFORMS,
    load_robustness_config,
    load_teencode,
    spot_check_sample,
    spot_check_sheet,
    summarize_spot_check,
)
from reviewtrust.training.registry import write_matching


def _sample(config: Path, data: Path) -> tuple[dict, list[dict]]:
    cfg = load_robustness_config(config)
    dictionary = load_teencode(config.parent / cfg["teencode_dictionary"])
    verify_corpora(data)
    frame = load_benchmark(data / "raw/vispamdetection")
    if len(frame) != 14284:
        raise ValueError("Unexpected official Train population.")
    # VietTrust-Eval and VietTrust-Anchor rows never appear in a labelled display (AGENTS rule 7).
    shown = exclude_eval_rows(frame, protected=ProtectedRows.from_manifests(data))
    return cfg, spot_check_sample(shown, cfg, dictionary)


def main() -> int:
    """Default to a data-free plan; building and summarizing are explicit operations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/robustness/robustness_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--sheet", type=Path, default=Path("artifacts/n18/spot_check.tsv"))
    parser.add_argument("--evidence", type=Path, default=Path("reproducibility/metrics/robustness_spot_check.json"))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--build", action="store_true")
    action.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    try:
        cfg = load_robustness_config(args.config)
        if args.build:
            _, items = _sample(args.config, args.data)
            write_matching(args.sheet, spot_check_sheet(items, LABELS))
            print(json.dumps({"status": "built", "items": len(items), "sheet": args.sheet.as_posix()}))
        elif args.summarize:
            _, items = _sample(args.config, args.data)
            result = summarize_spot_check(args.sheet.read_bytes(), items, cfg["spot_check_size"])
            evidence = {
                "version": "n18_spot_check_evidence_v1", "task": "N18",
                "scope": "Train only; VietTrust-Eval and VietTrust-Anchor rows excluded. Counts only, no text.",
                "config_sha256": sha256(args.config.read_bytes()).hexdigest(),
                "teencode_dictionary_sha256": cfg["teencode_dictionary_sha256"],
                "transforms": result, "held_out_used": False,
            }
            args.evidence.write_bytes(json_bytes(evidence))
            print(json.dumps({name: result[name]["decision"] for name in TRANSFORMS}))
        else:
            print(json.dumps({"version": "robustness_plan_v1", "status": cfg["status"], "transforms": TRANSFORMS,
                              "spot_check_size": cfg["spot_check_size"], "data_loaded": False}, indent=2))
    except Exception as exc:  # noqa: BLE001 -- errors can contain private review text.
        print(f"N18 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
