"""Validate both private calibration files and save aggregate agreement once."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.errors import DataError
from reviewtrust.evaluation.agreement import calibration_agreement, write_calibration_agreement
from reviewtrust.paths import data_root


def main(argv: Sequence[str] | None = None) -> int:
    """Return 2 for pending annotators, 1 for an error, or 0 after scoring."""
    repository = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subset", choices=("calib",))
    parser.add_argument("data", type=Path, nargs="?", default=data_root())
    parser.add_argument("--config", type=Path, default=repository / "configs/annotation.yaml")
    parser.add_argument("--sv1", type=Path, help="Original SV1 annotation JSONL, read only")
    parser.add_argument("--sv2", type=Path, help="Original SV2 annotation JSONL, read only")
    parser.add_argument("--output", type=Path, default=repository / "reproducibility/agreement/calib.json")
    parser.add_argument("--summary", type=Path, default=repository / "reproducibility/agreement.md")
    args = parser.parse_args(argv)
    try:
        report = calibration_agreement(
            args.data, config_path=args.config, sv1_path=args.sv1, sv2_path=args.sv2
        )
        if report["status"] == "pending":
            print("Calibration pending: missing " + ", ".join(report["missing_annotators"]) + ".")
            print("No labels were scored. No result artifacts were created.")
            return 2
        write_calibration_agreement(report, output=args.output, summary=args.summary)
    except (DataError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Agreement failed ({type(error).__name__}). No private values are logged.", file=sys.stderr)
        return 1
    print(f"Calibration scored: {report['sample_size']} comments, two annotators.")
    print(f"Additional round required: {str(report['additional_round_required']).lower()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
