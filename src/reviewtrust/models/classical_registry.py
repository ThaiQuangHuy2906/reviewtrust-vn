"""Pickle-free export and verified loaders for all seven registered classical models.

Follows AGENTS rule 27: store classical arrays as ``.npy`` (loaded with
``allow_pickle=False``), vocabularies/categories as UTF-8 JSON, and LightGBM
M3 boosters as native UTF-8 text (``model_to_string`` / ``model_str`` so
non-ASCII Windows paths never hit C++ ANSI path limits).
"""

import hashlib
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import csr_matrix, hstack  # type: ignore[import-untyped]
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from reviewtrust.constants import LABELS
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.features.handcrafted import transform_handcrafted
from reviewtrust.models.classical import CLASSICAL_MODELS
from reviewtrust.text.normalize import PREPROCESS_VERSION

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_SCHEMA_VERSION = "classical_registry_v1"
_LINEAR_MODELS = frozenset({"M1", "M1w", "M2", "M2w", "M1c"})
_PROBABILITY_MODELS = frozenset({"M0", "M1", "M1w", "M1c", "M3"})


def _json_object(path: Path) -> dict[str, Any]:
    """Read a UTF-8 JSON object while rejecting duplicate keys."""

    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate classical metadata key.")
            result[key] = value
        return result

    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid classical JSON metadata.") from exc
    if not isinstance(value, dict):
        raise TypeError("Classical JSON metadata must be an object.")
    return value


def _write_npy(path: Path, values: Any) -> None:
    buffer = io.BytesIO()
    np.save(buffer, np.asarray(values), allow_pickle=False)
    write_once(path, buffer.getvalue())


def _expected_files(model_id: str) -> set[str]:
    if model_id == "M0":
        return {"card.json", "classes.npy", "class_prior.npy"}
    if model_id == "M3":
        return {"card.json", "classes.npy", "booster.txt"}
    base = {
        "card.json",
        "classes.npy",
        "word/vocabulary.json",
        "word/idf.npy",
        "char/vocabulary.json",
        "char/idf.npy",
        "coefficients.npy",
        "intercepts.npy",
    }
    if model_id == "M1c":
        base.add("category/categories.json")
    return base


def _softmax(logits: NDArray[np.float64]) -> NDArray[np.float64]:
    shifted = logits - logits.max(axis=1, keepdims=True)
    values = np.exp(shifted)
    return np.asarray(values / values.sum(axis=1, keepdims=True), dtype=np.float64)


def _load_tfidf(directory: Path) -> tuple[TfidfVectorizer, TfidfVectorizer]:
    vectors: list[TfidfVectorizer] = []
    for name in ("word", "char"):
        vocab = _json_object(directory / name / "vocabulary.json")
        if (
            not vocab
            or not all(isinstance(key, str) and key for key in vocab)
            or not all(type(value) is int for value in vocab.values())
            or sorted(vocab.values()) != list(range(len(vocab)))
        ):
            raise ValueError("Classical TF-IDF vocabulary indices are invalid.")
        vectorizer = TfidfVectorizer(
            vocabulary=vocab,
            ngram_range=(1, 2) if name == "word" else (3, 5),
            analyzer="word" if name == "word" else "char_wb",
            min_df=2,
            sublinear_tf=True,
            lowercase=False,
            token_pattern=r"(?u)\b\w+\b",
        )
        idf = np.load(directory / name / "idf.npy", allow_pickle=False)
        if idf.shape != (len(vocab),) or not np.isfinite(idf).all() or np.any(idf < 1):
            raise ValueError("Classical IDF array is invalid.")
        vectorizer.idf_ = idf
        vectors.append(vectorizer)
    return vectors[0], vectors[1]


def _text_matrix(word: TfidfVectorizer, char: TfidfVectorizer, frame: Any) -> csr_matrix:
    if not {"light_text", "segmented_text"} <= set(frame.columns):
        raise ValueError("Prepared light_text and segmented_text columns are required.")
    for column in ("light_text", "segmented_text"):
        if not frame[column].map(lambda text: isinstance(text, str) and bool(text.strip())).all():
            raise ValueError("Prepared reviews must be nonempty strings.")
    combined = csr_matrix(hstack([word.transform(frame["segmented_text"]), char.transform(frame["light_text"])]))
    return cast(csr_matrix, normalize(combined, norm="l2"))


