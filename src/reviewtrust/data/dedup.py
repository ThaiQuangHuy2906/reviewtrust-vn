"""Exact and near-duplicate detection between text collections, reported as counts.

Used for leakage audits (Train vs Dev/Test, corpus vs corpus, collected data vs every benchmark text) and to
exclude near-copies of protected texts from any additional training pool. Official benchmark rows are never
removed because of these counts (AGENTS rule 4); the counts are reported.

Near-duplicates: Jaccard similarity of character 5-gram sets of the duplicate key (NFC, lowercase, whitespace
collapsed), computed exactly in row chunks. Texts with fewer than ``min_grams`` distinct 5-grams are compared
by exact key only, because short reviews ("tốt", "ok") collide by chance and say nothing about leakage.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

_WS = re.compile(r"\s+")


def dup_key(text: str) -> str:
    """Duplicate key used by ``scripts/insight_data_facts.py``: NFC, lowercase, whitespace collapsed,
    stripped."""
    return _WS.sub(" ", unicodedata.normalize("NFC", text).lower()).strip()


def exact_overlap(a: Sequence[str], b: Sequence[str]) -> dict[str, int]:
    """How many rows of ``a`` have an exact key match in ``b`` and how many distinct keys are shared."""
    ka = [dup_key(t) for t in a]
    kb = {dup_key(t) for t in b}
    return {
        "rows_a": len(a),
        "rows_b": len(b),
        "rows_a_in_b": sum(k in kb for k in ka),
        "shared_keys": len(set(ka) & kb),
    }


def exact_duplicates_within(texts: Sequence[str]) -> dict[str, int]:
    """Rows that share their key with another row, and the number of such groups."""
    keys = [dup_key(t) for t in texts]
    counts: dict[str, int] = {}
    for k in keys:
        counts[k] = counts.get(k, 0) + 1
    groups = [c for c in counts.values() if c > 1]
    return {"rows": len(texts), "duplicate_rows": sum(groups), "duplicate_groups": len(groups)}


@dataclass(frozen=True)
class NearDuplicates:
    """Pairs with Jaccard ≥ threshold; indices refer to the input sequences (kept in memory, never
    published)."""

    pairs: tuple[tuple[int, int, float], ...]
    eligible_a: int
    eligible_b: int
    threshold: float

    def summary(self) -> dict[str, float | int]:
        """Aggregate counts that are safe to publish."""
        return {
            "threshold": self.threshold,
            "eligible_a": self.eligible_a,
            "eligible_b": self.eligible_b,
            "pairs": len(self.pairs),
            "rows_a_matched": len({i for i, _, _ in self.pairs}),
            "rows_b_matched": len({j for _, j, _ in self.pairs}),
            "rows_involved_if_same_collection": len(
                {i for i, _, _ in self.pairs} | {j for _, j, _ in self.pairs}
            ),
        }


def near_duplicates(
    a: Sequence[str],
    b: Sequence[str] | None = None,
    threshold: float = 0.8,
    n: int = 5,
    min_grams: int = 10,
    chunk: int = 512,
) -> NearDuplicates:
    """Find near-duplicate pairs between ``a`` and ``b`` (or within ``a`` when ``b`` is None, pairs i < j)."""
    within = b is None
    b_texts: Sequence[str] = a if b is None else b
    ka = [dup_key(t) for t in a]
    kb = ka if within else [dup_key(t) for t in b_texts]
    vec = CountVectorizer(analyzer="char", ngram_range=(n, n), lowercase=False, binary=True, dtype=np.int32)
    vec.fit(ka if within else ka + kb)
    xa = vec.transform(ka).tocsr()
    xb = xa if within else vec.transform(kb).tocsr()
    size_a = np.asarray(xa.sum(axis=1)).ravel()
    size_b = size_a if within else np.asarray(xb.sum(axis=1)).ravel()
    ok_a = np.flatnonzero(size_a >= min_grams)
    ok_b = ok_a if within else np.flatnonzero(size_b >= min_grams)
    pairs: list[tuple[int, int, float]] = []
    if len(ok_a) and len(ok_b):
        xb_t = xb[ok_b].T.tocsc()
        for start in range(0, len(ok_a), chunk):
            rows = ok_a[start : start + chunk]
            inter = (xa[rows] @ xb_t).toarray().astype(np.float32)
            union = size_a[rows][:, None] + size_b[ok_b][None, :] - inter
            jac = np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)
            hit_r, hit_c = np.nonzero(jac >= threshold)
            for r, c in zip(hit_r.tolist(), hit_c.tolist(), strict=True):
                i, j = int(rows[r]), int(ok_b[c])
                if within and j <= i:
                    continue
                pairs.append((i, j, float(jac[r, c])))
    return NearDuplicates(tuple(pairs), len(ok_a), len(ok_b), threshold)
