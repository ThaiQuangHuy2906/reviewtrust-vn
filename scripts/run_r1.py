"""Plan N09 (R1 authors' recipe) without fitting, or execute all three seeds on CUDA."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.neural_runner import NeuralRunPending
from reviewtrust.training.r1 import r1_plan, run_r1


def main() -> int:
    """Default to a data-free plan; execution is an explicit operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/r1_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/n09"))
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        if args.execute:
            result = run_r1(
                args.config,
                args.data,
                args.output,
                progress=lambda item: print(json.dumps(item), flush=True),
            )
            print(json.dumps({
                key: result[key]
                for key in ("status", "total_fits", "dev_macro_f1_mean", "dev_macro_f1_sd", "runtime_seconds_total")
                if key in result
            }))
        else:
            print(json.dumps(r1_plan(args.config), ensure_ascii=False, indent=2))
    except NeuralRunPending as exc:
        print(json.dumps({"status": "pending", "reason": str(exc), "fits_started": 0}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private text.
        print(f"N09 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
