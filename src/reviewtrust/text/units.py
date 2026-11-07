"""Explicit preprocessing paths and word units for the three backbones."""

from typing import Protocol, runtime_checkable

from reviewtrust.text.normalize import project_light_v2, tone_normalize

_BACKBONES = {
    "phobert": "phobert",
    "vinai/phobert-base": "phobert",
    "visobert": "visobert",
    "uitnlp/visobert": "visobert",
    "bamibert": "bamibert",
    "Qualcomm-AI-Research/BamiBERT": "bamibert",
}


class SegmentText(Protocol):
    """A segmenter consumes tone-normalized text, without decoding entities."""

    def segment(self, text: str) -> str:
        """Return segmented text."""
        ...


@runtime_checkable
class _ToneNormalizer(Protocol):
    def normalize_tone(self, text: str) -> str:
        """Use the segmenter's verified table."""
        ...


def prepare_text(raw_text: str, backbone: str, segmenter: SegmentText | None = None) -> str:
    """Prepare one raw input once for the named backbone."""
    if backbone not in _BACKBONES:
        raise ValueError("Unknown backbone.")
    light = project_light_v2(raw_text)
    if _BACKBONES[backbone] != "phobert":
        return light
    if segmenter is None:
        raise ValueError("PhoBERT requires a segmenter.")
    toned = (
        segmenter.normalize_tone(light) if isinstance(segmenter, _ToneNormalizer) else tone_normalize(light)
    )
    return segmenter.segment(toned)


def word_units(text: str, backbone: str) -> list[str]:
    """Split prepared text: segmented PhoBERT words or raw-backbone tokens."""
    if backbone not in _BACKBONES:
        raise ValueError("Unknown backbone.")
    return text.split()
