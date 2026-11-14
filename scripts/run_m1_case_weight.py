"""Run or verify/resume the fixed D-81 Train study; print aggregates only."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.case_weight import run_study


def main() -> int:
    """Keep private third-party input and prediction details out of error output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/experiments/m1_case_weight_v1"))
    args = parser.parse_args()
    try:
        run_study(args.data, args.output)
    except Exception as exc:  # noqa: BLE001 -- protect private corpus values in exceptions.
        print(f"D-81 stopped ({type(exc).__name__}); private values were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
