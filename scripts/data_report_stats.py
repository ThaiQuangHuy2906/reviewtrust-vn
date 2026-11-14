"""Write new Train-only data-report aggregates; never replace historical evidence."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.report_stats import build_report_statistics


def main() -> int:
    """Run the report supplement with errors that do not disclose private inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("reproducibility/data_report/train_statistics.json"))
    parser.add_argument("--config", type=Path, default=Path("configs/data_report_v1.yaml"))
    args = parser.parse_args()
    try:
        result = build_report_statistics(args.data, args.output, args.config)
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private corpus strings.
        print(f"Report statistics stopped ({type(exc).__name__}); no private inputs logged.", file=sys.stderr)
        return 1
    print(f"Aggregate-only: ViSpamReviews Train {result['vispam']['rows']}; UIT Train {result['uit']['rows']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
