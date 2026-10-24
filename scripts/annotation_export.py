"""Write Label Studio files for one annotation pass (IMPLEMENTATION_PLAN A02).

Usage:
    python -X utf8 -I scripts/annotation_export.py <task> <subset> data
      task/subset: aspect calib | aspect dev | aspect test | type dev | type test | match dev | match test | spam live

Outputs in data/annotations/labelstudio/ (private, git-ignored):
    <task>_<subset>.tasks.json      import file for Label Studio (item_id, text, product name, category only)
    <task>_<subset>.config.xml      labelling interface
    <task>_<subset>.key.json        private item_id → source map (used only by annotation_import.py and agreement.py)

Gates: test subsets need the git tag ``insight-freeze`` (G2a), the spam pass needs ``design-freeze`` (G2).
Both annotators import the same tasks file into their own local Label Studio instance (no shared instance).
Prints counts only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.annotation_io import (
    MATCH_SHUFFLE_SEED,
    Item,
    calibration_indices,
    label_config,
    shuffled,
    spam_pass_items,
    to_tasks,
)
from reviewtrust.data.eval_sets import (
    load_anchor_manifest,
    load_eval_manifest,
    load_swap_manifest,
    sample_product_order,
)
from reviewtrust.data.live import LIVE_PATHS, load_live
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark

ROOT = Path(__file__).resolve().parents[1]
PASSES = {("aspect", "calib"), ("aspect", "dev"), ("aspect", "test"), ("type", "dev"), ("type", "test"),
          ("match", "dev"), ("match", "test"), ("spam", "live")}


def has_tag(tag: str) -> bool:
    out = subprocess.run(["git", "-C", str(ROOT), "tag", "--list", tag], capture_output=True, text=True, check=True)
    return out.stdout.strip() == tag


def items_for(task: str, subset: str, data: Path) -> list[Item]:
    if (task, subset) == ("aspect", "calib"):
        comments = load_visd4sa(data / "raw" / "UIT-ViSD4SA", "train")
        return [Item({"comment_id": comments[i].comment_id}, comments[i].text, "", "Điện thoại (UIT-ViSD4SA)")
                for i in calibration_indices(len(comments))]
    train = load_benchmark(data / "raw" / "vispamdetection")
    by_row = train.set_index("row_id")
    manifests = data / "manifests"
    if task == "spam":
        live = [Item({"live_version": v, "live_id": r["live_id"]}, r["text"],
                     ds.products[r["product_index"]]["name"], EVAL_CATEGORY)
                for v in ("v1", "v3") if (data / LIVE_PATHS[v]).is_file()
                for ds in [load_live(data / LIVE_PATHS[v], v)] for r in ds.reviews]
        anchor = [Item({"row_id": r["row_id"]}, by_row.at[r["row_id"], "review_text"],
                       by_row.at[r["row_id"], "product_name"], EVAL_CATEGORY)
                  for r in load_anchor_manifest(manifests / "viettrust_anchor.json")]
        return spam_pass_items(live, anchor)
    rows = [r for r in load_eval_manifest(manifests / "viettrust_eval.json") if r["subset"] == subset]
    order = sample_product_order(train, load_eval_manifest(manifests / "viettrust_eval.json"))
    first = by_row.groupby("product_key").first()
    if task == "type":
        keys = order[:10] if subset == "dev" else order[10:]
        offset = 0 if subset == "dev" else 10
        return [Item({"product_index": offset + i}, first.at[k, "product_name"], first.at[k, "product_name"],
                     first.at[k, "product_category"]) for i, k in enumerate(keys)]
    own = [Item({"row_id": r["row_id"], "pairing": "own"}, by_row.at[r["row_id"], "review_text"],
                by_row.at[r["row_id"], "product_name"], by_row.at[r["row_id"], "product_category"]) for r in rows]
    if task == "aspect":
        return own
    swaps = [s for s in load_swap_manifest(manifests / "viettrust_swap.json") if s["subset"] == subset]
    swap = [Item({"row_id": s["row_id"], "pairing": "swap", "target_product_key": s["target_product_key"]},
                 by_row.at[s["row_id"], "review_text"], first.at[s["target_product_key"], "product_name"],
                 first.at[s["target_product_key"], "product_category"]) for s in swaps]
    return shuffled([*own, *swap], MATCH_SHUFFLE_SEED)


def main(task: str, subset: str, data: Path) -> None:
    if (task, subset) not in PASSES:
        raise SystemExit(f"unknown pass {task} {subset}; choose from {sorted(PASSES)}")
    if subset == "test" and not has_tag("insight-freeze"):
        raise SystemExit("test items are annotated only after the insight-freeze tag (G2a)")
    if task == "spam" and not has_tag("design-freeze"):
        raise SystemExit("VietTrust-Live and VietTrust-Anchor are labelled only after the design-freeze tag (G2)")
    items = items_for(task, subset, data)
    tasks, key = to_tasks(items)
    out = data / "annotations" / "labelstudio"
    name = f"{task}_{subset}"
    write_once(out / f"{name}.tasks.json", json_bytes(tasks))
    write_once(out / f"{name}.key.json", json_bytes(key))
    write_once(out / f"{name}.config.xml", (label_config(task) + "\n").encode("utf-8"))
    print(json.dumps({"pass": name, "items": len(tasks), "dir": str(out)}))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
