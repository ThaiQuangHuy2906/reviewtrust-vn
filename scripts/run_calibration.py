"""Plan E02, or run ViSpamReviews Dev strictly once in fp32 and fit temperature T."""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.calibration_run import calibration_plan, run_calibration
from reviewtrust.training.neural_runner import NeuralRunPending


def main(
    argv: Sequence[str] | None = None,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> int:
    """Default to a data-free plan; the one-time Dev pass requires ``--execute``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/calibration_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/e02"))
    parser.add_argument(
        "--public-output",
        type=Path,
        default=Path("reproducibility/metrics/calibration.json"),
    )
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not args.execute:
            print(json.dumps(calibration_plan(args.config), ensure_ascii=False, indent=2))
            return 0
        report = run_calibration(
            args.config,
            args.data,
            args.output,
            public_output=args.public_output,
            has_gate=has_gate,
            progress=lambda item: print(json.dumps(item, ensure_ascii=False), flush=True),
        )
        compact = {
            "task": report["task"],
            "dev_rows": report["dev_rows"],
            "test_used": report["test_used"],
            "models": {
                name: {
                    "T": info["calibration"]["T"],
                    "applied": info["calibration"]["applied"],
                    "nll_before": info["calibration"]["nll_before"],
                    "nll_after": info["calibration"]["nll_after"],
                    "brier_before": info["calibration"]["brier_before"],
                    "brier_after": info["calibration"]["brier_after"],
                    "ECE15_top_before": info["calibration"]["ECE15_top_before"],
                    "ECE15_top_after": info["calibration"]["ECE15_top_after"],
                    "ECE15_q_before": info["calibration"]["ECE15_q_before"],
                    "ECE15_q_after": info["calibration"]["ECE15_q_after"],
                    "macro_f1": info["raw"]["macro_f1"],
                }
                for name, info in report["models"].items()
            },
        }
        print(json.dumps(compact, ensure_ascii=False, indent=2))
    except NeuralRunPending as exc:
        print(json.dumps({"status": "pending", "reason": str(exc), "runs_started": 0}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors may contain private text.
        print(f"E02 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
