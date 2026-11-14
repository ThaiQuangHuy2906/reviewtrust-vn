"""Regenerate reproducibility/INSIGHT_DATA_FACTS.json for the ReviewInsight (aspect-sentiment) layer.

Usage:
    python -I scripts/insight_data_facts.py <UIT-ViSD4SA clone> tmp/facts-check-new/INSIGHT_DATA_FACTS.json \
        [--visfd path/to/UIT-ViSFD.zip] [--vispam path/to/vispamdetection clone] \
        [--eval-manifest tmp/facts-check-new/viettrust_eval.json] [--swap-manifest tmp/facts-check-new/viettrust_swap.json] \
        [--anchor-manifest tmp/facts-check-new/viettrust_anchor.json]

Inputs (DATA_SPEC §13, §14, §16):
  * UIT-ViSD4SA clone: reads data/{train,dev,test}.jsonl (one JSON object per line: text, labels).
  * --visfd: UIT-ViSFD.zip (Train.csv, Dev.csv, Test.csv); only used to measure text overlap with UIT-ViSD4SA.
  * --vispam: ViSpamReviews author clone at the pinned commit; used for the cross-corpus overlap check and
    to draw the VietTrust-Eval product sample from P_bench Train (category "Điện Thoai - Máy Tính").
  * --eval-manifest: private output path for the VietTrust-Eval manifest (row IDs and subset). Only its
    SHA-256 and aggregate counts go into the public JSON.
  * --swap-manifest: private output path for the VietTrust-Swap pairing (DATA_SPEC §14.6): every sampled review
    paired with one other product of the same subset. Only its SHA-256 and label-free counts are published.
  * --anchor-manifest: private output path for the VietTrust-Anchor sample (DATA_SPEC §16): P_bench Train rows of the
    same category outside the 40 VietTrust-Eval products, stratified by ViSpamReviews label, in shuffled order. Only
    its SHA-256 and aggregate counts are published.

Statistics that could influence modelling choices (pair counts, conflicting polarities, lengths) are computed on
the UIT-ViSD4SA Train split only. For Dev and Test the script publishes only aggregate sizes and per-aspect comment
counts (as DATA_SPEC does for ViSpamReviews class counts) and label-free checks.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from reviewtrust.data.facts_safety import preflight_facts
from reviewtrust.data.storage import write_once

parser = argparse.ArgumentParser(description="Verify sources and create new facts/manifests without replacement.")
parser.add_argument("source", type=Path)
parser.add_argument("out", type=Path)
for flag in ("visfd", "vispam", "eval-manifest", "swap-manifest", "anchor-manifest"):
    parser.add_argument("--" + flag, type=Path)
args = parser.parse_args()
SRC, OUT = args.source, args.out
VISFD, VISPAM = args.visfd, args.vispam
EVAL_MANIFEST, SWAP_MANIFEST, ANCHOR_MANIFEST = args.eval_manifest, args.swap_manifest, args.anchor_manifest
manifests = [p for p in (EVAL_MANIFEST, SWAP_MANIFEST, ANCHOR_MANIFEST) if p is not None]
if manifests and VISPAM is None:
    parser.error("Manifest output requires --vispam.")
preflight_facts([OUT, *manifests], vispam=VISPAM, uit=SRC, visfd=VISFD)
SPLITS = ["train", "dev", "test"]
ASPECTS = [
    "SCREEN",
    "CAMERA",
    "FEATURES",
    "BATTERY",
    "PERFORMANCE",
    "STORAGE",
    "DESIGN",
    "PRICE",
    "GENERAL",
    "SER&ACC",
]
POLARITIES = ["POSITIVE", "NEUTRAL", "NEGATIVE"]
EVAL_CATEGORY = "Điện Thoai - Máy Tính"  # spelling as in ViSpamReviews
EVAL_MIN_TRAIN_ROWS, EVAL_N_PRODUCTS, EVAL_N_DEV, EVAL_SEED = 5, 40, 10, 2026
SWAP_SEED = 2027
ANCHOR_SEED = 2028
ANCHOR_QUOTA = {
    "NO-SPAM": 80,
    "SPAM-1": 40,
    "SPAM-2": 40,
    "SPAM-3": 40,
}  # rows per label; all rows if fewer exist


def norm(t: str) -> str:
    """NFC, lowercase, whitespace-collapsed text used only for overlap checks."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(t)).lower()).strip()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pct(values, qs=(0.5, 0.9, 0.99, 1.0)) -> dict:
    s = pd.Series(values, dtype="float64")
    return {f"p{int(q * 100)}": round(float(s.quantile(q)), 1) for q in qs}


