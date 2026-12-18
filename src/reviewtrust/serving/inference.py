"""M1 preprocessing and inference outside the event loop."""

import time
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd

from reviewtrust.aggregation.decision import check_probability_invariants, decision_state
from reviewtrust.constants import LABELS
from reviewtrust.serving.bundle import LoadedBundle
from reviewtrust.serving.errors import ReviewInputError
from reviewtrust.text.normalize import project_light_v2

LABELS_VI = {
    "NO-SPAM": "Review bình thường",
    "SPAM-1": "Nội dung quảng cáo hoặc gây hiểu nhầm",
    "SPAM-2": "Chỉ nói về thương hiệu, người bán hoặc giao hàng",
    "SPAM-3": "Không phải nội dung review có nghĩa",
}


class SegmenterProtocol(Protocol):
    """The D05 operations required by M1 serving."""

    def normalize_tone(self, text: str) -> str: ...

    def segment(self, text: str) -> str: ...


@dataclass(frozen=True)
class PreparedReview:
    """The two exact M1 feature views of one raw review."""

    light_text: str
    segmented_text: str


def prepare_m1_review(
    raw_text: str, segmenter: SegmenterProtocol, *, case_policy: str = "A",
) -> PreparedReview:
    """Prepare the char view and the registered A or C word view from raw text."""
    if case_policy not in {"A", "C"}:
        raise ValueError("Unsupported M1 case policy.")
    light_text = project_light_v2(raw_text)
    if not light_text:
        raise ReviewInputError("EMPTY_REVIEW")
    if len(light_text) > 3_000:
        raise ReviewInputError("TEXT_TOO_LONG")
    word_text = light_text.lower() if case_policy == "C" else light_text
    tone_text = segmenter.normalize_tone(word_text)
    segmented_text = segmenter.segment(tone_text)
    if not isinstance(segmented_text, str) or not segmented_text.strip():
        raise RuntimeError("The segmenter returned no usable M1 word view.")
    return PreparedReview(light_text=light_text, segmented_text=segmented_text)


class InferenceService:
    """Run the verified M1 handoff with one shared D05 segmenter."""

    def __init__(self, bundle: LoadedBundle, segmenter: SegmenterProtocol) -> None:
        self.bundle = bundle
        self.segmenter = segmenter

    def prepare(self, raw_text: str) -> PreparedReview:
        """Normalize and segment one raw review once using the bundle case policy."""
        return prepare_m1_review(raw_text, self.segmenter, case_policy=self.bundle.case_policy)

    def predict_prepared(
        self, prepared: PreparedReview, *, context_supplied: bool = False,
    ) -> dict[str, object]:
        """Score an already-prepared M1 review without repeating preprocessing."""
        started = time.perf_counter()
        frame = pd.DataFrame(
            {"light_text": [prepared.light_text], "segmented_text": [prepared.segmented_text]}
        )
        output = np.asarray(self.bundle.model.predict_proba(frame), dtype=np.float64)
        if output.shape != (1, 4):
            raise ValueError("Invalid M1 output shape.")
        probabilities = output[0]
        check_probability_invariants(probabilities)
        predicted_index = int(np.argmax(probabilities))
        label = LABELS[predicted_index]
        values = [float(value) for value in probabilities]
        warnings = ["M1_UNCALIBRATED_SMOKE"]
        if context_supplied:
            warnings.append("CONTEXT_NOT_USED_M1")
        return {
            "label": label,
            "label_vi": LABELS_VI[label],
            "decision_state": decision_state(probabilities),
            "probabilities": dict(zip(LABELS, values, strict=True)),
            "spam_probability": 1.0 - values[0],
            "warnings": warnings,
            "timing_ms": max(0, round((time.perf_counter() - started) * 1000)),
        }

    def predict(self, raw_text: str, *, context_supplied: bool = False) -> dict[str, object]:
        """Return one full-precision prediction without using product context."""
        started = time.perf_counter()
        prepared = self.prepare(raw_text)
        result = self.predict_prepared(prepared, context_supplied=context_supplied)
        result["timing_ms"] = max(0, round((time.perf_counter() - started) * 1000))
        return result

    def warm_up(self) -> None:
        """Exercise normalization, Java segmentation, TF-IDF and M1 arrays once."""
        self.predict("Pin dùng tốt, giao hàng nhanh.")
