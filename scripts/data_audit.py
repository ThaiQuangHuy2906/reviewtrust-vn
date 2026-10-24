"""Data-quality, duplicate and leakage audit of every corpus the project holds; writes aggregate counts only.

Usage:
    python -X utf8 -I scripts/data_audit.py data reproducibility/DATA_AUDIT.json

Reads (all hash-checked): ViSpamReviews (Train with labels; Dev/Test and P_raw without labels), UIT-ViSD4SA,
VietTrust-Live v1 (and v2 if present), the external audit-only corpora ViOCD and ViLexNorm, the frozen manifests,
and ``configs/text/informal_lexicon_v0.yaml``. Protocol rules applied:

* integrity flags (encoding, control characters, HTML remnants, empty text) are counted on every set;
* phenomenon coverage is computed on development data only (ViSpamReviews Train, UIT-ViSD4SA Train, the
  external corpora), never on Dev, Test or VietTrust-Live;
* Dev/Test enter only label-free overlap counts; no example, row ID or text is printed or written.
"""

from __future__ import annotations

import io
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd
import sklearn

from reviewtrust.data.dedup import dup_key, exact_duplicates_within, exact_overlap, near_duplicates
from reviewtrust.data.eval_sets import ProtectedRows
from reviewtrust.data.fingerprints import VILEXNORM_FILES, VIOCD_FILES, verify_file
from reviewtrust.data.groups import normalize_description, product_groups
from reviewtrust.data.live import LIVE_PATHS, load_live, validate_live
from reviewtrust.data.quality import INTEGRITY_FLAGS, PHENOMENON_FLAGS, profile, profile_by
from reviewtrust.data.storage import atomic_write
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark, load_raw, raw_only_mask
from reviewtrust.text.informal import load_informal_tokens

THRESHOLD, MIN_GRAMS = 0.8, 10
TIKI_ID = re.compile(r"-p(\d+)\.html")
HTML_ENTITY = re.compile(r"&(?:[a-zA-Z]{2,8}|#\d{2,5});")
HTML_TAG = re.compile(r"</?(br|p|div|span|b|i|strong|em|ul|li|img|a)\b[^>]*>", re.IGNORECASE)