def _context_matrix(categories: tuple[str, ...], frame: Any) -> csr_matrix:
    if not {"copy_containment", "product_category"} <= set(frame.columns):
        raise ValueError("Prepared copy_containment and product_category columns are required for M1c.")
    copy_values = np.asarray(frame["copy_containment"], dtype=np.float64).reshape(-1, 1)
    if not np.isfinite(copy_values).all():
        raise ValueError("copy_containment values must be finite.")
    index_of = {name: index for index, name in enumerate(categories)}
    rows: list[int] = []
    cols: list[int] = []
    for row_index, raw in enumerate(frame["product_category"]):
        if raw in index_of:
            rows.append(row_index)
            cols.append(index_of[raw])
    one_hot = csr_matrix(
        (np.ones(len(rows), dtype=np.float64), (rows, cols)),
        shape=(len(frame), len(categories)),
        dtype=np.float64,
    )
    return cast(csr_matrix, hstack([csr_matrix(copy_values), one_hot], format="csr"))


@dataclass(frozen=True)
class LoadedClassicalModel:
    """Hash-verified, pickle-free classical model matching sklearn inference."""

    model_id: str
    card: dict[str, Any]
    classes: NDArray[np.int64]
    class_prior: NDArray[np.float64] | None = None
    word: TfidfVectorizer | None = None
    char: TfidfVectorizer | None = None
    categories: tuple[str, ...] | None = None
    coefficients: NDArray[np.float64] | None = None
    intercepts: NDArray[np.float64] | None = None
    booster: Any = None

    @property
    def supports_proba(self) -> bool:
        """Whether this model defines multiclass probabilities (False for LinearSVC M2/M2w)."""
        return self.model_id in _PROBABILITY_MODELS

    def decision_function(self, frame: Any) -> NDArray[np.float64]:
        """Compute raw linear scores for M1, M1w, M2, M2w and M1c."""
        if self.model_id not in _LINEAR_MODELS:
            raise ValueError(f"{self.model_id} does not expose a linear decision function.")
        assert self.word is not None and self.char is not None
        assert self.coefficients is not None and self.intercepts is not None
        matrix = _text_matrix(self.word, self.char, frame)
        if self.model_id == "M1c":
            assert self.categories is not None
            matrix = cast(csr_matrix, hstack([matrix, _context_matrix(self.categories, frame)], format="csr"))
        scores = np.asarray(matrix @ self.coefficients.T, dtype=np.float64) + self.intercepts
        return np.asarray(scores, dtype=np.float64)

    def predict_proba(self, frame: Any) -> NDArray[np.float64]:
        """Return verified N×4 class probabilities for M0, M1, M1w, M1c and M3."""
        if self.model_id == "M0":
            assert self.class_prior is not None
            return np.repeat(self.class_prior.reshape(1, 4), len(frame), axis=0).astype(np.float64)
        if self.model_id in {"M1", "M1w", "M1c"}:
            return _softmax(self.decision_function(frame))
        if self.model_id == "M3":
            assert self.booster is not None
            features = transform_handcrafted(frame)
            probs = np.asarray(self.booster.predict(features), dtype=np.float64)
            if probs.shape != (len(frame), 4) or not np.isfinite(probs).all():
                raise ValueError("LightGBM booster returned unexpected probability shape.")
            return probs
        raise ValueError(f"{self.model_id} is a margin classifier without calibrated probabilities.")

    def predict(self, frame: Any) -> NDArray[np.int64]:
        """Predict fixed integer class labels in {0, 1, 2, 3}."""
        scores = self.decision_function(frame) if self.model_id in _LINEAR_MODELS else self.predict_proba(frame)
        return np.asarray(self.classes[scores.argmax(axis=1)], dtype=np.int64)


