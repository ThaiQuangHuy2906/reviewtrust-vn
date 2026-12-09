"""Plan or run E06 post-Test error analysis from sealed Test-event predictions."""

from __future__ import annotations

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
from reviewtrust.evaluation.error_analysis import (
    ERROR_ANALYSIS_VERSION,
    GUARD_MODELS,
    INSIGHT_MODELS,
    PUBLIC_OUTPUT_PATH,
    run_error_analysis,
)
from reviewtrust.evaluation.test_event import EVENT_PATH, EventError

PRIVATE_CASES_DEFAULT = Path("artifacts/e06/case_candidates.json")


def main(argv: Sequence[str] | None = None) -> int:
    """Default to a read-free plan; reading sealed Test predictions is explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path for public E06 aggregates.")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Compute E06 aggregates from the sealed production Test event without re-running models.",
    )
    parser.add_argument(
        "--private-cases",
        action="store_true",
        help="Also write redacted local-only inspection candidates to artifacts/e06/case_candidates.json.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing e06_error_analysis.json output.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    event_dir = root / EVENT_PATH
    output = (root / PUBLIC_OUTPUT_PATH) if args.out is None else args.out
    try:
        if args.execute:
            if root != ROOT.resolve():
                raise EventError("Production E06 analysis must run against the repository checkout supplying this script.")
            if event_dir.resolve() != event_dir:
                raise EventError("The sealed Test event directory must not redirect via a symlink.")
            if output.resolve() != output.absolute():
                raise EventError("The E06 output destination must not redirect via a symlink.")
            private_path = (root / PRIVATE_CASES_DEFAULT) if args.private_cases else None
            if private_path is not None and not private_path.resolve().is_relative_to((root / "artifacts").resolve()):
                raise EventError("Private inspection candidates must stay inside artifacts/.")
            result = run_error_analysis(
                root,
                event_dir,
                output_path=output,
                private_cases_path=private_path,
                allow_synthetic=False,
                overwrite=args.overwrite,
            )
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0

        plan = {
            "status": "plan",
            "task": "E06",
            "version": ERROR_ANALYSIS_VERSION,
            "event_dir": EVENT_PATH.as_posix(),
            "public_output": PUBLIC_OUTPUT_PATH.as_posix(),
            "private_cases_optional": PRIVATE_CASES_DEFAULT.as_posix(),
            "guard_models": list(GUARD_MODELS),
            "insight_models": [name for name, _ in INSIGHT_MODELS],
            "rerun_models": False,
        }
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return 0
    except (EventError, FrozenArtifactError, ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
