"""Build a private Label Studio prediction file from finished local batches."""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from annotation_local_drafts import TASKS, _same_draft, plain, validate

from reviewtrust.data.annotation_drafts import prediction_tasks
from reviewtrust.data.errors import DataError, SchemaError
from reviewtrust.data.manifests import canonical_sha256
from reviewtrust.data.storage import json_bytes


def _read(path):
    return json.loads(path.read_bytes())


def ready_predictions(task, tasks, run, provenance):
    """Collect both checked passes and any completed reconciliation."""
    ready_tasks, drafts = [], []
    size = provenance["batch_size"]
    for start in range(0, len(tasks), size):
        name = f"{start:04}.json"
        paths = [run / phase / name for phase in ("pass-1", "pass-2", "reconcile")]
        if not all(path.is_file() for path in paths[:2]):
            continue
        batch = tasks[start:start + size]
        try:
            first, second = [validate(task, batch, _read(path)) for path in paths[:2]]
            changed = {a["item_id"] for a, b in zip(first, second, strict=True) if not _same_draft(a, b)}
            reconciled = {}
            if changed:
                if not paths[2].is_file():
                    continue
                disputed = [row for row in batch if row["data"]["item_id"] in changed]
                reconciled = {
                    row["item_id"]: row for row in validate(task, disputed, _read(paths[2]))
                }
        except json.JSONDecodeError:
            # The writer can still be flushing a new checkpoint.
            continue
        ready_tasks.extend(batch)
        drafts.extend(plain(reconciled.get(row["item_id"], row)) for row in second)
    if not ready_tasks:
        return []
    artifact = {"tasks_sha256": canonical_sha256(ready_tasks), "drafts": drafts}
    return prediction_tasks(ready_tasks, [artifact], task=task, model_version=provenance["label_studio_model_version"])


def main():
    """Refresh a derived prediction file without writing to any checkpoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=TASKS, required=True)
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    base = ROOT / "data/annotations"
    private = (base / "llm_drafts").resolve()
    run = (private / args.run / args.task).resolve()
    if not run.is_relative_to(private):
        parser.error("Expected a private run inside llm_drafts.")
    bundle, _, count, _, _ = TASKS[args.task]
    try:
        tasks = _read(base / "labelstudio" / bundle / "tasks.json")
        provenance = _read(run / "run.json")
        if (
            provenance["synthetic"] or provenance["task"] != args.task
            or canonical_sha256(tasks) != provenance["tasks_sha256"] or len(tasks) != count
            or type(provenance["batch_size"]) is not int or provenance["batch_size"] < 1
        ):
            raise SchemaError("Checkpoint and blind bundle differ.")
        rows = ready_predictions(args.task, tasks, run, provenance)
        temp = run / "ready_predictions.tmp"
        temp.write_bytes(json_bytes(rows))
        os.replace(temp, run / "ready_predictions.json")
    except (DataError, OSError, KeyError, ValueError, TypeError) as error:
        print(f"Ready batches unavailable ({type(error).__name__}); no private values are logged.", file=sys.stderr)
        return 1
    print(f"{args.task}: {len(rows)} validated drafts available")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
