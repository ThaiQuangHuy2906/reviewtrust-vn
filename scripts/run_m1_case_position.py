"""Run the separate D-79 A/B/C Train study without changing a delivered bundle."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.case_position import run_position_study


def main() -> int:
    """Print aggregate progress and redact private third-party exception payloads."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/experiments/m1_case_position_v1"))
    parser.add_argument("--control", type=Path, help="A new or archived private D-78 study to reproduce.")
    args = parser.parse_args()
    try:
        run_position_study(args.data, args.output, control=args.control)
    except Exception as exc:  # noqa: BLE001 -- do not print private review inputs.
        print(f"Case-position study stopped ({type(exc).__name__}); no private rows were logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
