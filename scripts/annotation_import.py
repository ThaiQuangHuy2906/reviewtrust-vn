"""Import a Label Studio JSON export without overwriting an earlier label file."""

import argparse
import hashlib
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.annotation_io import (
    build_items,
    git_gate,
    import_annotations,
    load_annotation_config,
    private_path,
    require_gate,
    smoke_items,
    to_tasks,
)
from reviewtrust.data.errors import DataError
from reviewtrust.data.storage import write_once
from reviewtrust.paths import data_root


def main(
    argv: Sequence[str] | None = None,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> int:
    """Check the full export and its private sidecar before writing any labels."""
    repository = Path(__file__).resolve().parents[1]
    gate_check = (lambda tag: git_gate(repository, tag)) if has_gate is None else has_gate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, choices=("aspect", "match", "type", "spam"))
    parser.add_argument("--subset", required=True, choices=("calib", "dev", "test", "live"))
    parser.add_argument("--annotator", required=True, choices=("SV1", "SV2"))
    parser.add_argument("--input", type=Path, required=True, help="Label Studio JSON export")
    parser.add_argument(
        "--offset-unit",
        choices=("utf16", "codepoint"),
        default="utf16",
        help="Declared source span unit; the verified Label Studio 1.23.2 UI uses codepoint",
    )
    parser.add_argument("--bundle", type=Path, required=True, help="Original private annotation bundle")
    parser.add_argument("--data", type=Path, default=data_root())
    parser.add_argument("--config", type=Path, default=repository / "configs/annotation.yaml")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        require_gate(args.task, args.subset, gate_check)
        bundle = private_path(args.data, args.bundle)
        sidecar = json.loads((bundle / "items.json").read_text(encoding="utf-8"))
        if any(sidecar.get(key) != getattr(args, key) for key in ("task", "subset", "annotator")):
            raise DataError("Bundle does not match this task, subset and annotator.")
        xml = (bundle / "label_config.xml").read_bytes()
        if hashlib.sha256(xml).hexdigest() != sidecar.get("xml_sha256"):
            raise DataError("Annotation interface changed after export.")
        tasks = json.loads((bundle / "tasks.json").read_text(encoding="utf-8"))
        config = load_annotation_config(args.config)
        originals = (
            smoke_items()
            if sidecar.get("synthetic")
            else build_items(
                args.task,
                args.subset,
                args.data,
                config,
            )
        )
        identities = {str(index + 1): item.identity for index, item in enumerate(originals)}
        if tasks != to_tasks(originals) or identities != sidecar.get("items"):
            raise DataError("Bundle no longer matches the frozen source and configured sampler.")
        exported = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(exported, list) or not all(isinstance(task, dict) for task in exported):
            raise DataError("Expected a Label Studio task array.")
        records = import_annotations(exported, tasks, sidecar, config, offset_unit=args.offset_unit)
        subset = "smoke" if sidecar.get("synthetic") else args.subset
        prefixes = {"aspect": "", "match": "match_", "type": "products_", "spam": ""}
        name = f"{prefixes[args.task]}{subset}.{args.annotator}.jsonl"
        output = private_path(args.data, args.output or args.data / "annotations" / name)
        encoded = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records).encode("utf-8")
        write_once(output, encoded)
    except (DataError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Import failed ({type(error).__name__}); no annotation text is logged.", file=sys.stderr)
        return 1
    print(f"Import complete: {len(records)} records. Private labels: {output}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