def export_classical(
    model_id: str,
    pipeline: Any,
    directory: Path,
    metadata: dict[str, Any],
) -> dict[str, str]:
    """Export one fitted registered classical pipeline without pickle; write once."""
    if model_id not in CLASSICAL_MODELS:
        raise ValueError("Unknown classical model.")
    if directory.exists():
        raise FileExistsError(f"Classical artifact directory already exists for {model_id}.")
    classifier = pipeline.named_steps["classifier"]
    classes = np.asarray(classifier.classes_, dtype=np.int64)
    if classes.tolist() != [0, 1, 2, 3]:
        raise ValueError("Registered classical models require all four classes [0, 1, 2, 3].")

    directory.mkdir(parents=True)
    _write_npy(directory / "classes.npy", classes)
    C_value: float | None = None
    extra_card: dict[str, Any] = {}

    if model_id == "M0":
        prior = np.asarray(classifier.class_prior_, dtype=np.float64)
        if prior.shape != (4,) or not np.isfinite(prior).all():
            raise ValueError("Invalid M0 class prior array.")
        _write_npy(directory / "class_prior.npy", prior)
    elif model_id == "M3":
        model_text = str(classifier.booster_.model_to_string())
        if not model_text.strip():
            raise ValueError("Empty LightGBM booster serialization.")
        write_once(directory / "booster.txt", model_text.encode("utf-8"))
        extra_card["num_trees"] = int(classifier.booster_.num_trees())
        extra_card["num_features"] = int(classifier.booster_.num_feature())
    else:
        C_value = float(classifier.C)
        features = pipeline.named_steps["features"]
        if model_id == "M1c":
            transformers = dict(features.transformer_list)
            text_pipe = transformers["text"]
            context_ct = transformers["context"]
            encoder = context_ct.named_transformers_["category"]
            categories = [str(item) for item in encoder.categories_[0].tolist()]
            write_once(directory / "category/categories.json", json_bytes({"categories": categories}))
            extra_card["category_count"] = len(categories)
        else:
            text_pipe = features
        branches = text_pipe.named_steps["branches"].named_transformers_
        for name in ("word", "char"):
            vectorizer = branches[name]
            if vectorizer.lowercase is not False:
                raise ValueError("Registered classical models require case-preserving TF-IDF.")
            write_once(
                directory / name / "vocabulary.json",
                json_bytes({str(key): int(value) for key, value in vectorizer.vocabulary_.items()}),
            )
            _write_npy(directory / name / "idf.npy", np.asarray(vectorizer.idf_, dtype=np.float64))
            extra_card[f"{name}_vocab_size"] = len(vectorizer.vocabulary_)
        _write_npy(directory / "coefficients.npy", np.asarray(classifier.coef_, dtype=np.float64))
        _write_npy(directory / "intercepts.npy", np.asarray(classifier.intercept_, dtype=np.float64))

    card = {
        **metadata,
        **extra_card,
        "schema_version": _SCHEMA_VERSION,
        "model_id": model_id,
        "C": C_value,
        "supports_proba": model_id in _PROBABILITY_MODELS,
        "preprocess_version": PREPROCESS_VERSION,
        "labels": list(LABELS),
        "calibration": {"T": 1.0, "applied": False},
    }
    write_once(directory / "card.json", json_bytes(card))

    hashes = {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }
    if set(hashes) != _expected_files(model_id):
        raise ValueError("Exported classical files do not match the closed schema.")
    write_once(directory / "manifest.json", json_bytes(hashes))
    return hashes


def verify_classical_manifest(directory: Path, *, expected_model_id: str | None = None) -> dict[str, str]:
    """Verify the closed SHA-256 manifest before loading any classical array."""
    manifest = _json_object(directory / "manifest.json")
    if not manifest or not all(
        isinstance(key, str) and isinstance(val, str) and _DIGEST_RE.fullmatch(val)
        for key, val in manifest.items()
    ):
        raise ValueError("Malformed classical artifact manifest.")
    actual_files = {
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    }
    if actual_files != set(manifest):
        raise ValueError("Classical artifact directory contains unexpected or missing files.")
    for name, expected in manifest.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Classical artifact SHA-256 mismatch for {name}.")
    card = _json_object(directory / "card.json")
    model_id = card.get("model_id")
    if model_id not in CLASSICAL_MODELS or (expected_model_id is not None and model_id != expected_model_id):
        raise ValueError("Classical artifact model identity mismatch.")
    if set(manifest) != _expected_files(model_id):
        raise ValueError("Classical artifact manifest violates closed file list.")
    if card.get("schema_version") != _SCHEMA_VERSION or card.get("preprocess_version") != PREPROCESS_VERSION:
        raise ValueError("Unsupported classical artifact schema or preprocessing version.")
    if card.get("labels") != list(LABELS):
        raise ValueError("Classical artifact labels disagree with fixed four-class labels.")
    return cast(dict[str, str], manifest)


