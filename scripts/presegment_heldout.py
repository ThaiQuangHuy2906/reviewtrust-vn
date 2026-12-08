"""Plan or build the private, label-free E02 held-out/Live/robustness segmentation cache."""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.text.presegment_heldout import build_heldout_cache, heldout_presegment_plan


def main(
    argv: Sequence[str] | None = None,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> int:
    """Default to a data-free plan; segmentation runs only with ``--execute``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/text/presegment_heldout_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--evidence",
        type=Path,
        default=Path("reproducibility/metrics/heldout_presegment.json"),
    )
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not args.execute:
            print(json.dumps(heldout_presegment_plan(args.config), ensure_ascii=False, indent=2))
            return 0
        if args.evidence.exists():
            raise FileExistsError("Held-out pre-segmentation evidence already exists.")
        evidence = build_heldout_cache(
            args.config,
            args.data,
            args.output,
            has_gate=has_gate,
        )
        write_once(args.evidence, json_bytes(evidence))
        print(
            json.dumps(
                {
                    key: evidence[key]
                    for key in (
                        "cache_rows",
                        "rows_by_split",
                        "unique_segmentation_inputs",
                        "cache_sha256",
                        "labels_read",
                        "test_evaluated",
                    )
                },
                ensure_ascii=False,
            )
        )
    except Exception as exc:  # noqa: BLE001 -- Java/third-party errors can contain corpus text.
        print(
            f"Held-out presegment stopped ({type(exc).__name__}); no corpus text was logged.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
