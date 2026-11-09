"""Run the registered Train-only B02/B03 study; log aggregates only."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.classical import run_classical_screen


def main() -> int:
    """Keep exceptions from third-party estimators away from corpus text logs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("reproducibility/metrics/classical_cv.json"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts/week6/classical"))
    args = parser.parse_args()
    try:
        run_classical_screen(args.data, output=args.output, artifacts=args.artifacts)
    except Exception as exc:  # noqa: BLE001 -- third-party errors can include private inputs.
        print(
            f"Classical study stopped ({type(exc).__name__}); no private rows were logged.", file=sys.stderr
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
