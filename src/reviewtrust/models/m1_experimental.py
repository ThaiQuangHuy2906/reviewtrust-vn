"""Opt-in M1 case recipes and a separate versioned, uncalibrated array contract."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from reviewtrust.constants import LABELS
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import M1Arrays, _array, _load_m1_arrays
from reviewtrust.models.m1_recipe import recipe, validate_m1_recipe
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import Segmenter, load_segmenter_config, resource_metadata

SCHEMA = "m1_experimental_arrays_v1"


def make_experimental(policy: str, *, balanced: bool = False) -> Any:
    """Build only the fixed C=2, seed-42 M1 experiment; canonical factories stay unchanged."""
    if policy not in ("A", "B", "C") or type(balanced) is not bool:
        raise ValueError("Unsupported experimental M1 policy.")
    return make_classical("M1", C=2.0, lowercase=policy != "A").set_params(
        classifier__class_weight="balanced" if balanced else None
    )


class RawM1Adapter:
    """Prepare raw reviews for one case policy, retaining original display text."""

    def __init__(self, policy: str, segmenter: Any) -> None:
        if policy not in ("A", "B", "C"):
            raise ValueError("Unsupported experimental M1 case policy.")
        self.policy = policy
        self.segmenter = segmenter
        self._memo: dict[str, str] = {}

    def prepare(self, texts: list[str]) -> Any:
        """Apply the same raw path in CV, export parity checks and experimental inference."""
        if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Usable raw reviews are required.")
        light = [project_light_v2(text) for text in texts]
        word = [text.lower() if self.policy == "C" else text for text in light]
        tone = [self.segmenter.normalize_tone(text) for text in word]
        for text in tone:
            if text not in self._memo:
                self._memo[text] = self.segmenter.segment(text)
        segmented = [self._memo[text] for text in tone]
        if any(not a.strip() or not b.strip() for a, b in zip(light, segmented, strict=True)):
            raise ValueError("A prepared review is unusable.")
        return pd.DataFrame({"display_text": texts, "light_text": light, "word_input": word,
                             "tone_text": tone, "segmented_text": segmented})


def _card(policy: str, balanced: bool) -> dict[str, Any]:
    model = make_experimental(policy, balanced=balanced)
    return {
        "schema_version": SCHEMA, "model_id": "M1_experimental", "case_policy": policy,
        "case_position": "word_after_light_before_tone_segment" if policy == "C" else "preserve_before_tfidf",
        "tfidf_lowercase": policy != "A", "branch_order": ["word", "char"],
        "branch_norm": "l2", "combined_norm": "l2", "recipe": recipe(model),
        "C": 2.0, "seed": 42, "class_weight": "balanced" if balanced else None,
        "preprocess_version": "project_light_v2",
        "resources": resource_metadata(load_segmenter_config()),
        "labels": list(LABELS), "calibration": {"applied": False, "T": 1.0},
        "stage": "experiment_only_not_promoted", "test_evaluated": False,
    }


def export_experimental(
    model: Any, directory: Path, *, policy: str, balanced: bool = False,
) -> dict[str, str]:
    """Write a separate schema only after validating the complete fitted recipe."""
    if directory.exists():
        raise FileExistsError("Experimental bundle already exists.")
    card = _card(policy, balanced)
    validate_m1_recipe(model, lowercase=policy != "A", balanced=balanced)
    if model.named_steps["classifier"].C != 2.0:
        raise ValueError("The experiment fixes C=2.")
    branches = model.named_steps["features"].named_steps["branches"].named_transformers_
    directory.mkdir(parents=True)
    for name in ("word", "char"):
        vector = branches[name]
        write_once(directory / name / "vocabulary.json", json_bytes({k: int(v) for k, v in vector.vocabulary_.items()}))
        _array(directory / name / "idf.npy", vector.idf_)
    classifier = model.named_steps["classifier"]
    _array(directory / "coefficients.npy", classifier.coef_)
    _array(directory / "intercepts.npy", classifier.intercept_)
    write_once(directory / "card.json", json_bytes(card))
    hashes = {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in directory.rglob("*") if p.is_file()}
    write_once(directory / "manifest.json", json_bytes(hashes))
    return hashes


@dataclass(frozen=True)
class ExperimentalM1:
    """Verified experimental arrays with an explicit raw-text preprocessing contract."""

    arrays: M1Arrays
    metadata: dict[str, Any]

    def predict_raw(self, texts: list[str], *, segmenter: Any = None) -> Any:
        """Check resource identity and use the same adapter as the experimental runner."""
        segmenter = Segmenter() if segmenter is None else segmenter
        if resource_metadata(segmenter.config) != self.metadata["resources"]:
            raise ValueError("Experimental segmenter resource identity differs.")
        frame = RawM1Adapter(self.metadata["case_policy"], segmenter).prepare(texts)
        return self.arrays.predict_proba(frame)


def load_experimental(directory: Path) -> ExperimentalM1:
    """Check hashes, complete schema, label order, shapes and finite arrays before inference."""
    arrays = _load_m1_arrays(directory)
    card = json.loads((directory / "card.json").read_text(encoding="utf-8"))
    if not isinstance(card, dict) or card.get("schema_version") != SCHEMA:
        raise ValueError("Unsupported experimental bundle version.")
    if card.get("class_weight") not in (None, "balanced"):
        raise ValueError("Unsupported experimental class weight.")
    policy = card.get("case_policy")
    if not isinstance(policy, str):
        raise ValueError("Unsupported experimental case policy.")  # noqa: TRY004 -- serialized schema error
    if json_bytes(card) != json_bytes(_card(policy, card.get("class_weight") == "balanced")):
        raise ValueError("Unsupported experimental bundle schema or recipe.")
    arrays.word.lowercase = arrays.char.lowercase = card["tfidf_lowercase"]
    return ExperimentalM1(arrays, card)
