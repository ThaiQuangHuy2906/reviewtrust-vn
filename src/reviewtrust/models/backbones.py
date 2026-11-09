"""Pinned backbone loading and whole-word tokenizer adapters.

The default config is the repository's D02 record. Installed wheels should
receive an explicit config path; this module never resolves a new revision.
"""

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import yaml

from reviewtrust.text.units import SegmentText, prepare_text, word_units
from reviewtrust.text.windows import (
    EncodedDescription,
    encode_description,
    encode_review,
    pack_windows,
)

if TYPE_CHECKING:
    from torch import nn

_EXPECTED_IDS = {
    "phobert": "vinai/phobert-base",
    "visobert": "uitnlp/visobert",
    "bamibert": "Qualcomm-AI-Research/BamiBERT",
}


@dataclass(frozen=True)
class BackboneSpec:
    """A pretrained resource at an immutable Hugging Face commit."""

    name: str
    hf_id: str
    revision: str
    segmented: bool
    licence: str
    use_fast: bool = False
    use_safetensors: bool = False


def load_backbone_specs(path: Path | str | None = None) -> dict[str, BackboneSpec]:
    """Read and validate the three existing D02 pins without network access."""
    source = Path(path) if path is not None else Path(__file__).resolve().parents[3] / "configs/backbones.yaml"
    config = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.get("version") != "backbones_v1":
        raise ValueError("Expected the versioned D02 backbone config.")
    entries = config.get("backbones")
    if not isinstance(entries, dict) or set(entries) != set(_EXPECTED_IDS):
        raise ValueError("The config must contain the three registered backbones.")
    specs: dict[str, BackboneSpec] = {}
    for name, expected_id in _EXPECTED_IDS.items():
        item = entries[name]
        if not isinstance(item, dict) or item.get("hf_id") != expected_id:
            raise ValueError("Unregistered backbone resource.")
        revision = item.get("revision")
        if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
            raise ValueError("Backbone revision must be a pinned 40-character commit.")
        segmented = item.get("segmented")
        use_fast = item.get("use_fast", True)
        use_safetensors = item.get("use_safetensors")
        if not all(type(value) is bool for value in (segmented, use_fast, use_safetensors)):
            raise ValueError("Backbone tokenizer and weight flags must be booleans.")
        if segmented != (name == "phobert") or (name == "phobert" and use_fast):
            raise ValueError("PhoBERT requires segmented input and its slow tokenizer.")
        licence = item.get("licence")
        if not isinstance(licence, str) or not licence:
            raise ValueError("Backbone licence evidence is required.")
        specs[name] = BackboneSpec(
            name, expected_id, revision, cast(bool, segmented), licence,
            cast(bool, use_fast), cast(bool, use_safetensors),
        )
    return specs


class _BackboneRegistry(Mapping[str, BackboneSpec]):
    """Load repository config on access, so importing an installed wheel works."""

    def __getitem__(self, key: str) -> BackboneSpec:
        if key not in _EXPECTED_IDS:
            raise KeyError(key)
        return load_backbone_specs()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(_EXPECTED_IDS)

    def __len__(self) -> int:
        return len(_EXPECTED_IDS)


BACKBONES: Mapping[str, BackboneSpec] = _BackboneRegistry()


def load_backbone(spec: BackboneSpec, *, local_files_only: bool = False) -> "nn.Module":
    """Load pretrained weights using the recorded revision and no remote code."""
    from torch import nn
    from transformers import AutoModel

    return cast(nn.Module, AutoModel.from_pretrained(
        spec.hf_id, revision=spec.revision, use_safetensors=spec.use_safetensors,
        trust_remote_code=False, local_files_only=local_files_only,
    ))


load_encoder = load_backbone


def load_tokenizer(spec: BackboneSpec, *, local_files_only: bool = False) -> Any:
    """Load the tokenizer from the same immutable revision as the encoder."""
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(
        spec.hf_id, revision=spec.revision, use_fast=False if spec.name == "phobert" else spec.use_fast,
        trust_remote_code=False, local_files_only=local_files_only,
    )


@dataclass(frozen=True)
class EncodedInput:
    """One unpadded sequence, including its two special tokens."""

    input_ids: tuple[int, ...]
    attention_mask: tuple[int, ...]
    special_tokens_mask: tuple[int, ...]
    word_ids: tuple[int | None, ...]
    truncated: bool
    warnings: tuple[str, ...]


