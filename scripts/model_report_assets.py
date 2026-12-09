"""Generate the model report's tables, number macros and figures from public metrics only."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.evaluation.model_report import write_assets


def main() -> None:
    """Regenerate every generated file under the model report directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=Path("reproducibility/metrics"))
    parser.add_argument("--output", type=Path, default=Path("docs/reports/model_report"))
    parser.add_argument("--no-figures", action="store_true", help="Write only the LaTeX tables and macros.")
    parser.add_argument("--font", default="Times New Roman", help="Installed font family for the figures.")
    args = parser.parse_args()
    provenance = write_assets(args.metrics, args.output, figures=not args.no_figures, font_family=args.font)
    figures = len(provenance.get("figures_sha256", {}))
    print(f"Wrote {len(provenance['text_outputs_sha256'])} LaTeX files and {figures} figures to {args.output}.")


if __name__ == "__main__":
    main()
