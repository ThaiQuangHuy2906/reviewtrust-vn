"""Plan N03 without fitting, or execute it after recorded G1/GPU checks."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.neural_runner import NeuralRunPending
from reviewtrust.training.screen import ScreenPending, run_screen, screen_plan


def main() -> int:
    """Default to a data-free plan; execution is an explicit, gated operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/neural_screen_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/week7/n03"))
    parser.add_argument("--readiness", type=Path, default=Path("reproducibility/week7/readiness.json"))
    parser.add_argument("--max-new-fits", type=int)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        if args.execute:
            result = run_screen(args.config, args.data, args.output, args.readiness,
                                max_new_fits=args.max_new_fits,
                                progress=lambda item: print(json.dumps(item), flush=True))
            print(json.dumps({key: result[key] for key in (
                "status", "reason", "B_star", "learning_rate", "SD_L0", "total_fits",
                "selection_performed", "new_fits_this_session",
            ) if key in result}))
        else:
            print(json.dumps(screen_plan(args.config), ensure_ascii=False, indent=2))
    except (ScreenPending, NeuralRunPending) as exc:
        print(json.dumps({"status": "pending", "reason": str(exc), "fits_started": 0}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private text.
        print(f"N03 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