def load_classical(directory: Path, *, expected_model_id: str | None = None) -> LoadedClassicalModel:
    """Verify every SHA-256 in ``manifest.json``, then load pickle-free arrays."""
    verify_classical_manifest(directory, expected_model_id=expected_model_id)
    card = _json_object(directory / "card.json")
    model_id = cast(str, card["model_id"])
    classes = np.load(directory / "classes.npy", allow_pickle=False)
    if classes.dtype.kind not in "iu" or classes.tolist() != [0, 1, 2, 3]:
        raise ValueError("Classical classes array must be [0, 1, 2, 3].")
    classes = classes.astype(np.int64)

    if model_id == "M0":
        prior = np.load(directory / "class_prior.npy", allow_pickle=False).astype(np.float64)
        if prior.shape != (4,) or not np.isfinite(prior).all() or not np.isclose(prior.sum(), 1.0, atol=1e-9):
            raise ValueError("Invalid M0 class_prior array.")
        return LoadedClassicalModel(model_id=model_id, card=card, classes=classes, class_prior=prior)

    if model_id == "M3":
        import lightgbm as lgb

        booster = lgb.Booster(model_str=(directory / "booster.txt").read_text(encoding="utf-8"))
        return LoadedClassicalModel(model_id=model_id, card=card, classes=classes, booster=booster)

    word, char = _load_tfidf(directory)
    expected_cols = len(word.vocabulary) + len(char.vocabulary)
    categories: tuple[str, ...] | None = None
    if model_id == "M1c":
        doc = _json_object(directory / "category/categories.json")
        raw_cats = doc.get("categories")
        if (
            not isinstance(raw_cats, list)
            or not all(isinstance(item, str) for item in raw_cats)
            or len(set(raw_cats)) != len(raw_cats)
        ):
            raise ValueError("Invalid M1c category vocabulary.")
        categories = tuple(raw_cats)
        expected_cols += 1 + len(categories)
    coefficients = np.load(directory / "coefficients.npy", allow_pickle=False).astype(np.float64)
    intercepts = np.load(directory / "intercepts.npy", allow_pickle=False).astype(np.float64)
    if (
        coefficients.shape != (4, expected_cols)
        or intercepts.shape != (4,)
        or not np.isfinite(coefficients).all()
        or not np.isfinite(intercepts).all()
    ):
        raise ValueError("Invalid classical coefficient or intercept array.")
    return LoadedClassicalModel(
        model_id=model_id,
        card=card,
        classes=classes,
        word=word,
        char=char,
        categories=categories,
        coefficients=coefficients,
        intercepts=intercepts,
    )


def verify_classical_parity(
    model_id: str,
    pipeline: Any,
    loaded: LoadedClassicalModel,
    sample: Any,
    *,
    atol: float = 1e-12,
    rtol: float = 1e-12,
) -> float:
    """Assert exact numerical parity between a fitted pipeline and its reloaded artifact."""
    if loaded.model_id != model_id:
        raise ValueError("Model identity mismatch during parity verification.")
    if model_id in _PROBABILITY_MODELS:
        expected = np.asarray(pipeline.predict_proba(sample), dtype=np.float64)
        actual = loaded.predict_proba(sample)
    else:
        expected = np.asarray(pipeline.decision_function(sample), dtype=np.float64)
        actual = loaded.decision_function(sample)
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol)
    if not np.array_equal(loaded.predict(sample), np.asarray(pipeline.predict(sample), dtype=np.int64)):
        raise ValueError(f"Reloaded {model_id} argmax predictions differ from fitted pipeline.")
    return float(np.max(np.abs(actual - expected)))
