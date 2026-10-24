"""Agreement statistics before adjudication (DATA_SPEC §14.3 item 5, §15.3; ROADMAP A03-A06).

Usage:
    python -X utf8 -I scripts/agreement.py <pass> data [--annotators SV1 SV2]
      pass: calib | dev | test | match_dev | match_test | live

Reads the two annotators' JSON Lines in data/annotations/ and writes reproducibility/agreement/<pass>.json
(aggregates only: κ with supports, polarity-set match, pair F1 against UIT gold for the calibration round,
NONE share for the match pass, κ for Live and Anchor items separately). Agreement measures label reliability;
it is a human reference point, not an upper bound on model F1.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.annotations import AspectRecord, aspect_agreement, cohen_kappa, pair_micro_f1
from reviewtrust.data.errors import AnnotationError
from reviewtrust.data.storage import atomic_write, json_bytes

ROOT = Path(__file__).resolve().parents[1]


def read(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def as_aspect(records: list[dict[str, Any]]) -> dict[str, AspectRecord]:
    return {r["row_id"]: AspectRecord(r["row_id"], r["annotator"],
                                      {p["pair"]: tuple(tuple(s) for s in p["spans"]) for p in r["pairs"]}, ())
            for r in records}


def labels_by(records: list[dict[str, Any]], key: str, value: str) -> dict[str, str]:
    return {str(r[key]): str(r[value]) for r in records}


def compare(a: dict[str, str], b: dict[str, str]) -> dict[str, Any]:
    if set(a) != set(b):
        raise AnnotationError("both annotators must label the same items")
    ids = sorted(a)
    return {"items": len(ids), "kappa": cohen_kappa([a[i] for i in ids], [b[i] for i in ids]) if ids else None,
            "observed_agreement": sum(a[i] == b[i] for i in ids) / len(ids) if ids else None,
            "label_counts": [dict(Counter(a.values())), dict(Counter(b.values()))]}


def main(name: str, data: Path, annotators: tuple[str, str], out_dir: Path | None = None) -> dict[str, Any]:
    ann = data / "annotations"
    first, second = annotators
    out: dict[str, Any] = {"pass": name, "annotators": list(annotators)}
    if name in ("calib", "dev", "test"):
        a, b = as_aspect(read(ann / f"{name}.{first}.jsonl")), as_aspect(read(ann / f"{name}.{second}.jsonl"))
        out["inter_annotator"] = aspect_agreement(a, b)
        if name == "calib":
            from reviewtrust.data.visd4sa import load_visd4sa

            gold = {c.comment_id: c.pairs for c in load_visd4sa(data / "raw" / "UIT-ViSD4SA", "train") if c.comment_id in a}
            out["pair_f1_vs_uit_gold"] = {who: pair_micro_f1(gold, {k: v.pair_set for k, v in recs.items()})
                                          for who, recs in ((first, a), (second, b))}
    elif name in ("match_dev", "match_test"):
        ra, rb = read(ann / f"{name}.{first}.jsonl"), read(ann / f"{name}.{second}.jsonl")
        out["all"] = compare(labels_by(ra, "item_id", "match"), labels_by(rb, "item_id", "match"))
        for pairing in ("own", "swap"):
            out[pairing] = compare(labels_by([r for r in ra if r["pairing"] == pairing], "item_id", "match"),
                                   labels_by([r for r in rb if r["pairing"] == pairing], "item_id", "match"))
    elif name == "live":
        key = json.loads((ann / "labelstudio" / "spam_live.key.json").read_text(encoding="utf-8"))
        ra, rb = read(ann / f"live.{first}.jsonl"), read(ann / f"live.{second}.jsonl")
        la, lb = labels_by(ra, "item_id", "spam_label"), labels_by(rb, "item_id", "spam_label")
        for part, keep in (("live", "live_id"), ("anchor", "row_id")):
            ids = {i for i, src in key.items() if keep in src}
            out[part] = compare({i: la[i] for i in ids}, {i: lb[i] for i in ids})
    else:
        raise SystemExit(f"unknown pass {name}")
    atomic_write((out_dir or ROOT / "reproducibility" / "agreement") / f"{name}.json", json_bytes(out))
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (2, 5):
        raise SystemExit(__doc__)
    pair = (args[3], args[4]) if len(args) == 5 else ("SV1", "SV2")
    result = main(args[0], Path(args[1]), pair)
    print(json.dumps({k: v for k, v in result.items() if k not in ("inter_annotator",)}, ensure_ascii=False)[:2000])
