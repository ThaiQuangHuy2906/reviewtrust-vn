"""Prepare a private Docker build context from the verified serving bundle."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.serving.packaging import stage_context


def main() -> None:
    """Stage an allow-listed tree without copying corpus or research outputs."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("build/r03-context"))
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--mode", choices=("release", "legacy"), default="release")
    args = parser.parse_args()
    print(json.dumps(stage_context(args.output, args.bundle, mode=args.mode), indent=2))


if __name__ == "__main__":
    main()
