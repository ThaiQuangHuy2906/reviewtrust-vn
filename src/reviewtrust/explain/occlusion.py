"""Whole-word mask occlusion attributions for ReviewGuard (ML_SPEC §14)."""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from reviewtrust.aggregation.decision import check_probability_invariants
from reviewtrust.constants import LABELS
from reviewtrust.models.backbones import EncodedInput
from reviewtrust.training.calibration_run import _softmax_f64
from reviewtrust.training.neural import NeuralExample

EXPLANATION_METHOD: Final = "word_mask_occlusion_v1"
MAX_EVALUATED_WORDS: Final = 128
TOP_K: Final = 5
OCCLUSION_BATCH_SIZE: Final = 16


@dataclass(frozen=True)
class PreparedReview:
    """Single-pass normalized, segmented, and encoded review shared by /analyze and /explain."""

    units: tuple[str, ...]
    encoded: EncodedInput
    display_units: tuple[str, ...]
    display_text: str
    eligible_word_indices: tuple[int, ...]


def build_prepared_review(units: Sequence[str], encoded: EncodedInput) -> PreparedReview:
    """Derive display units and eligible 0-based word indices aligned with EncodedInput."""
    unit_tuple = tuple(units)
    eligible = tuple(
        sorted(
            {
                word_id
                for word_id, special in zip(encoded.word_ids, encoded.special_tokens_mask, strict=True)
                if word_id is not None and special == 0
            }
        )
    )
    if not eligible:
        raise ValueError("Encoded review contains no eligible content word units.")
    if eligible[-1] >= len(unit_tuple):
        raise ValueError("Encoded word_ids exceed prepared word units.")
    display_units = unit_tuple[: eligible[-1] + 1]
    if any(not unit or any(ch.isspace() for ch in unit) for unit in display_units):
        raise ValueError("Display word units must be non-empty whitespace-free tokens.")
    return PreparedReview(
        units=unit_tuple,
        encoded=encoded,
        display_units=display_units,
        display_text=" ".join(display_units),
        eligible_word_indices=eligible,
    )


def explanation_target(
    probabilities: NDArray[np.float64], label: str, state: str,
) -> tuple[str, float]:
    """Fix the attribution target from the baseline decision state (ML_SPEC §14)."""
    if state == "NO_SPAM_TOP":
        return "NO-SPAM", float(probabilities[0])
    if state == "MIXED_EVIDENCE":
        return "ANY-SPAM", float(1.0 - probabilities[0])
    if state == "SPAM_TOP":
        if label not in LABELS or label == "NO-SPAM":
            raise ValueError("SPAM_TOP state requires a spam predicted label.")
        return label, float(probabilities[LABELS.index(label)])
    raise ValueError(f"Unknown decision state: {state}")


def _target_from_probabilities(probabilities: NDArray[np.float64], target: str) -> float:
    if target == "ANY-SPAM":
        return float(1.0 - probabilities[0])
    return float(probabilities[LABELS.index(target)])


def build_masked_examples(
    encoded: EncodedInput, word_indices: Sequence[int], mask_token_id: int,
) -> list[NeuralExample]:
    """Replace all non-special subword IDs of each target word unit with mask_token_id."""
    if type(mask_token_id) is not int or mask_token_id < 0:
        raise ValueError("Tokenizer mask_token_id must be a nonnegative integer.")
    examples: list[NeuralExample] = []
    for word_index in word_indices:
        masked_ids = tuple(
            mask_token_id if (special == 0 and word_id == word_index) else token_id
            for token_id, word_id, special in zip(
                encoded.input_ids, encoded.word_ids, encoded.special_tokens_mask, strict=True,
            )
        )
        if masked_ids == encoded.input_ids and not any(
            special == 0 and word_id == word_index and token_id == mask_token_id
            for token_id, word_id, special in zip(
                encoded.input_ids, encoded.word_ids, encoded.special_tokens_mask, strict=True,
            )
        ):
            raise ValueError(f"Word index {word_index} has no maskable content token.")
        examples.append(
            NeuralExample(
                row_id=f"occlusion:{word_index}",
                input_ids=masked_ids,
                special_tokens_mask=encoded.special_tokens_mask,
                label=None,
            )
        )
    return examples


