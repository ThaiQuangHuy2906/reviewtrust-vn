"""Regenerate reproducibility/DATA_FACTS.json from the ViSpamReviews author repository.

Usage:
    python -I scripts/data_facts.py <path/to/vispamdetection clone> tmp/facts-check-new/DATA_FACTS.json

The clone must be at commit 01a965c7dc67a1059153d2cfc26b681fc8b9cfb4. The script reads the CSVs
directly from dataset/*.zip (no extraction needed). All label-dependent statistics use the
benchmark (paper-population) Train split only; Dev/Test are used only for counts and
label-free structural checks (product overlap, duplicates).
"""

import argparse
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

parser = argparse.ArgumentParser(description="Verify sources and create a new historical facts snapshot.")
parser.add_argument("repo")
parser.add_argument("out", type=Path)
args = parser.parse_args()
repo, out = args.repo, args.out
preflight_facts([out], vispam=Path(repo))
LABELS = ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]
DS = f"{repo}/dataset"
Z_V2, Z_FULL, Z_V1 = (
    f"{DS}/vispamdetectionv2.zip",
    f"{DS}/full_meta_data.zip",
    f"{DS}/vispamdetection_dataset.zip",
)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def member(zpath, name):
    with zipfile.ZipFile(zpath) as z:
        return z.read(name)


def read(zpath, name):
    return pd.read_csv(io.BytesIO(member(zpath, name)), keep_default_na=False)


SPLITS = ["train", "dev", "test"]
F = {}
F["generator"] = "scripts/data_facts.py (VietTrust)"
F["pandas_version"] = pd.__version__
F["archives"] = {p.split("/")[-1]: sha(p) for p in (Z_V2, Z_FULL, Z_V1)}
raw = {s: read(Z_V2, f"{s}.csv") for s in SPLITS}
pre = {s: read(Z_FULL, f"full_meta_data/preprocessed/{s}.csv") for s in SPLITS}
v1 = {s: read(Z_V1, f"dataset/{s}.csv") for s in SPLITS}
F["files"] = {
    f"vispamdetectionv2.zip:{s}.csv": hashlib.sha256(member(Z_V2, f"{s}.csv")).hexdigest() for s in SPLITS
} | {
    f"full_meta_data.zip:full_meta_data/preprocessed/{s}.csv": hashlib.sha256(
        member(Z_FULL, f"full_meta_data/preprocessed/{s}.csv")
    ).hexdigest()
    for s in SPLITS
}
F["raw_columns"] = list(raw["train"].columns)
F["preprocessed_columns"] = list(pre["train"].columns)


def counts(d, col):
    vc = d[col].value_counts().sort_index()
    return {LABELS[i]: int(vc.get(i, 0)) for i in range(4)} | {"total": len(d)}


F["counts_raw"] = {s: counts(raw[s], "spam_label") for s in raw}
F["counts_paper_population"] = {s: counts(pre[s], "spam_label") for s in pre}
F["counts_v1"] = {s: counts(v1[s], "SpamLabel") for s in v1}
F["label_binary_consistent"] = all(((raw[s].spam_label > 0).astype(int) == raw[s].label).all() for s in raw)
# dropped rows
drop = {}
for s, frame in raw.items():
    rk = frame.link + "\x00" + frame.comment
    pk = set(pre[s].link + "\x00" + pre[s].comment)
    d = frame[~rk.isin(pk)]
    drop[s] = {"n": len(d), "by_label": counts(d, "spam_label"), "max_chars": int(d.comment.str.len().max())}
