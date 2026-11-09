"""Thirty independent liblinear models and joint development-set selection."""

import warnings
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline

from reviewtrust.constants import PAIRS
from reviewtrust.features.tfidf import make_tfidf


def pair_matrix(rows: list[frozenset[str]]) -> NDArray[np.int64]:
    """Encode the fixed thirty labels, preserving empty and mixed-polarity sets."""
    if not rows or any(not row <= set(PAIRS) for row in rows):
        raise ValueError("Expected nonempty rows with known pair labels.")
    return np.asarray([[int(pair in row) for pair in PAIRS] for row in rows], dtype=np.int64)


def check_train_support(gold: NDArray[np.int64]) -> None:
    """Fail before sklearn substitutes a constant estimator for a missing class."""
    if (
        gold.ndim != 2
        or gold.shape[1] != len(PAIRS)
        or gold.shape[0] == 0
        or not np.isin(gold, [0, 1]).all()
        or np.any(gold.sum(axis=0) == 0)
        or np.any(gold.sum(axis=0) == len(gold))
    ):
        raise ValueError("Every Train pair needs both positive and negative examples.")


def make_i1(C: float) -> Any:
    """Build the registered shared-C model, without weighting or resampling."""
    if C not in (0.5, 1, 2):
        raise ValueError("Unregistered I1 C.")
    return Pipeline(
        [
            ("tfidf", make_tfidf()),
            ("classifier", OneVsRestClassifier(LogisticRegression(C=C, solver="liblinear", random_state=42))),
        ]
    )


def fit_i1(model: Any, features: Any, gold: NDArray[np.int64]) -> dict[str, Any]:
    """Fit only supplied Train inputs; reject incomplete or unconverged fits."""
    check_train_support(gold)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            model.fit(features, gold)
        except ConvergenceWarning:
            raise ValueError("I1 fit did not converge; no Dev selection is permitted.") from None
    estimators = model.named_steps["classifier"].estimators_
    if len(estimators) != len(PAIRS):
        raise ValueError("I1 requires thirty fitted binary estimators.")
    iterations = [int(np.max(estimator.n_iter_)) for estimator in estimators]
    return {
        "converged": True,
        "iterations_by_pair": dict(zip(PAIRS, iterations, strict=True)),
        "max_iterations_run": max(iterations),
    }


def threshold_pairs(probs: Any, threshold: float) -> list[frozenset[str]]:
    """Apply one inclusive global threshold to finite independent probabilities."""
    p = np.asarray(probs, dtype=float)
    if (
        threshold not in (0.3, 0.4, 0.5)
        or p.ndim != 2
        or p.shape[1] != 30
        or not np.isfinite(p).all()
        or np.any((p < 0) | (p > 1))
    ):
        raise ValueError("Invalid I1 probabilities or threshold.")
    return [
        frozenset(pair for pair, value in zip(PAIRS, row, strict=True) if value >= threshold) for row in p
    ]


@dataclass(frozen=True)
class Trial:
    """One aggregate Dev score in the registered grid."""

    C: float
    threshold: float
    micro_f1: float


class UnresolvedTie(ValueError):
    """The contract does not order tied 0.3 and 0.4 when 0.5 is worse."""


def select_trial(trials: list[Trial]) -> Trial:
    """Use exact score ties, smaller C, then 0.5; stop on the unprovided case."""
    if not trials or any(not np.isfinite(t.micro_f1) for t in trials):
        raise ValueError("Expected finite grid scores.")
    best_score = max(t.micro_f1 for t in trials)
    best = [t for t in trials if t.micro_f1 == best_score]
    best_c = min(t.C for t in best)
    best = [t for t in best if t.C == best_c]
    if len(best) == 1:
        return best[0]
    preferred = [t for t in best if t.threshold == 0.5]
    if len(preferred) == 1:
        return preferred[0]
    raise UnresolvedTie("I1 threshold tie requires an owner decision before selection.")


def choose_threshold(probs: Any, gold: NDArray[np.int64]) -> float:
    """Select the registered threshold for one model with the same tie policy."""
    trials = []
    for threshold in (0.3, 0.4, 0.5):
        predicted = pair_matrix(threshold_pairs(probs, threshold))
        trials.append(
            Trial(0.5, threshold, float(f1_score(gold, predicted, average="micro", zero_division=0)))
        )
    return select_trial(trials).threshold
