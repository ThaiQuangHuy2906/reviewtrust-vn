"""Temporary uncalibrated M1 arrays for the G1 API handoff, never a G5 bundle."""

import hashlib
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import hstack  # type: ignore[import-untyped]
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from reviewtrust.constants import LABELS
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.models.m1_recipe import validate_m1_recipe
from reviewtrust.text.normalize import PREPROCESS_VERSION


def _json_object(path: Path) -> dict[str, Any]:
    """Read a UTF-8 JSON object and reject duplicate keys."""
    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate M1 metadata key.")
            result[key] = value
        return result

    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid M1 JSON metadata.") from exc
    if not isinstance(value, dict):
        raise TypeError("M1 JSON metadata must be an object.")
    return value

def _array(path: Path, values: Any) -> None:
    buffer = io.BytesIO()
    np.save(buffer, np.asarray(values), allow_pickle=False)
    write_once(path, buffer.getvalue())


def export_m1(model: Any, directory: Path, metadata: dict[str, Any]) -> dict[str, str]:
    """Export a fitted M1 pipeline as JSON/.npy; refuse an existing destination."""
    if directory.exists():
        raise FileExistsError("M1 handoff already exists.")
    try:
        validate_m1_recipe(model)
    except ValueError as exc:
        raise ValueError("The legacy M1 bundle requires its complete registered recipe.") from exc
    classifier = model.named_steps["classifier"]
    if classifier.classes_.tolist() != [0, 1, 2, 3]:
        raise ValueError("M1 requires four fixed classes.")
    branches = model.named_steps["features"].named_steps["branches"].named_transformers_
    if any(branches[name].lowercase is not False for name in ("word", "char")):
        raise ValueError("The legacy M1 bundle cannot export experimental lowercase features.")
    if any(key in metadata and metadata[key] != value
           for key, value in {"C": classifier.C, "seed": 42}.items()):
        raise ValueError("M1 metadata does not match the fitted recipe.")
    directory.mkdir(parents=True)
    for name in ("word", "char"):
        vectorizer = branches[name]
        write_once(
            directory / name / "vocabulary.json",
            json_bytes({key: int(value) for key, value in vectorizer.vocabulary_.items()}),
        )
        _array(directory / name / "idf.npy", vectorizer.idf_)
    _array(directory / "coefficients.npy", classifier.coef_)
    _array(directory / "intercepts.npy", classifier.intercept_)
    write_once(
        directory / "card.json",
        json_bytes(
            {
                **metadata,
                "model_id": "M1",
                "stage": "G1 smoke only",
                "calibration": {"T": 1.0, "applied": False},
                "preprocess_version": "project_light_v2",
                "labels": ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"],
                "test_evaluated": False,
            }
        ),
    )
    hashes = {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.rglob("*")
        if path.is_file()
    }
    write_once(directory / "manifest.json", json_bytes(hashes))
    return hashes


@dataclass(frozen=True)
class M1Arrays:
    """Inference on already-prepared light/segmented text, with verified arrays."""

    word: Any
    char: Any
    coefficients: NDArray[np.float64]
    intercepts: NDArray[np.float64]

    def predict_proba(self, frame: Any) -> NDArray[np.float64]:
        """Reproduce the fitted word/character normalization and multiclass softmax."""
        if not {"light_text", "segmented_text"} <= set(frame.columns):
            raise ValueError("Prepared light and segmented text are required.")
        for column in ("light_text", "segmented_text"):
            if not frame[column].map(lambda text: isinstance(text, str) and bool(text.strip())).all():
                raise ValueError("Prepared reviews must be usable strings.")
        matrix = normalize(
            hstack([self.word.transform(frame["segmented_text"]), self.char.transform(frame["light_text"])]),
            norm="l2",
        )
        logits = np.asarray(matrix @ self.coefficients.T) + self.intercepts
        probabilities = np.exp(logits - logits.max(axis=1, keepdims=True))
        return np.asarray(probabilities / probabilities.sum(axis=1, keepdims=True), dtype=np.float64)


def load_m1(directory: Path) -> M1Arrays:
    """Verify every expected hash before loading JSON and pickle-free arrays."""
    _verify_m1_manifest(directory)
    card = _json_object(directory / "card.json")
    if "schema_version" in card:
        raise ValueError("Unsupported legacy M1 card; use the explicit experimental loader.")
    calibration = card.get("calibration")
    if (
        card.get("model_id") != "M1"
        or card.get("stage") != "G1 smoke only"
        or card.get("labels") != list(LABELS)
        or card.get("preprocess_version") != PREPROCESS_VERSION
        or card.get("test_evaluated") is not False
        or not isinstance(calibration, dict)
        or set(calibration) != {"T", "applied"}
        or type(calibration.get("T")) not in {int, float}
        or float(calibration["T"]) != 1.0
        or calibration.get("applied") is not False
    ):
        raise ValueError("M1 handoff card is incompatible.")
    return _load_arrays(directory, lowercase=False)


def _verify_m1_manifest(directory: Path) -> None:
    """Verify the closed array manifest before any loader reads metadata."""
    hashes = _json_object(directory / "manifest.json")
    expected = {
        "word/vocabulary.json",
        "word/idf.npy",
        "char/vocabulary.json",
        "char/idf.npy",
        "coefficients.npy",
        "intercepts.npy",
        "card.json",
    }
    if not isinstance(hashes, dict) or set(hashes) != expected:
        raise ValueError("Unexpected M1 handoff manifest.")
    for name, digest in hashes.items():
        if (
            not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            or hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest
        ):
            raise ValueError("M1 handoff fingerprint mismatch.")


def _load_m1_arrays(directory: Path) -> M1Arrays:
    """Retain the shared experimental loader interface with strict hash checks."""
    _verify_m1_manifest(directory)
    return _load_arrays(directory, lowercase=False)


def _load_arrays(directory: Path, *, lowercase: bool) -> M1Arrays:
    """Load validated arrays after the caller verifies the bundle and recipe."""
    vectors = []
    for name in ("word", "char"):
        vocab = _json_object(directory / name / "vocabulary.json")
        if (
            not vocab
            or not all(isinstance(key, str) and key for key in vocab)
            or not all(type(value) is int for value in vocab.values())
            or sorted(vocab.values()) != list(range(len(vocab)))
        ):
            raise ValueError("M1 vocabulary indices are invalid.")
        vectorizer = TfidfVectorizer(
            vocabulary=vocab,
            ngram_range=(1, 2) if name == "word" else (3, 5),
            analyzer="word" if name == "word" else "char_wb",
            min_df=2,
            sublinear_tf=True,
            lowercase=lowercase,
            token_pattern=r"(?u)\b\w+\b",
        )
        idf = np.load(directory / name / "idf.npy", allow_pickle=False)
        if idf.shape != (len(vocab),) or not np.isfinite(idf).all() or np.any(idf < 1):
            raise ValueError("M1 IDF array is invalid.")
        vectorizer.idf_ = idf
        vectors.append(vectorizer)
    coefficients = np.load(directory / "coefficients.npy", allow_pickle=False)
    intercepts = np.load(directory / "intercepts.npy", allow_pickle=False)
    if (
        coefficients.shape != (4, sum(len(vector.vocabulary) for vector in vectors))
        or intercepts.shape != (4,)
        or not np.isfinite(coefficients).all()
        or not np.isfinite(intercepts).all()
    ):
        raise ValueError("M1 coefficient arrays are invalid.")
    return M1Arrays(vectors[0], vectors[1], coefficients, intercepts)
