"""Frozen-manifest classical cross-validation with fitting-partition pipelines."""

from dataclasses import dataclass
from time import perf_counter
from typing import Any

import numpy as np
from numpy.typing import NDArray
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]

from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.evaluation import metrics
from reviewtrust.models.classical import make_classical
from reviewtrust.training.threading import configure_threadpools


@dataclass(frozen=True)
class CVResult:
    """Private OOF arrays plus public aggregate reports in original row order."""

    model_id: str
    C: float | None
    manifest_name: str
    row_ids: tuple[str, ...]
    oof_labels: NDArray[np.int64]
    oof_probabilities: NDArray[np.float64] | None
    fold_scores: list[dict[str, Any]]
    pooled: dict[str, Any]
    runtime_seconds: float

    def summary(self) -> dict[str, Any]:
        """Return aggregates only; no row identities, labels or predictions."""
        scores = [fold["macro_f1"] for fold in self.fold_scores]
        return {
            "model_id": self.model_id,
            "C": self.C,
            "manifest": self.manifest_name,
            "manifest_sha256": FOLD_HASHES[self.manifest_name],
            "seed": 42,
            "pooled": self.pooled,
            "folds": self.fold_scores,
            "fold_macro_f1_mean": float(np.mean(scores)),
            "fold_macro_f1_sd": float(np.std(scores, ddof=1)),
            "runtime_seconds": self.runtime_seconds,
        }


def score_predictions(labels: Any, predicted: Any, probabilities: Any = None) -> dict[str, Any]:
    """Produce the fixed-label report, with probability metrics only when available."""
    result = metrics.per_class_report(labels, predicted)
    result["confusion_counts"] = metrics.confusion(labels, predicted).tolist()
    result["confusion_row_normalized"] = metrics.confusion(labels, predicted, normalize=True).tolist()
    if probabilities is not None:
        result.update(
            {
                "nll": metrics.nll(labels, probabilities),
                "brier": metrics.brier(labels, probabilities),
                "ece15_top": metrics.ece15_top(labels, probabilities),
                "binary_log_loss": metrics.binary_log_loss_any_spam(labels, probabilities),
                "binary_brier": metrics.binary_brier_any_spam(labels, probabilities),
                "ece15_q": metrics.ece15_q(labels, probabilities),
                "average_precision": metrics.average_precision_any_spam(labels, probabilities),
                "roc_auc": metrics.roc_auc_any_spam(labels, probabilities),
            }
        )
    return result


def run_classical_cv(model_id: str, C: float | None, manifest_name: str, df: Any) -> CVResult:
    """Fit a new pipeline in each frozen Train fold and cover every row once."""
    configure_threadpools()
    if manifest_name not in FOLD_HASHES or not {"row_id", "split", "label"} <= set(df.columns):
        raise ValueError("CV requires a registered manifest and canonical labeled Train rows.")
    mapping = load_manifest(manifest_name)
    row_ids = tuple(df["row_id"])
    if (
        not df["split"].eq("train").all()
        or row_ids != tuple(f"train:{i}" for i in range(len(df)))
        or set(row_ids) != set(mapping)
        or not df["label"].isin([0, 1, 2, 3]).all()
    ):
        raise ValueError("CV requires the complete Train population in original order.")
    columns = ["light_text", "segmented_text"]
    if model_id == "M1c":
        columns += ["copy_containment", "product_category"]
    if not set(columns) <= set(df.columns):
        raise ValueError("Prepared CV feature columns are missing.")
    folds = np.asarray([mapping[row_id] for row_id in row_ids])
    n_folds = 5 if "5" in manifest_name else 3
    if set(folds.tolist()) != set(range(n_folds)):
        raise ValueError("Frozen scoring folds are incomplete.")
    labels = np.asarray(df["label"], dtype=np.int64)
    oof = np.full(len(df), -1, dtype=np.int64)
    probabilistic = model_id not in ("M2", "M2w")
    probabilities = np.full((len(df), 4), np.nan) if probabilistic else None
    reports: list[dict[str, Any]] = []
    start = perf_counter()
    for fold in range(n_folds):
        fitting, scoring = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        if manifest_name.startswith("gcv") and (
            "product_group" not in df.columns
            or set(df.iloc[fitting]["product_group"]) & set(df.iloc[scoring]["product_group"])
        ):
            raise ValueError("Product-group folds must be disjoint.")
        model = make_classical(model_id, C)
        fold_start = perf_counter()
        with threadpool_limits(limits=2):
            model.fit(df.iloc[fitting][columns], labels[fitting])
            oof[scoring] = model.predict(df.iloc[scoring][columns])
            if probabilities is not None:
                p = model.predict_proba(df.iloc[scoring][columns])
                classes = np.asarray(model.named_steps["classifier"].classes_, dtype=np.int64)
                probabilities[np.ix_(scoring, classes)] = p
        report = score_predictions(
            labels[scoring], oof[scoring], None if probabilities is None else probabilities[scoring]
        )
        report.update(
            fold=fold,
            fitting_rows=len(fitting),
            scoring_rows=len(scoring),
            runtime_seconds=perf_counter() - fold_start,
        )
        reports.append(report)
    if np.any(oof < 0) or (probabilities is not None and not np.isfinite(probabilities).all()):
        raise RuntimeError("OOF coverage or probability integrity failed.")
    return CVResult(
        model_id,
        C,
        manifest_name,
        row_ids,
        oof,
        probabilities,
        reports,
        score_predictions(labels, oof, probabilities),
        perf_counter() - start,
    )