class TokenizerAdapter:
    """Keep word units intact through the shared length and window policies.

    Joint prefix tokenization assigns word IDs even for PhoBERT's slow
    tokenizer. If a new word revises a tokenized suffix, the revised suffix
    belongs to that word. Token IDs always come from joint tokenization.
    """

    def __init__(self, tokenizer: Any, backbone: str) -> None:
        word_units("", backbone)  # Validate the registered preprocessing branch.
        if tokenizer.num_special_tokens_to_add(pair=False) != 2:
            raise ValueError("The registered length policy requires two special tokens.")
        if type(tokenizer.pad_token_id) is not int or tokenizer.pad_token_id < 0:
            raise ValueError("The tokenizer must declare its padding token ID.")
        self.tokenizer = tokenizer
        self.backbone = backbone
        self.pad_token_id: int = tokenizer.pad_token_id

    def _content_ids(self, text: str) -> list[int]:
        ids = self.tokenizer.encode(text, add_special_tokens=False, truncation=False)
        if not isinstance(ids, list) or any(type(token) is not int or token < 0 for token in ids):
            raise ValueError("Tokenizer must return nonnegative integer token IDs.")
        return cast(list[int], ids)

    def encode_units(self, units: Sequence[str]) -> EncodedInput:
        """Return at most 256 token IDs and aligned word IDs, without padding."""
        if any(not unit or any(char.isspace() for char in unit) for unit in units):
            raise ValueError("Word units must be nonempty whitespace-delimited tokens.")
        review = encode_review(units, self._content_ids)
        if not review.input_ids:
            raise ValueError("A review must contain at least one usable content token.")
        previous: list[int] = []
        mapping: list[int] = []
        for index in range(len(review.units)):
            current = self._content_ids(" ".join(review.units[:index + 1]))
            shared = 0
            while shared < min(len(previous), len(current)) and previous[shared] == current[shared]:
                shared += 1
            mapping = [*mapping[:shared], *([index] * (len(current) - shared))]
            previous = current
        content = list(review.input_ids)
        encoded = self.tokenizer(
            " ".join(review.units), add_special_tokens=True, padding=False,
            truncation=True, max_length=256, return_special_tokens_mask=True,
            return_attention_mask=False, return_token_type_ids=False,
        )
        ids = tuple(encoded["input_ids"])
        specials = tuple(encoded["special_tokens_mask"])
        if len(ids) != len(content) + 2 or len(specials) != len(ids) or len(ids) > 256:
            raise ValueError("Tokenizer violated the registered 256-token sequence policy.")
        if any(value not in (0, 1) for value in specials) or sum(specials) != 2:
            raise ValueError("Tokenizer special-token mask must identify exactly two special tokens.")
        if tuple(token for token, special in zip(ids, specials, strict=True) if not special) != tuple(content):
            raise ValueError("Adding special tokens changed the retained whole-word content IDs.")
        content_mapping = iter(mapping[:len(content)])
        aligned = tuple(None if special else next(content_mapping) for special in specials)
        return EncodedInput(ids, (1,) * len(ids), specials, aligned, review.truncated, review.warnings)

    def encode_prepared(self, text: str) -> EncodedInput:
        """Encode text already normalized and, for PhoBERT, segmented by D05."""
        return self.encode_units(word_units(text, self.backbone))

    def encode_raw(self, text: str, segmenter: SegmentText | None = None) -> EncodedInput:
        """Prepare raw user text exactly once, then apply the word-unit policy."""
        return self.encode_prepared(prepare_text(text, self.backbone, segmenter))

    def encode_description_prepared(
        self, text: str,
    ) -> tuple[tuple[EncodedInput, ...], EncodedDescription]:
        """Return selected L=254/K=4 windows with auditable coverage metadata."""
        units = word_units(text, self.backbone)
        description = encode_description(units, self._content_ids)
        windows = pack_windows(units, lambda candidate: len(self._content_ids(candidate)))
        encoded = tuple(self.encode_units(windows[index]) for index in description.indices)
        return encoded, description


def check_tokenizer_interfaces(
    path: Path | str | None = None, *, local_files_only: bool = False,
) -> dict[str, str]:
    """Check all pinned tokenizers on synthetic words before fitting any model."""
    checked = {}
    for name, spec in load_backbone_specs(path).items():
        tokenizer = load_tokenizer(spec, local_files_only=local_files_only)
        adapter = TokenizerAdapter(tokenizer, name)
        adapter.encode_units(("pin", "tốt"))
        checked[name] = type(tokenizer).__name__
    return checked
