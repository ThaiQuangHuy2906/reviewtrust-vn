"""Generate the registered Train-only aggregate EDA without exporting examples."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.eda import generate_train_eda


def main() -> int:
    """Execute aggregate plots and suppress third-party input-bearing exceptions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    try:
        result = generate_train_eda(args.data)
    except Exception as exc:  # noqa: BLE001 -- third-party errors can include private inputs.
        print(f"Train EDA stopped ({type(exc).__name__}); no private rows were logged.", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "vispam_rows": result["vispam_rows"],
                "uit_rows": result["uit_rows"],
                "figures": len(result["figures"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