def _cs_key(text: str) -> str:
    """Case-sensitive key of ``scripts/data_facts.py`` (NFC, whitespace collapsed, stripped)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def _csv(path: Path, expected: str) -> pd.DataFrame:
    verify_file(path, expected)
    return pd.read_csv(io.BytesIO(path.read_bytes()), keep_default_na=False)


def _pair(a: list[str], b: list[str]) -> dict[str, Any]:
    return {"exact": exact_overlap(a, b),
            "near": near_duplicates(a, b, THRESHOLD, min_grams=MIN_GRAMS).summary()}


def _against_vispam(a: list[str], bench: pd.DataFrame) -> dict[str, Any]:
    """Overlap of ``a`` with all ViSpamReviews rows, broken down by the split of the matched corpus rows."""
    b = bench["review_text"].tolist()
    split = bench["split"].to_numpy()
    near = near_duplicates(a, b, THRESHOLD, min_grams=MIN_GRAMS)
    keys_by_split = {s: {dup_key(t) for t in bench.loc[bench["split"] == s, "review_text"]}
                     for s in ("train", "dev", "test")}
    keys_a = [dup_key(t) for t in a]
    matched = [k for k in keys_a if any(k in ks for ks in keys_by_split.values())]
    return {"exact": exact_overlap(a, b) | {
                f"rows_a_matching_{s}": sum(k in ks for k in keys_a) for s, ks in keys_by_split.items()} | {
                "matched_rows_chars_p50": float(np.median([len(k) for k in matched])) if matched else None},
            "near": near.summary() | {
                f"rows_a_near_{s}": len({i for i, j, _ in near.pairs if split[j] == s})
                for s in ("train", "dev", "test")}}


def main(data: Path, out: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    informal = load_informal_tokens(root / "configs" / "text" / "informal_lexicon_v0.yaml")
    repo, uit_repo = data / "raw" / "vispamdetection", data / "raw" / "UIT-ViSD4SA"
    splits = ("train", "dev", "test")
    train = load_benchmark(repo)
    bench = load_benchmark(repo, splits=splits, with_labels=False)
    raw = load_raw(repo, splits=splits, with_labels=False)
    raw_only = raw[raw_only_mask(raw, bench)]
    text = {s: bench.loc[bench["split"] == s, "review_text"].tolist() for s in splits}
    uit = {s: load_visd4sa(uit_repo, s) for s in splits}
    uit_text = {s: [c.text for c in uit[s]] for s in splits}
    lives = {v: load_live(data / p, v) for v, p in LIVE_PATHS.items() if (data / p).is_file()}
    viocd = pd.concat([_csv(data / "external" / "ViOCD" / f"{s}.csv", h).assign(split=s)
                       for s, h in VIOCD_FILES.items()], ignore_index=True)
    vilex = pd.concat([_csv(data / "external" / "ViLexNorm" / "data" / f"{s}.csv", h).assign(split=s)
                       for s, h in VILEXNORM_FILES.items()], ignore_index=True)
    protected = ProtectedRows.from_manifests(data / "manifests")
    report: dict[str, Any] = {
        "generator": "scripts/data_audit.py (VietTrust)",
        "versions": {"pandas": pd.__version__, "numpy": np.__version__, "scikit-learn": sklearn.__version__},
        "near_duplicate_rule": {"similarity": "Jaccard of character 5-gram sets of the NFC-lowercased, "
                                "whitespace-collapsed text", "threshold": THRESHOLD,
                                "min_distinct_5grams": MIN_GRAMS},
        "informal_lexicon_entries": len(informal),
    }

    # 1. Integrity on every set (label-free)
    descriptions = sorted(set(bench["product_description"]))
    integrity: dict[str, Any] = {f"vispam_{s}_reviews": profile(text[s], INTEGRITY_FLAGS) for s in splits}
    integrity["vispam_raw_only_reviews"] = profile(raw_only["review_text"], INTEGRITY_FLAGS)
    integrity["vispam_raw_only_by_split"] = raw_only["split"].value_counts().sort_index().to_dict()
    integrity["vispam_unique_descriptions"] = profile(descriptions, INTEGRITY_FLAGS)
    integrity["vispam_unique_descriptions_html_kinds"] = {
        "entities": dict(Counter(m.group(0).lower() for d in descriptions for m in HTML_ENTITY.finditer(d))),
        "tags": dict(Counter(m.group(1).lower() for d in descriptions for m in HTML_TAG.finditer(d)))}
    integrity["vispam_unique_product_names"] = profile(sorted(set(bench["product_name"])), INTEGRITY_FLAGS)
    for s in splits:
        integrity[f"visd4sa_{s}"] = profile(uit_text[s], INTEGRITY_FLAGS)
    for v, ds in lives.items():
        integrity[f"live_{v}_reviews"] = profile([r["text"] for r in ds.reviews], INTEGRITY_FLAGS)
        integrity[f"live_{v}_descriptions"] = profile([p["description"] for p in ds.products], INTEGRITY_FLAGS)
        integrity[f"live_{v}_validation"] = validate_live(ds, since="2024-01-01" if v != "v1" else "2025-01-01")
    integrity["viocd"] = profile(viocd["review"], INTEGRITY_FLAGS)
    report["integrity"] = integrity

    # 2. Phenomenon coverage on development data only
    flags = INTEGRITY_FLAGS[:0] + PHENOMENON_FLAGS
    report["coverage_development_only"] = {
        "vispam_train": profile(train["review_text"], flags, informal),
        "vispam_train_by_label": profile_by(train["review_text"], train["label"], flags, informal),
        "vispam_train_by_platform": profile_by(train["review_text"], train["platform"], flags, informal),
        "visd4sa_train": profile(uit_text["train"], flags, informal),
        "viocd_by_domain": profile_by(viocd["review"], viocd["domain"], flags, informal),
        "vilexnorm_original": profile(vilex["original"], ("informal_token", "no_diacritics"), informal),
    }

    # 3. Spans of UIT-ViSD4SA
    report["visd4sa_spans"] = {s: {
        "spans": sum(len(c.spans) for c in uit[s]), "invalid": sum(c.invalid_spans for c in uit[s]),
        "end_beyond_text": sum(1 for c in uit[s] for sp in c.spans if sp.end > len(c.text)),
        "start_not_before_end": sum(1 for c in uit[s] for sp in c.spans if sp.start >= sp.end),
        "comments_with_invalid_span": sum(1 for c in uit[s] if c.invalid_spans)} for s in splits}

    # 4. Duplicates and cross-set leakage (counts only)
    all_uit = [t for s in splits for t in uit_text[s]]
    within_train = near_duplicates(text["train"], None, THRESHOLD, min_grams=MIN_GRAMS)
    labels = train["label"].to_numpy()
    conflicts = sum(labels[i] != labels[j] for i, j, _ in within_train.pairs)
    dup: dict[str, Any] = {
        "vispam_train_within": exact_duplicates_within(text["train"]) | {
            "near": within_train.summary() | {"near_pairs_with_different_labels": int(conflicts)}},
        "vispam_train_to_dev": _pair(text["dev"], text["train"]),
        "vispam_train_to_test": _pair(text["test"], text["train"]),
        "vispam_dev_to_test": _pair(text["test"], text["dev"]),
        "visd4sa_train_to_dev": _pair(uit_text["dev"], uit_text["train"]),
        "visd4sa_train_to_test": _pair(uit_text["test"], uit_text["train"]),
        "visd4sa_dev_to_test": _pair(uit_text["test"], uit_text["dev"]),
        "vispam_cross_split_case_sensitive_as_in_DATA_FACTS": {
            s: int(bench.loc[bench["split"] == s, "review_text"].map(_cs_key).isin(
                set(bench.loc[bench["split"] == "train", "review_text"].map(_cs_key))).sum()) for s in ("dev", "test")},
        "visd4sa_to_vispam": _against_vispam(all_uit, bench),
        "viocd_within": exact_duplicates_within(viocd["review"].tolist()),
        "viocd_to_vispam": _against_vispam(viocd["review"].tolist(), bench),
        "viocd_to_visd4sa": _pair(viocd["review"].tolist(), all_uit),
        "viocd_mobile_to_visd4sa": _pair(viocd.loc[viocd["domain"] == "mobile", "review"].tolist(), all_uit),
        "vilexnorm_to_vispam": _against_vispam(vilex["original"].tolist(), bench),
    }
    for v, ds in lives.items():
        live_text = [r["text"] for r in ds.reviews]
        dup[f"live_{v}_within"] = exact_duplicates_within(live_text)
        dup[f"live_{v}_to_vispam"] = _against_vispam(live_text, bench)
        dup[f"live_{v}_to_visd4sa"] = _pair(live_text, all_uit)
    versions = list(lives)
    for i, v in enumerate(versions):
        for w in versions[:i]:
            dup[f"live_{v}_to_{w}"] = _pair([r["text"] for r in lives[v].reviews], [r["text"] for r in lives[w].reviews])
    report["duplicates"] = dup

    # 5. Product-level leakage
    corpus_ids = {m.group(1) for k in bench["product_key"] for m in [TIKI_ID.search(k)] if m}
    names_by_split = {s: {normalize_description(n).lower() for n in bench.loc[bench["split"] == s, "product_name"]}
                      for s in splits}
    products: dict[str, Any] = {"vispam_tiki_product_ids": len(corpus_ids)}
    for v, ds in lives.items():
        live_names = [normalize_description(p["name"]).lower() for p in ds.products]
        products[f"live_{v}"] = {
            "products": len(ds.products),
            "product_id_in_vispam": sum(str(p["product_id"]) in corpus_ids for p in ds.products),
            "normalized_name_in_vispam": sum(any(n in names_by_split[s] for s in splits) for n in live_names)} | {
            f"normalized_name_in_vispam_{s}": sum(n in names_by_split[s] for n in live_names) for s in splits}
    for i, v in enumerate(versions):
        for w in versions[:i]:
            ids_w = {p["product_id"] for p in lives[w].products}
            names_w = {normalize_description(p["name"]).lower() for p in lives[w].products}
            products[f"live_{v}_products_in_{w}"] = sum(
                p["product_id"] in ids_w or normalize_description(p["name"]).lower() in names_w
                for p in lives[v].products)
    groups = product_groups(train)
    eval_rows = protected.eval_dev | protected.eval_test
    in_eval = train["row_id"].isin(eval_rows)
    eval_groups = set(groups[in_eval])
    mixed = groups.isin(eval_groups) & ~in_eval
    products["viettrust_eval"] = {
        "products": int(train.loc[in_eval, "product_key"].nunique()),
        "groups": len(eval_groups),
        "non_eval_train_rows_sharing_an_eval_product_group": int(mixed.sum()),
        "non_eval_products_sharing_an_eval_product_group": int(train.loc[mixed, "product_key"].nunique())}
    report["products"] = products

    atomic_write(out, (json.dumps(report, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({"duplicates": {k: v.get("near", v) if isinstance(v, dict) else v for k, v in dup.items()},
                      "products": products}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
