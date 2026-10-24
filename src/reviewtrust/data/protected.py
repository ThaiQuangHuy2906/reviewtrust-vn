"""Texts and products that an unlabelled development pool must not copy or reuse (D-40, D-41).

Protected texts: ViSpamReviews Train/Dev/Test, UIT-ViSD4SA Test, the VietTrust-Eval/Anchor rows and every
VietTrust-Live review. Protected products: benchmark products of the same platform (by the platform's product
ID) and VietTrust-Live products. Everything is read from the private data folder; nothing here is printed.
"""

from __future__ import annotations

import re
from pathlib import Path

from reviewtrust.data.eval_sets import ProtectedRows
from reviewtrust.data.live import LIVE_PATHS, load_live
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark

PRODUCT_ID_PATTERNS = {
    "shopee": re.compile(r"-i\.(\d+)\.(?P<id>\d+)"),
    "tiki": re.compile(r"-p(?P<id>\d+)\.html"),
}
"""How a benchmark ``product_key`` URL carries the platform's product ID (sources absent here have none)."""
LIVE_VERSIONS = ("v1", "v3")  # v2 is empty by rule (D-33)


def protected_texts(data: Path) -> dict[str, list[str]]:
    """Every text a development record must not copy: benchmark splits, UIT Test, Eval/Anchor and Live."""
    repo = data / "raw" / "vispamdetection"
    bench = load_benchmark(repo, splits=("train", "dev", "test"), with_labels=False)
    protected = ProtectedRows.from_manifests(data / "manifests")
    by_row = dict(zip(bench["row_id"], bench["review_text"], strict=True))
    out = {
        f"vispam_{s}": bench.loc[bench["split"] == s, "review_text"].tolist()
        for s in ("train", "dev", "test")
    }
    out["visd4sa_test"] = [c.text for c in load_visd4sa(data / "raw" / "UIT-ViSD4SA", "test")]
    out["viettrust_eval_and_anchor"] = [by_row[r] for r in sorted(protected.rows(("dev", "test")))]
    out["viettrust_live"] = [
        r["text"] for v in LIVE_VERSIONS for r in load_live(data / LIVE_PATHS[v], v).reviews
    ]
    return out


def benchmark_context(data: Path, source: str) -> tuple[set[str], list[str], list[str]]:
    """Benchmark product IDs of ``source`` (empty if its URLs carry none), descriptions and names."""
    bench = load_benchmark(
        data / "raw" / "vispamdetection", splits=("train", "dev", "test"), with_labels=False
    )
    pattern = PRODUCT_ID_PATTERNS.get(source)
    ids: set[str] = set()
    if pattern is not None:
        ids = {m.group("id") for k in bench["product_key"] for m in [pattern.search(str(k))] if m}
    return (
        ids,
        bench["product_description"].unique().tolist(),
        bench["product_name"].unique().tolist(),
    )


def live_products(data: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Tiki product IDs and names of every VietTrust-Live version (excluded from Tiki-Extra, D-41)."""
    ids: set[str] = set()
    names: set[str] = set()
    for version in LIVE_VERSIONS:
        live = load_live(data / LIVE_PATHS[version], version)
        for p in live.products:
            ids.add(str(p["product_id"]))
            names.add(str(p["name"]))
    return frozenset(ids), frozenset(names)
