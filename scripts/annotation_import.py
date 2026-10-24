"""Convert one annotator's Label Studio export into the guideline JSON Lines format (IMPLEMENTATION_PLAN A02).

Usage:
    python -X utf8 -I scripts/annotation_import.py <task> <subset> <annotator> <label-studio-export.json> data

Writes data/annotations/<file> (private): aspect → ``<subset>.<annotator>.jsonl``, match → ``match_<subset>...``,
type → ``products_<subset>...``, spam → ``live.<annotator>.jsonl``. Offsets are converted from UTF-16 to code points
and checked against the source text; any mismatch stops the import. Records contain no review text. An existing
output file with different content is never overwritten (write a new file name for a second round).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.annotation_io import (
    annotation_seconds,
    import_aspect,
    import_match,
    import_spam,
    import_type,
)
from reviewtrust.data.storage import write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark


def main(task: str, subset: str, annotator: str, export_path: Path, data: Path) -> None:
    export = json.loads(Path(export_path).read_text(encoding="utf-8"))
    key = json.loads((data / "annotations" / "labelstudio" / f"{task}_{subset}.key.json").read_text(encoding="utf-8"))
    if task == "aspect":
        if subset == "calib":
            texts = {c.comment_id: c.text for c in load_visd4sa(data / "raw" / "UIT-ViSD4SA", "train")}
            key = {k: {"row_id": v["comment_id"]} for k, v in key.items()}
        else:
            train = load_benchmark(data / "raw" / "vispamdetection")
            texts = dict(zip(train["row_id"], train["review_text"], strict=True))
        records = import_aspect(export, key, texts, annotator)
        name = f"{subset}.{annotator}.jsonl"
    elif task == "match":
        records, name = import_match(export, key, annotator), f"match_{subset}.{annotator}.jsonl"
    elif task == "type":
        records, name = import_type(export, key), f"products_{subset}.{annotator}.jsonl"
    elif task == "spam":
        records, name = import_spam(export, annotator), f"live.{annotator}.jsonl"
    else:
        raise SystemExit(f"unknown task {task}")
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    write_once(data / "annotations" / name, lines.encode("utf-8"))
    timing = annotation_seconds(export)  # measured effort (aggregate), for planning the next passes
    print(json.dumps({"file": name, "records": len(records), "seconds_per_item": timing}))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]))