F["rows_absent_from_paper_population"] = drop
allr = pd.concat([raw[s].assign(split=s) for s in raw], ignore_index=True)
allr["product_key"] = allr.link.str.split("?").str[0].str.strip()
allr["platform"] = np.where(
    allr.link.str.contains("tiki.vn"),
    "tiki",
    np.where(allr.link.str.contains("shopee.vn"), "shopee", "other"),
)
F["platform_rows"] = allr.platform.value_counts().to_dict()
F["platform_products"] = allr.groupby("platform").product_key.nunique().to_dict()
PT = pre["train"]
TR = PT.assign(
    product_key=PT.link.str.split("?").str[0].str.strip(),
    platform=np.where(PT.link.str.contains("tiki.vn"), "tiki", "shopee"),
)
F["train_only_platform_label_share"] = {
    p: {
        LABELS[k]: round(float(v), 4)
        for k, v in g.spam_label.value_counts(normalize=True).sort_index().items()
    }
    for p, g in TR.groupby("platform")
}
F["train_only_platform_rows"] = TR.platform.value_counts().to_dict()
F["n_products"] = int(allr.product_key.nunique())
F["reviews_per_product"] = allr.groupby("product_key").size().describe().round(2).to_dict()
F["n_unique_descriptions"] = int(allr.description.nunique())
F["products_per_description_max"] = int(allr.groupby("description").product_key.nunique().max())
tr = set(allr[allr.split == "train"].product_key)
F["product_overlap_with_train"] = {
    s: {
        "rows_with_seen_product": int(allr[(allr.split == s)].product_key.isin(tr).sum()),
        "rows": int((allr.split == s).sum()),
        "products_seen": len(set(allr[allr.split == s].product_key) & tr),
        "products": int(allr[allr.split == s].product_key.nunique()),
    }
    for s in ["dev", "test"]
}
trd = set(allr[allr.split == "train"].description)
F["description_overlap_with_train"] = {
    s: int(allr[allr.split == s].description.isin(trd).sum()) for s in ["dev", "test"]
}
# products containing each class in train
t = TR
F["train_only_products_containing_class"] = {
    LABELS[k]: int(t[t.spam_label == k].product_key.nunique()) for k in range(4)
}
F["train_only_product_majority_label_share_mean"] = round(
    float(TR.groupby("product_key").spam_label.agg(lambda x: x.value_counts(normalize=True).iloc[0]).mean()),
    4,
)
from sklearn.model_selection import StratifiedGroupKFold

# Product groups for group CV (ML_SPEC 5.1): connected components of product keys that share a normalized
# description, so a description-reading model never sees the same description in training and scoring.
ndesc = PT.description.map(lambda x: re.sub(r"\s+", " ", unicodedata.normalize("NFC", x)).strip())
pkey = PT.link.str.split("?").str[0].str.strip()
_parent = {}


def _find(x):
    while _parent.setdefault(x, x) != x:
        _parent[x] = _parent[_parent[x]]
        x = _parent[x]
    return x


for p_, d_ in zip(pkey, ndesc):
    _find("P:" + p_)
    if d_:
        _parent[_find("P:" + p_)] = _find("D:" + d_)
gk = pd.Series([_find("P:" + p_) for p_ in pkey])
yy = PT.spam_label.values
_pc = pd.DataFrame({"p": pkey, "g": gk}).groupby("g").p.nunique()
_rc = gk.value_counts()
F["paper_train_products"] = int(pkey.nunique())
F["product_groups"] = {
    "rule": "connected components of product_key and normalized (NFC, whitespace) description, Train only",
    "groups": int(gk.nunique()),
    "multi_product_groups": int((_pc > 1).sum()),
    "products_in_multi_product_groups": int(_pc[_pc > 1].sum()),
    "rows_in_multi_product_groups": int(_rc[_pc[_pc > 1].index].sum()),
    "max_products_per_group": int(_pc.max()),
    "max_rows_per_group": int(_rc.max()),
}
F["group_fold_support"] = {}
for n in (3, 5):
    sg = StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=42)
    F["group_fold_support"][f"gcv{n}"] = [
        np.bincount(yy[b], minlength=4).tolist() for _, b in sg.split(PT, yy, gk)
    ]
import sklearn

