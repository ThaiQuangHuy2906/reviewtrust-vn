"""N17: extract private seed-42 gcv3_product OOF logits for VietTrust-Eval and VietTrust-Anchor."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.eval_oof import extract_eval_oof, load_oof_config


def main() -> int:
    """Check the config by default; extraction is an explicit operation. Nothing row-level is printed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/eval_oof_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/n17"))
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        cfg = load_oof_config(args.config)
        if args.execute:
            result = extract_eval_oof(args.config, args.data, args.output)
            print(json.dumps({key: result[key] for key in ("status", "models", "sets", "temperature_applied")}))
        else:
            print(json.dumps({"version": "eval_oof_plan_v1", "seed": cfg["seed"], "models": ["M4", "M5"],
                              "sets": ["eval", "anchor"], "data_loaded": False}, indent=2))
    except Exception as exc:  # noqa: BLE001 -- errors can contain private text.
        print(f"N17 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
