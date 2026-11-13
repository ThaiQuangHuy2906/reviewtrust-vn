"""Render the data report's vector figures from aggregate JSON, without private data."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.report_figures import render_report_figures


def main() -> None:
    """Render figures to a fresh destination using the project's plotting dependency."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--statistics", type=Path,
                        default=Path("reproducibility/data_report/train_statistics.json"))
    parser.add_argument("--output", type=Path, default=Path("docs/reports/data_report/figures"))
    args = parser.parse_args()
    result = render_report_figures(args.statistics, args.output)
    print(f"Rendered {len(result['figures'])} aggregate figures.")


if __name__ == "__main__":
    main()
