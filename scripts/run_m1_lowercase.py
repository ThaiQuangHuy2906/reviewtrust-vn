"""Run D-78 on Train only. Print aggregates and keep private OOF under artifacts."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.lowercase import run_lowercase_study


def main() -> int:
    """Keep corpus text out of exception output and refuse artifact overwrites."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--baseline", type=Path, default=Path("models/baseline_m1_week6"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/experiments/m1_lowercase_v1"))
    args = parser.parse_args()
    try:
        result = run_lowercase_study(args.data, args.output, baseline_dir=args.baseline)
    except Exception as exc:  # noqa: BLE001 -- third-party errors can disclose private rows.
        print(f"Lowercase study stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    for report in result["results"]:
        print(report["manifest"], {key: model["original"]["macro_f1"] for key, model in report["models"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