F: dict = {
    "generator": "scripts/insight_data_facts.py (VietTrust)",
    "pandas_version": pd.__version__,
    "numpy_version": np.__version__,
}

# ---------------------------------------------------------------- UIT-ViSD4SA
raw = {s: (SRC / "data" / f"{s}.jsonl").read_bytes() for s in SPLITS}
F["visd4sa_files"] = {f"data/{s}.jsonl": sha_bytes(raw[s]) for s in SPLITS}
rec = {s: [json.loads(l) for l in raw[s].decode("utf-8").split("\n") if l.strip()] for s in SPLITS}
F["visd4sa_comments"] = {s: len(rec[s]) for s in SPLITS} | {"total": sum(len(rec[s]) for s in SPLITS)}
F["visd4sa_comments_readme"] = {"train": 7784, "dev": 1113, "test": 2225, "total": 11122}
F["visd4sa_spans"] = {s: sum(len(r["labels"]) for r in rec[s]) for s in SPLITS}
F["visd4sa_spans"]["total"] = sum(F["visd4sa_spans"][s] for s in SPLITS)

bad = {}
for s in SPLITS:
    bad[s] = sum(1 for r in rec[s] for a, b, _ in r["labels"] if not (0 <= a < b <= len(r["text"])))
F["visd4sa_invalid_span_offsets"] = bad
tags = {f"{a}#{p}" for a in ASPECTS for p in POLARITIES}
F["visd4sa_unknown_tags"] = sorted({t for s in SPLITS for r in rec[s] for _, _, t in r["labels"]} - tags)
F["visd4sa_comments_without_span"] = {s: sum(1 for r in rec[s] if not r["labels"]) for s in SPLITS}

# Comment-level aspect presence per split (counts only)
F["visd4sa_comment_aspect_presence"] = {
    s: {a: sum(1 for r in rec[s] if any(t.split("#")[0] == a for _, _, t in r["labels"])) for a in ASPECTS}
    for s in SPLITS
}
# Train-only label statistics
tr = rec["train"]
pair = collections.Counter(t for r in tr for t in {x[2] for x in r["labels"]})
F["visd4sa_train_comment_pairs"] = {a: {p: pair.get(f"{a}#{p}", 0) for p in POLARITIES} for a in ASPECTS}
F["visd4sa_train_comments_with_conflicting_polarity"] = sum(
    1 for r in tr if len({x[2] for x in r["labels"]}) > len({x[2].split("#")[0] for x in r["labels"]})
)
F["visd4sa_train_aspects_per_comment"] = dict(
    sorted(collections.Counter(len({x[2].split("#")[0] for x in r["labels"]}) for r in tr).items())
)
F["visd4sa_train_chars"] = pct([len(r["text"]) for r in tr])
F["visd4sa_train_syllables"] = pct([len(r["text"].split()) for r in tr])
F["visd4sa_train_span_chars"] = pct(
    [b - a for r in tr for a, b, _ in r["labels"] if 0 <= a < b <= len(r["text"])]
)

texts = {s: [norm(r["text"]) for r in rec[s]] for s in SPLITS}
sets = {s: set(texts[s]) for s in SPLITS}
F["visd4sa_cross_split_duplicate_texts"] = {
    "train_dev": len(sets["train"] & sets["dev"]),
    "train_test": len(sets["train"] & sets["test"]),
    "dev_test": len(sets["dev"] & sets["test"]),
}

