"""Run only the registered UIT Train/Dev baselines, preserving private artifacts."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.errors import DataIntegrityError
from reviewtrust.insight.i1 import UnresolvedTie
from reviewtrust.insight.run import run_baselines
from reviewtrust.paths import data_root


def main() -> None:
    """Print aggregate scores only; suppress third-party exceptions with corpus text."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=data_root())
    parser.add_argument("--config", type=Path, default=Path("configs/insight/baselines_v4.yaml"))
    parser.add_argument("--run-dir", type=Path, default=Path("artifacts/insight/baselines_v4"))
    parser.add_argument("--report", type=Path, default=Path("reproducibility/metrics/insight_dev.json"))
    args = parser.parse_args()
    try:
        result = run_baselines(args.data_dir, args.run_dir, args.report, config_path=args.config)
    except Exception as exc:  # noqa: BLE001 -- Third-party exceptions can disclose corpus text.
        reason = (
            "Output exists; choose new --run-dir and --report paths."
            if isinstance(exc, FileExistsError)
            else "Required file is missing; check configured resource paths."
            if isinstance(exc, FileNotFoundError)
            else "Fingerprint mismatch; stop and retain the evidence."
            if isinstance(exc, DataIntegrityError)
            else "Threshold tie is unresolved in the specification; an owner decision is required."
            if isinstance(exc, UnresolvedTie)
            else "Check configuration, schema, alignment or fit validity."
        )
        parser.exit(1, f"ReviewInsight stopped ({type(exc).__name__}). {reason}\n")
    print(
        json.dumps(
            {
                "selection": result["selection"],
                "candidate_count": result["candidate_count"],
                "metrics": {k: v.get("pair_micro_f1", v.get("status")) for k, v in result["metrics"].items()},
            }
        )
    )


if __name__ == "__main__":
    main()