F["sklearn_version_for_folds"] = sklearn.__version__
# product overlap on the paper population (benchmark)
pk = {k: pre[k].link.str.split("?").str[0].str.strip() for k in pre}
F["paper_population_product_overlap_with_train"] = {
    k: {
        "rows_with_seen_product": int(pk[k].isin(set(pk["train"])).sum()),
        "rows": len(pk[k]),
        "products": int(pk[k].nunique()),
        "products_seen": len(set(pk[k]) & set(pk["train"])),
    }
    for k in ["dev", "test"]
}
F["paper_population_products_total"] = int(pd.concat(pk.values()).nunique())
# duplicates
norm = lambda x: re.sub(r"\s+", " ", unicodedata.normalize("NFC", x)).strip()
allr["ntext"] = allr.comment.map(norm)
dup = allr[allr.ntext.duplicated(keep=False)]
F["exact_dup_review_rows"] = len(dup)
F["exact_dup_groups"] = int(dup.ntext.nunique())
F["exact_dup_groups_with_label_conflict"] = int(dup.groupby("ntext").spam_label.nunique().gt(1).sum())
trt = set(allr[allr.split == "train"].ntext)
F["exact_dup_text_with_train"] = {
    s: int(allr[allr.split == s].ntext.isin(trt).sum()) for s in ["dev", "test"]
}
F["empty_or_whitespace"] = {
    c: int((allr[c].str.strip() == "").sum()) for c in ["comment", "description", "category", "product_name"]
}
F["nan_like_strings"] = {
    c: int(allr[c].str.strip().str.lower().isin(["nan", "none", "null", "na"]).sum())
    for c in ["comment", "description", "category"]
}
F["categories"] = allr.category.value_counts().to_dict()
_category_table = pd.crosstab(TR.category, TR.spam_label, normalize="index")
F["train_only_category_SPAM3_share_range"] = [
    round(float(x), 4) for x in (_category_table[3].min(), _category_table[3].max())
]
F["train_only_rating_by_label"] = {int(r): counts(g, "spam_label") for r, g in TR.groupby("rating")}
q = [50, 90, 95, 99, 100]


def pct(x):
    return {f"p{k}": round(float(np.percentile(x, k)), 1) for k in q}


F["train_only_review_chars"] = pct(PT.comment.str.len())
F["train_only_review_syllables"] = pct(PT.comment.str.split().str.len())
F["train_only_description_chars"] = pct(PT.description.str.len())
F["train_only_description_syllables"] = pct(PT.description.str.split().str.len())
F["train_only_review_syllables_gt_100_share"] = round(
    float((PT.comment.str.split().str.len() > 100).mean()), 4
)
F["train_only_description_syllables_gt_200_share"] = round(
    float((PT.description.str.split().str.len() > 200).mean()), 4
)
F["train_only_paper_clean_tokenized_comment_words"] = pct(
    PT.clean_tokenized_comment.astype(str).str.split().str.len()
)
F["num_sold_max"] = int(allr.num_sold.max())
F["num_review_max"] = int(allr.num_review.max())
F["url_in_review_rows"] = int(allr.comment.str.contains(r"https?://|www\.", regex=True).sum())
F["phone_like_in_review_rows"] = int(allr.comment.str.contains(r"(?:\+?84|0)\d{9,10}\b", regex=True).sum())
# v1 vs v2
F["v1_v2_same_text_label_agreement"] = {}
for s, frame in raw.items():
    m = frame.assign(t=frame.comment).merge(v1[s].assign(t=v1[s].Comment), on="t")
    F["v1_v2_same_text_label_agreement"][s] = {
        "joined_rows": len(m),
        "spam_label_equal": round(float((m.spam_label == m.SpamLabel).mean()), 4),
    }
F["v1v2_train_text_overlap"] = round(
    len(set(raw["train"].comment) & set(v1["train"].Comment)) / raw["train"].comment.nunique(), 4
)
F["v1v2_dev_text_overlap"] = round(
    len(set(raw["dev"].comment) & set(v1["dev"].Comment)) / raw["dev"].comment.nunique(), 4
)
F["v1v2_test_text_overlap"] = round(
    len(set(raw["test"].comment) & set(v1["test"].Comment)) / raw["test"].comment.nunique(), 4
)


# Train-only EDA: review->description char-5-gram containment (copy-paste signal)
def _grams(s, n=5):
    s = re.sub(r"\s+", " ", s.lower())
    return {s[i : i + n] for i in range(max(0, len(s) - n + 1))}


def _cont(r, d):
    g = _grams(r)
    return len(g & _grams(d)) / len(g) if g else 0.0


trn = pre["train"].copy()
trn["cont"] = [_cont(a, b) for a, b in zip(trn.comment, trn.description)]
F["train_only_copy_containment"] = {
    LABELS[k]: {
        "mean": round(float(g.cont.mean()), 4),
        "share_gt_0_8": round(float((g.cont > 0.8).mean()), 4),
    }
    for k, g in trn.groupby("spam_label")
}
write_once(out, json.dumps(F, ensure_ascii=False, indent=1).encode("utf-8"))
print(json.dumps(F, ensure_ascii=False, indent=1))
