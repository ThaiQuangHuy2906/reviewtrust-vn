"""Check saved Goal 1 tasks without refitting or printing corpus content."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.insight.audit import TASKS, check_goal1
from reviewtrust.paths import data_root


def main() -> None:
    """Print only aggregate acceptance checks and optionally save new evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("artifacts/insight/baselines_v4_r1"))
    parser.add_argument("--data-dir", type=Path, default=data_root())
    parser.add_argument("--task", choices=(*TASKS, "all"), default="all")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = check_goal1(args.run_dir, args.data_dir, task=args.task)
        if args.output is not None:
            write_once(args.output, json_bytes(result))
    except Exception as exc:  # noqa: BLE001 -- Validation errors must not display private input.
        parser.exit(1, f"Goal 1 check failed ({type(exc).__name__}); no private values logged.\n")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