# ---------------------------------------------------------------- UIT-ViSFD overlap (not used for training)
if VISFD:
    zb = Path(VISFD).read_bytes()
    F["visfd_archive"] = sha_bytes(zb)
    with zipfile.ZipFile(io.BytesIO(zb)) as z:
        vf = {
            s.lower(): pd.read_csv(io.BytesIO(z.read(f"{s}.csv")), keep_default_na=False)
            for s in ["Train", "Dev", "Test"]
        }
    F["visfd_comments"] = {s: len(vf[s]) for s in SPLITS}
    where: dict = collections.defaultdict(set)
    labs: dict = collections.defaultdict(set)
    for s in SPLITS:
        for c, l in zip(vf[s].comment, vf[s].label):
            k = norm(c)
            where[k].add(s)
            labs[k].add(frozenset(x.upper() for x in re.findall(r"\{([^}]*)\}", l) if x.upper() != "OTHERS"))
    F["visfd_texts_in_several_splits"] = sum(1 for v in where.values() if len(v) > 1)
    shared = same_split = same_labels = 0
    leak = collections.Counter()
    for s in SPLITS:
        for r, k in zip(rec[s], texts[s]):
            if k in where:
                shared += 1
                same_split += s in where[k]
                same_labels += frozenset(x[2] for x in r["labels"]) in labs[k]
                for other in sorted(where[k] - {s}):
                    leak[f"visd4sa_{s}->visfd_{other}"] += 1
    F["visd4sa_visfd_overlap"] = {
        "visd4sa_texts_found_in_visfd": shared,
        "same_split": same_split,
        "same_comment_label_set": same_labels,
        "split_mismatches": dict(sorted(leak.items())),
    }

