"""Plan or run the classical and saved-prediction phases of the VietTrust Test event."""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(ROOT / "src"))

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.evaluation.test_event import (
    EVENT_PATH,
    EventError,
    phase_registry,
    rescore_saved_predictions,
    run_production_phase,
    run_synthetic_phase,
)
from reviewtrust.evaluation.test_event_preflight import inspect_prerequisites


def main(argv: Sequence[str] | None = None) -> int:
    """Default to a data-free plan. Preflight, synthetic runs and Test are explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preflight", action="store_true", help="Verify local prerequisites only.")
    mode.add_argument("--synthetic", type=Path, metavar="DIR", help="Record invented classical predictions.")
    mode.add_argument("--synthetic-finalize", type=Path, metavar="DIR", help="Complete a synthetic event.")
    mode.add_argument("--execute", action="store_true", help="Start the real Test event and run CPU models.")
    mode.add_argument("--finalize", action="store_true", help="Replay and seal the real Test event.")
    mode.add_argument("--score-saved", action="store_true", help="Recalculate E03/E07 from saved predictions.")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    exit_code = 0
    try:
        if args.preflight:
            result = inspect_prerequisites(root)
            exit_code = 2 if result["issues"] else 0
        elif args.synthetic is not None:
            result = run_synthetic_phase(root, args.synthetic, "classical")
        elif args.synthetic_finalize is not None:
            result = run_synthetic_phase(root, args.synthetic_finalize, "replay")
        elif args.execute or args.finalize:
            result = run_production_phase(root, "classical" if args.execute else "replay")
        elif args.score_saved:
            result = rescore_saved_predictions(root)
        else:
            result = {
                "status": "plan",
                "output": EVENT_PATH.as_posix(),
                "phases": {name: sorted(files) for name, files in phase_registry().items()},
            }
    except (EventError, FrozenArtifactError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 -- Third-party errors can include private text.
        print(f"Test event stopped ({type(exc).__name__}).", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
