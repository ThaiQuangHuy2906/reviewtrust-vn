"""Prepare a private B11 Docker build context from the selected serving artifact."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.serving.packaging import stage_context


def main() -> None:
    """Stage an allow-listed tree without copying corpus or research outputs."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("build/b11-context"))
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    print(json.dumps(stage_context(args.output, args.bundle), indent=2))


if __name__ == "__main__":
    main()