# ---------------------------------------------------------------- ViSpamReviews: overlap + VietTrust-Eval sample
if VISPAM:
    ds = Path(VISPAM) / "dataset"
    with zipfile.ZipFile(ds / "vispamdetectionv2.zip") as z:
        vs = set()
        for s in SPLITS:
            vs |= set(pd.read_csv(io.BytesIO(z.read(f"{s}.csv")), keep_default_na=False).comment.map(norm))
    allv = set().union(*sets.values())
    F["visd4sa_vispam_exact_text_overlap"] = len(allv & vs)

    with zipfile.ZipFile(ds / "full_meta_data.zip") as z:
        t = pd.read_csv(io.BytesIO(z.read("full_meta_data/preprocessed/train.csv")), keep_default_na=False)
    t["row_id"] = [f"train:{i}" for i in range(len(t))]
    t["product_key"] = t.link.str.split("?").str[0].str.strip()
    pool = t[t.category == EVAL_CATEGORY]
    size = pool.groupby("product_key").size()
    eligible = sorted(size[size >= EVAL_MIN_TRAIN_ROWS].index)
    rng = np.random.default_rng(EVAL_SEED)
    chosen = list(rng.choice(np.array(eligible, dtype=object), size=EVAL_N_PRODUCTS, replace=False))
    subset = {k: ("dev" if i < EVAL_N_DEV else "test") for i, k in enumerate(chosen)}
    ev = pool[pool.product_key.isin(subset)].assign(subset=lambda d: d.product_key.map(subset))
    names = ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]

    def lab(d):
        vc = d.spam_label.value_counts()
        return {names[i]: int(vc.get(i, 0)) for i in range(4)} | {"total": len(d)}

    F["viettrust_eval_design"] = {
        "source": "P_bench Train",
        "category": EVAL_CATEGORY,
        "min_train_rows_per_product": EVAL_MIN_TRAIN_ROWS,
        "n_products": EVAL_N_PRODUCTS,
        "n_dev_products": EVAL_N_DEV,
        "seed": EVAL_SEED,
        "sampler": "numpy.random.default_rng(seed).choice(sorted eligible product keys, replace=False); first n_dev = dev",
    }
    F["viettrust_eval_pool"] = {
        "rows": len(pool),
        "products": len(size),
        "eligible_products": len(eligible),
        "rows_in_eligible_products": int(size[eligible].sum()),
        "labels": lab(pool),
    }
    F["viettrust_eval_sample"] = {
        s: lab(ev[ev.subset == s]) | {"products": int(ev[ev.subset == s].product_key.nunique())}
        for s in ["dev", "test"]
    }
    F["viettrust_eval_sample_products_with_any_spam"] = {
        s: int(ev[ev.subset == s].groupby("product_key").spam_label.apply(lambda x: (x > 0).any()).sum())
        for s in ["dev", "test"]
    }
    manifest = json.dumps(
        [{"row_id": r, "subset": s} for r, s in zip(ev.row_id, ev.subset)], ensure_ascii=False
    ).encode()
    F["viettrust_eval_manifest_sha256"] = sha_bytes(manifest)
    if EVAL_MANIFEST:
        write_once(EVAL_MANIFEST, manifest)

    # VietTrust-Swap (DATA_SPEC §14.6): in manifest order, each review gets one other product of its own subset,
    # drawn uniformly with a separate generator, so dev and test never mix and the eval sample is unchanged.
    swap_rng = np.random.default_rng(SWAP_SEED)
    by_subset = {s: [k for k in chosen if subset[k] == s] for s in ["dev", "test"]}
    swaps = []
    for r, s, k in zip(ev.row_id, ev.subset, ev.product_key):
        cands = [p for p in by_subset[s] if p != k]
        swaps.append(
            {"row_id": r, "subset": s, "target_product_key": cands[int(swap_rng.integers(len(cands)))]}
        )
    received = collections.Counter((w["subset"], w["target_product_key"]) for w in swaps)
    F["viettrust_swap_design"] = {
        "seed": SWAP_SEED,
        "pairs_per_review": 1,
        "sampler": "for each manifest row in order: numpy.random.default_rng(seed).integers over the other products of the same subset (sample order)",
    }
    F["viettrust_swap_pairs"] = {}
    for s in ["dev", "test"]:
        got = [received.get((s, k), 0) for k in by_subset[s]]
        F["viettrust_swap_pairs"][s] = {
            "pairs": sum(got),
            "received_per_product_min": min(got),
            "received_per_product_median": float(np.median(got)),
            "received_per_product_max": max(got),
        }
    swap_manifest = json.dumps(swaps, ensure_ascii=False).encode()
    F["viettrust_swap_manifest_sha256"] = sha_bytes(swap_manifest)
    if SWAP_MANIFEST:
        write_once(SWAP_MANIFEST, swap_manifest)

    # VietTrust-Anchor (DATA_SPEC §16): corpus rows that the team labels blind, mixed into the VietTrust-Live pass, to
    # separate annotator shift from temporal shift (RQ3c). One generator draws each label stratum in turn (row IDs in
    # file order), then permutes the whole list, so the manifest order reveals no label.
    an_pool = pool[~pool.product_key.isin(subset)]
    an_rng = np.random.default_rng(ANCHOR_SEED)
    picked: list = []
    for i, name in enumerate(names):
        cand = np.array(an_pool.row_id[an_pool.spam_label == i].tolist(), dtype=object)
        picked += list(an_rng.choice(cand, size=min(ANCHOR_QUOTA[name], len(cand)), replace=False))
    picked = [picked[i] for i in an_rng.permutation(len(picked))]
    an = an_pool.set_index("row_id").loc[picked]
    an_platform = np.where(an.link.str.contains("tiki.vn"), "tiki", "shopee")
    F["viettrust_anchor_design"] = {
        "source": "P_bench Train",
        "category": EVAL_CATEGORY,
        "excluded": "every row of the 40 VietTrust-Eval products",
        "quota_per_label": ANCHOR_QUOTA,
        "seed": ANCHOR_SEED,
        "sampler": "for each label in order NO-SPAM, SPAM-1, SPAM-2, SPAM-3: numpy.random.default_rng(seed).choice(row IDs of that label in file order, min(quota, available), replace=False); the same generator then permutes the list",
    }
    F["viettrust_anchor_pool"] = {
        "rows": len(an_pool),
        "products": int(an_pool.product_key.nunique()),
        "labels": lab(an_pool),
    }
    F["viettrust_anchor_sample"] = lab(an) | {"products": int(an.product_key.nunique())}
    F["viettrust_anchor_sample_by_platform"] = {p: lab(an[an_platform == p]) for p in ["shopee", "tiki"]}
    anchor_manifest = json.dumps([{"row_id": r} for r in picked], ensure_ascii=False).encode()
    F["viettrust_anchor_manifest_sha256"] = sha_bytes(anchor_manifest)
    if ANCHOR_MANIFEST:
        write_once(ANCHOR_MANIFEST, anchor_manifest)

write_once(OUT, (json.dumps(F, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
print(json.dumps({k: F[k] for k in F if not k.endswith("files")}, ensure_ascii=False)[:3000])
