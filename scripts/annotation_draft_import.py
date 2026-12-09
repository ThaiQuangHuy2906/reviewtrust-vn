"""Assemble checked draft batches into a private Label Studio prediction import."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.annotation_drafts import prediction_tasks
from reviewtrust.data.annotation_io import git_gate, private_path, require_gate
from reviewtrust.data.errors import DataError, SchemaError
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.paths import data_root


def main() -> int:
    """Convert annotations offline without touching original tasks or submissions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=data_root())
    parser.add_argument("--task", choices=("aspect", "type", "match", "spam"), required=True)
    parser.add_argument("--subset", choices=("calib", "test", "live"), required=True)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--batches", type=Path, nargs="+", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        repo = Path(__file__).resolve().parents[1]
        require_gate(args.task, args.subset, lambda tag: git_gate(repo, tag))
        base = args.data / "annotations"
        drafts = private_path(base, base / "llm_drafts")
        output = private_path(drafts, args.output)
        tasks = json.loads(private_path(base, args.tasks).read_text(encoding="utf-8"))
        if not isinstance(tasks, list):
            raise SchemaError("Blind tasks must be a JSON array.")
        batches = [
            json.loads(private_path(drafts, path).read_text(encoding="utf-8")) for path in args.batches
        ]
        predictions = prediction_tasks(tasks, batches, task=args.task, model_version=args.model_version)
        write_once(output, json_bytes(predictions))
    except (DataError, OSError, ValueError, TypeError) as error:
        print(f"Draft import failed ({type(error).__name__}); no private values are logged.", file=sys.stderr)
        return 1
    print(f"Prediction import prepared for {len(predictions)} tasks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