def unavailable_explanation(
    *,
    reason: str,
    target: str,
    baseline_probability: float,
    display_text: str | None = None,
    eligible_words: int = 0,
) -> dict[str, Any]:
    """Return a valid unavailable explanation payload preserving baseline semantics."""
    return {
        "status": "unavailable",
        "method": EXPLANATION_METHOD,
        "reason": reason,
        "target": target,
        "baseline_probability": baseline_probability,
        "display_text": display_text,
        "evaluated_words": 0,
        "eligible_words": eligible_words,
        "top_positive": [],
        "top_negative": [],
    }


def explain_word_occlusion(
    prepared: PreparedReview,
    baseline_probabilities: NDArray[np.float64],
    baseline_label: str,
    baseline_state: str,
    *,
    mask_token_id: int,
    score_batch: Callable[[Sequence[NeuralExample]], NDArray[np.float32]],
    temperature: float,
    deadline: float | None = None,
    batch_size: int = OCCLUSION_BATCH_SIZE,
    max_words: int = MAX_EVALUATED_WORDS,
    top_k: int = TOP_K,
) -> dict[str, Any]:
    """Compute whole-word mask occlusion attributions in bounded batches (ML_SPEC §14)."""
    if batch_size < 1 or max_words < 1 or top_k < 1:
        raise ValueError("Occlusion batch_size, max_words and top_k must be positive.")
    check_probability_invariants(baseline_probabilities)
    target, baseline_target = explanation_target(baseline_probabilities, baseline_label, baseline_state)
    eligible = prepared.eligible_word_indices
    to_evaluate = eligible[:max_words]
    attributions: list[tuple[int, float]] = []

    for start in range(0, len(to_evaluate), batch_size):
        if deadline is not None and time.monotonic() >= deadline:
            return unavailable_explanation(
                reason="TIMEOUT",
                target=target,
                baseline_probability=baseline_target,
                display_text=prepared.display_text,
                eligible_words=len(eligible),
            )
        chunk_indices = to_evaluate[start : start + batch_size]
        examples = build_masked_examples(prepared.encoded, chunk_indices, mask_token_id)
        logits = score_batch(examples)
        if logits.shape != (len(examples), len(LABELS)) or not np.isfinite(logits).all():
            raise ValueError("Invalid occlusion logits.")
        if deadline is not None and time.monotonic() >= deadline:
            return unavailable_explanation(
                reason="TIMEOUT",
                target=target,
                baseline_probability=baseline_target,
                display_text=prepared.display_text,
                eligible_words=len(eligible),
            )
        probs = _softmax_f64(logits.astype(np.float64), temperature)
        for word_index, row_probs in zip(chunk_indices, probs, strict=True):
            check_probability_invariants(row_probs)
            masked_target = _target_from_probabilities(row_probs, target)
            delta = baseline_target - masked_target
            if not math.isfinite(delta):
                raise ValueError("Non-finite occlusion attribution.")
            attributions.append((word_index, delta))

    positives = sorted(
        ((idx, delta) for idx, delta in attributions if delta > 0.0),
        key=lambda item: (-item[1], item[0]),
    )[:top_k]
    negatives = sorted(
        ((idx, delta) for idx, delta in attributions if delta < 0.0),
        key=lambda item: (item[1], item[0]),
    )[:top_k]

    status = "partial" if len(eligible) > max_words else "complete"
    return {
        "status": status,
        "method": EXPLANATION_METHOD,
        "reason": None,
        "target": target,
        "baseline_probability": baseline_target,
        "display_text": prepared.display_text,
        "evaluated_words": len(to_evaluate),
        "eligible_words": len(eligible),
        "top_positive": [
            {"word_index": idx, "word": prepared.display_units[idx], "delta": delta}
            for idx, delta in positives
        ],
        "top_negative": [
            {"word_index": idx, "word": prepared.display_units[idx], "delta": delta}
            for idx, delta in negatives
        ],
    }
