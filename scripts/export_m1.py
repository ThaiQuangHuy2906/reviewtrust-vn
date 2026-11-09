"""Prepare the private uncalibrated M1 handoff after the Train-only study."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.handoff import prepare_m1_handoff


def main() -> int:
    """Print only artifact status; third-party exception text may contain private inputs."""
    try:
        report = prepare_m1_handoff(Path(__file__).resolve().parents[1])
    except Exception as exc:  # noqa: BLE001 -- protect private inputs in estimator errors.
        print(f"M1 handoff stopped ({type(exc).__name__}).", file=sys.stderr)
        return 1
    print(f"M1 handoff ready: {report['train_rows']} Train rows, C={report['C']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
