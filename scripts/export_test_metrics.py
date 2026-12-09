"""Plan or export E04 statistics and public aggregate reports from a verified Test event."""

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
from reviewtrust.evaluation.test_event import EVENT_PATH, EventError
from reviewtrust.evaluation.test_event_stats import (
    DEFAULT_ALPHA,
    DEFAULT_BEST_CLASSICAL,
    DEFAULT_REPLICATES,
    DEFAULT_SEED,
    EXCLUDED_PRIVATE_OUTPUTS,
    PUBLIC_EXPORT_FILES,
    PUBLIC_OUTPUT_DIR,
    export_public_test_metrics,
)


def _overlaps(left: Path, right: Path) -> bool:
    a, b = left.resolve(), right.resolve()
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def main(argv: Sequence[str] | None = None) -> int:
    """Default to a read-free plan; computing or exporting Test summaries is explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=None, help="Destination directory for aggregate JSON files.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="Export verified production Test aggregates once.")
    mode.add_argument(
        "--synthetic-event",
        type=Path,
        metavar="DIR",
        help="Export aggregates from an isolated synthetic event directory.",
    )
    parser.add_argument("--replicates", type=int, default=None, help="Bootstrap replicates (synthetic mode only).")
    parser.add_argument("--seed", type=int, default=None, help="Bootstrap RNG seed (synthetic mode only).")
    parser.add_argument(
        "--best-classical",
        type=str,
        default=None,
        help="Registered classical baseline for C1 (synthetic mode only).",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    prod_event = root / EVENT_PATH
    prod_output = root / PUBLIC_OUTPUT_DIR
    try:
        if args.execute:
            if root != ROOT.resolve():
                raise EventError("Production export must run against the repository checkout supplying this script.")
            if any(value is not None for value in (args.replicates, args.seed, args.best_classical)):
                raise EventError("Production E04 export uses the frozen ML_SPEC §12.1 bootstrap settings.")
            destination = prod_output if args.out is None else args.out
            if prod_event.resolve() != prod_event:
                raise EventError("The private Test event directory must not redirect to another location.")
            if destination.resolve() != destination.absolute():
                raise EventError("The public export destination must not redirect via a symlink.")
            manifest = export_public_test_metrics(
                prod_event,
                destination,
                root=root,
                best_classical=DEFAULT_BEST_CLASSICAL,
                replicates=DEFAULT_REPLICATES,
                seed=DEFAULT_SEED,
                alpha=DEFAULT_ALPHA,
                allow_synthetic=False,
            )
        elif args.synthetic_event is not None:
            if args.out is None:
                raise EventError("Synthetic export requires an explicit --out directory.")
            if (
                _overlaps(args.synthetic_event, prod_event)
                or _overlaps(args.synthetic_event, prod_output)
                or _overlaps(args.out, prod_event)
                or _overlaps(args.out, prod_output)
            ):
                raise EventError("Synthetic export paths must stay separate from production Test directories.")
            manifest = export_public_test_metrics(
                args.synthetic_event,
                args.out,
                root=None,
                best_classical=DEFAULT_BEST_CLASSICAL if args.best_classical is None else args.best_classical,
                replicates=DEFAULT_REPLICATES if args.replicates is None else args.replicates,
                seed=DEFAULT_SEED if args.seed is None else args.seed,
                alpha=DEFAULT_ALPHA,
                allow_synthetic=True,
            )
            destination = args.out
        else:
            result = {
                "status": "plan",
                "event_dir": EVENT_PATH.as_posix(),
                "output_dir": PUBLIC_OUTPUT_DIR.as_posix(),
                "outputs": sorted(PUBLIC_EXPORT_FILES),
                "excluded_private_outputs": list(EXCLUDED_PRIVATE_OUTPUTS),
                "settings": {
                    "best_classical": DEFAULT_BEST_CLASSICAL,
                    "replicates": DEFAULT_REPLICATES,
                    "seed": DEFAULT_SEED,
                    "alpha": DEFAULT_ALPHA,
                },
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
    except (EventError, FrozenArtifactError, TypeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 -- Third-party exceptions can expose private strings.
        print(f"Test metric export stopped ({type(exc).__name__}).", file=sys.stderr)
        return 1

    summary = {
        "status": "exported",
        "event_mode": manifest["event_mode"],
        "output_dir": destination.resolve().as_posix(),
        "event_receipt_sha256": manifest["event_receipt_sha256"],
        "exported_files_sha256": manifest["exported_files_sha256"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
