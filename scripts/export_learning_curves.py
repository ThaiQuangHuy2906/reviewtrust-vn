"""Export public per-epoch learning-curve aggregates from verified private CV fold records."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.evaluation.learning_curves import write_learning_curves


def main() -> None:
    """Read the Git-ignored N03/N05/N07 fold records and write the public aggregate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--metrics", type=Path, default=Path("reproducibility/metrics"))
    parser.add_argument("--output", type=Path, default=Path("reproducibility/metrics/learning_curves.json"))
    args = parser.parse_args()
    document = write_learning_curves(args.root, args.metrics, args.output)
    runs = sum(len(group["runs"]) for group in document["groups"].values())
    print(f"Wrote {runs} verified fold histories in {len(document['groups'])} groups to {args.output}.")


if __name__ == "__main__":
    main()
