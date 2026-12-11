"""Export blind Label Studio tasks. Use --help for the A02 flag-based CLI."""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.annotation_io import (
    build_items,
    export_bundle,
    git_gate,
    load_annotation_config,
    private_path,
    require_gate,
    smoke_items,
)
from reviewtrust.data.errors import DataError
from reviewtrust.paths import data_root


def main(
    argv: Sequence[str] | None = None,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> int:
    """Validate the gate, then write a private, write-once annotation bundle."""
    repository = Path(__file__).resolve().parents[1]
    gate_check = (lambda tag: git_gate(repository, tag)) if has_gate is None else has_gate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, choices=("aspect", "match", "type", "spam"))
    parser.add_argument("--subset", required=True, choices=("calib", "dev", "test", "live"))
    parser.add_argument("--annotator", required=True, choices=("SV1", "SV2"))
    parser.add_argument("--data", type=Path, default=data_root())
    parser.add_argument("--config", type=Path, default=repository / "configs/annotation.yaml")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--aspect-interface",
        choices=("pairs_v1", "guided_v2"),
        default="pairs_v1",
        help="Aspect UI: legacy pair buttons or a per-span Vietnamese menu",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="Use five self-written sentences; aspect/calib only."
    )
    args = parser.parse_args(argv)
    try:
        require_gate(args.task, args.subset, gate_check)
        if args.smoke and (args.task, args.subset) != ("aspect", "calib"):
            raise DataError("Synthetic checks use aspect/calib only.")
        config = load_annotation_config(args.config)
        items = smoke_items() if args.smoke else build_items(args.task, args.subset, args.data, config)
        name = f"{args.task}_{'smoke' if args.smoke else args.subset}.{args.annotator}"
        output = private_path(args.data, args.output or args.data / "annotations/labelstudio" / name)
        export_bundle(
            items,
            args.task,
            args.subset,
            args.annotator,
            output,
            config,
            aspect_interface=args.aspect_interface,
        )
    except (DataError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Export failed ({type(error).__name__}); no review text is logged.", file=sys.stderr)
        return 1
    print(f"Export complete: {len(items)} items. Private bundle: {output}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
