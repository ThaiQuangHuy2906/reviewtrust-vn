"""Plan E01 without fitting, or execute the full-Train refit of the frozen registry."""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.training.neural_runner import NeuralRunPending
from reviewtrust.training.refit import build_public_e01_summary, refit_plan, run_refit


def main(
    argv: Sequence[str] | None = None,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> int:
    """Default to a data-free plan; full-Train fitting requires explicit ``--execute``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/refit_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/e01"))
    parser.add_argument("--part", choices=("all", "classical", "neural"), default="all")
    parser.add_argument("--public-output", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not args.execute:
            print(json.dumps(refit_plan(args.config), ensure_ascii=False, indent=2))
            return 0
        if args.public_output is not None and args.part != "all":
            raise ValueError("--public-output requires --part all.")
        if args.public_output is not None and args.public_output.exists():
            raise FileExistsError("Public E01 summary already exists; keep the recorded file.")
        result = run_refit(
            args.config,
            args.data,
            args.output,
            part=args.part,
            has_gate=has_gate,
            progress=lambda item: print(json.dumps(item, ensure_ascii=False), flush=True),
        )
        if args.public_output is not None and result.get("status") == "complete":
            write_once(args.public_output, json_bytes(build_public_e01_summary(result)))
        summary_line = {
            key: result[key]
            for key in ("status", "part_completed", "totals", "summary_sha256", "held_out_used")
            if key in result
        }
        print(json.dumps(summary_line, ensure_ascii=False))
    except NeuralRunPending as exc:
        print(json.dumps({"status": "pending", "reason": str(exc), "fits_started": 0}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors may contain private text.
        print(f"E01 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
