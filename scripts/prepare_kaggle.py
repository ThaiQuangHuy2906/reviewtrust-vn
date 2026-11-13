"""Prepare two local private archives; no Kaggle account mutation occurs."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.kaggle import prepare_kaggle


def main() -> int:
    """Validate package identity and return aggregate packaging evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/week6/kaggle"))
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--profile", choices=("all", "screen"), default="all")
    args = parser.parse_args()
    try:
        code_paths = None
        if args.profile == "screen":
            code_paths = [Path(name) for name in (
                "configs/neural_screen_v1.yaml", "configs/backbones.yaml",
                "configs/text/segmenter.yaml", "configs/text/tone_v1.yaml",
                "reproducibility/week7/readiness.json", "reproducibility/week7/context_audit.json",
                "notebooks/kaggle_backbone_screen.ipynb",
            )]
        report = prepare_kaggle(Path.cwd(), directory=args.output, wheel_path=args.wheel, code_paths=code_paths)
    except Exception as exc:  # noqa: BLE001 -- no private data in third-party errors.
        print(
            f"Kaggle packaging stopped ({type(exc).__name__}); no private rows were logged.", file=sys.stderr
        )
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
