"""Run the label-free D07 Train audit with pinned tokenizers and no model fit."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.context_audit import run_context_audit


def main() -> int:
    """Print only aggregate status; keep third-party private exception text out."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("reproducibility/week7/context_audit.json"))
    parser.add_argument("--local-files-only", action="store_true")
    args = parser.parse_args()
    try:
        result = run_context_audit(args.data, args.output, local_files_only=args.local_files_only)
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private text.
        print(f"D07 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    print(json.dumps({"status": "passed", "rows": result["rows"], "model_fits": 0,
                      "backbones": list(result["backbones"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
