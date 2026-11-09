"""Run one N01 smoke fold or N02 measured GPU jobs; print aggregate JSON only."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.neural_runner import NeuralRunPending, run_neural_smoke


def main() -> int:
    """Return exit 2 for pending CUDA setup and avoid logging private exception text."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/neural_smoke_v1.yaml"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("smoke", "timing"), default="smoke")
    args = parser.parse_args()
    try:
        summary = run_neural_smoke(args.config, args.data, args.output, args.mode)
    except NeuralRunPending:
        print(json.dumps({"status": "pending", "reason": "CUDA_REQUIRED", "gpu_run_completed": False}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private request text.
        print(f"Neural run stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
