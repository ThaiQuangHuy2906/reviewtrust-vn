"""Data diagnostic DX1 on Train only: product memorization (row vs product-group CV) and raw vs normalized text.

Usage:
    python -X utf8 -I scripts/diagnostic_cv.py data reproducibility/diagnostics/dx1_char_lr.json

DX1 = character TF-IDF (char_wb 3-5, min_df 2, sublinear tf, no lowercasing; the character branch of M1) →
LogisticRegression(C=1, lbfgs, max_iter 2000, class_weight None), fitted inside each fitting partition of the
frozen ``cv5_row`` and ``gcv5_product`` manifests, on raw ``comment`` text and on ``project_light_v1`` text.
It is **not** a registered ladder model (no word branch, because segmentation is ROADMAP D05) and selects
nothing: it measures data effects only (decision D-35). Dev and Test are not read. Outputs aggregate metrics
(pooled out-of-fold macro-F1 = ML_SPEC §1.1, per-class F1, per-fold macro-F1); no prediction is stored.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import sklearn
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

from reviewtrust.constants import LABELS
from reviewtrust.data.manifests import load_manifest
from reviewtrust.data.storage import atomic_write, json_bytes
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.text.normalize import project_light_v1

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {  # reproducibility/folds.md
    "cv5_row": "4b03b9d003fcaaba8b8ec0f67f9dd6ef1293a3226e01b8839a24a6f293f03213",
    "gcv5_product": "107ca5ddfc84e7d24e99249572aeff860c50b3f440e411c36c3ca1e20267e75e",
}


def fit_fold(texts: np.ndarray, y: np.ndarray, fit_idx: np.ndarray, score_idx: np.ndarray) -> np.ndarray:
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True, lowercase=False)
    x_fit = vec.fit_transform(texts[fit_idx])  # vocabulary and IDF from the fitting partition only
    clf = LogisticRegression(C=1.0, solver="lbfgs", max_iter=2000)
    clf.fit(x_fit, y[fit_idx])
    return np.asarray(clf.predict(vec.transform(texts[score_idx])))


def macro(y: np.ndarray, p: np.ndarray) -> float:
    return float(f1_score(y, p, labels=[0, 1, 2, 3], average="macro", zero_division=0))


def main(data: Path, out: Path) -> None:
    train = load_benchmark(data / "raw" / "vispamdetection")
    y = train["label"].to_numpy()
    views = {"raw": train["review_text"].to_numpy(dtype=object),
             "project_light_v1": train["review_text"].map(project_light_v1).to_numpy(dtype=object)}
    report: dict[str, Any] = {"generator": "scripts/diagnostic_cv.py (VietTrust)", "model": "DX1 char_wb TF-IDF + LR",
                              "sklearn": sklearn.__version__, "rows": len(y), "runs": {}}
    for manifest in ("cv5_row", "gcv5_product"):
        assign = load_manifest(manifest, data / "manifests", expected_sha256=EXPECTED[manifest])
        folds = np.array([assign[r] for r in train["row_id"]])
        for view, texts in views.items():
            start = time.time()
            jobs = [(np.flatnonzero(folds != f), np.flatnonzero(folds == f)) for f in range(5)]
            preds = Parallel(n_jobs=-1)(delayed(fit_fold)(texts, y, a, b) for a, b in jobs)
            oof = np.empty_like(y)
            for (_, score_idx), p in zip(jobs, preds, strict=True):
                oof[score_idx] = p
            per_class = f1_score(y, oof, labels=[0, 1, 2, 3], average=None, zero_division=0)
            report["runs"][f"{manifest}:{view}"] = {
                "pooled_oof_macro_f1": round(macro(y, oof), 4),
                "per_class_f1": {LABELS[k]: round(float(v), 4) for k, v in enumerate(per_class)},
                "fold_macro_f1": [round(macro(y[b], p), 4) for (_, b), p in zip(jobs, preds, strict=True)],
                "seconds": round(time.time() - start, 1)}
            print(manifest, view, report["runs"][f"{manifest}:{view}"]["pooled_oof_macro_f1"], flush=True)
    runs = report["runs"]
    report["differences"] = {
        "row_minus_group_raw": round(runs["cv5_row:raw"]["pooled_oof_macro_f1"]
                                     - runs["gcv5_product:raw"]["pooled_oof_macro_f1"], 4),
        "row_minus_group_light": round(runs["cv5_row:project_light_v1"]["pooled_oof_macro_f1"]
                                       - runs["gcv5_product:project_light_v1"]["pooled_oof_macro_f1"], 4),
        "light_minus_raw_row": round(runs["cv5_row:project_light_v1"]["pooled_oof_macro_f1"]
                                     - runs["cv5_row:raw"]["pooled_oof_macro_f1"], 4),
        "light_minus_raw_group": round(runs["gcv5_product:project_light_v1"]["pooled_oof_macro_f1"]
                                       - runs["gcv5_product:raw"]["pooled_oof_macro_f1"], 4),
    }
    atomic_write(out, json_bytes(report))
    print(json.dumps(report["differences"]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
