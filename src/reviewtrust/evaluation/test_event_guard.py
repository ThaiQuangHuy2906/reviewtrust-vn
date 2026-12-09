"""One-time E03 ReviewGuard prediction adapters for the frozen Test registry."""

import json
import re
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file
from torch import nn

from reviewtrust.data.annotation_io import build_items, load_annotation_config
from reviewtrust.data.annotations import validate_annotation
from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.eval_sets import load_anchor_manifest
from reviewtrust.data.fingerprints import verify_digest
from reviewtrust.data.vispam import load_benchmark, load_raw
from reviewtrust.evaluation.robustness import (
    NO_SPAM_ONLY,
    TRANSFORMS,
    load_robustness_config,
    load_teencode,
    transformer,
)
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.classical import CLASSICAL_MODELS
from reviewtrust.models.classical_registry import LoadedClassicalModel, load_classical
from reviewtrust.models.neural import M4Model, M5Model, R1Model, encode_description_windows
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, sha256_file
from reviewtrust.training.calibration_run import _softmax_f64, predict_logits_fp32
from reviewtrust.training.neural import NeuralCollator, NeuralExample
from reviewtrust.training.r1 import _collate_r1, _encode_r1_split, load_r1_config

_SEEDS = (13, 42, 2026)
_REFITS = (
    *((model, seed) for model in ("M4", "M5") for seed in _SEEDS),
    ("M4-V", 42),
    ("M4-B", 42),
)
_ROBUST_REFITS = ("M4", "M5", "M4-V", "M4-B")
_CACHE = "data/interim/segmented_heldout_v2.parquet"
_ANCHOR_RUN = "N17.M4.gcv3_product.seed42.anchor"
_ANCHOR_WEIGHTS = (956 / 80, 1.0, 89 / 40, 204 / 40)
_SELECTION_FIELDS = (
    "cluster", "platform", "product_category", "length_words", "length_syllables", "rating", "copy_containment",
    "train_unseen", "corpus_gold", "sample_weight", "oof_fold", "live_version", "same_name_overlap",
    "sv1", "sv2",
)


def _filename(population: str, model: str, seed: int = 42) -> str:
    return f"guard-{population}.{model}.seed{seed}.jsonl"


GUARD_CLASSICAL_FILES = (
    *(_filename(pop, model) for model in CLASSICAL_MODELS for pop in ("benchmark", "raw-only")),
    *(_filename(f"robustness-{transform}", "M2") for transform in TRANSFORMS),
)
GUARD_NEURAL_FILES = (
    *(_filename(pop, model, seed) for model, seed in _REFITS for pop in ("benchmark", "raw-only")),
    *(_filename("benchmark", "R1", seed) for seed in _SEEDS),
    *(_filename(f"robustness-{transform}", model) for model in _ROBUST_REFITS for transform in TRANSFORMS),
    _filename("live", "M4"),
    _filename("anchor", "M4"),
)


def _read_json(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _public(root: Path, name: str) -> dict[str, Any]:
    return _read_json(root / f"reproducibility/metrics/{name}.json")


def _verify_file(path: Path, expected: str) -> None:
    if not path.is_file() or sha256_file(path) != expected:
        raise ValueError(f"Missing artifact or SHA-256 mismatch: {path.name}")


def _refit_entries(summary: dict[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    entries = {(item["model_id"], item["seed"]): item for item in summary["neural"].values()}
    if set(entries) != set(_REFITS) or len(entries) != len(summary["neural"]):
        raise ValueError("E01 neural artifact inventory differs from the frozen registry.")
    return entries


def _temperature(root: Path, model: str, checkpoint: dict[str, Any]) -> float:
    public = _public(root, "calibration")["models"][model]
    private = _read_json(root / f"artifacts/e02/{model}.calibration.json")
    expected = public["calibration"]
    if (
        private["model_id"] != model
        or private["seed"] != 42
        or private["split"] != "vispam:dev"
        or private["precision"] != "fp32"
        or private["checkpoint_sha256"] != checkpoint["final_checkpoint_sha256"]
        or private["source_run_id"] != checkpoint["run_id"]
        or private["T"] != expected["T"]
        or private["applied"] != expected["applied"]
        or not 0.05 <= private["T"] <= 20.0
    ):
        raise ValueError(f"{model} temperature differs from E02 evidence.")
    return float(private["T"])


def _r1_path(root: Path, run_id: str) -> Path:
    return root / "artifacts/n09/jobs" / run_id / "checkpoints/best.safetensors"


def _cached_snapshot(spec: BackboneSpec) -> Path:
    from huggingface_hub import snapshot_download

    name = "model.safetensors" if spec.use_safetensors else "pytorch_model.bin"
    snapshot = Path(snapshot_download(
        spec.hf_id, revision=spec.revision, allow_patterns=[name, "config.json"], local_files_only=True,
    ))
    if snapshot.name != spec.revision or not (snapshot / name).is_file() or not (snapshot / "config.json").is_file():
        raise ValueError("The pinned local E03 model snapshot is incomplete.")
    return snapshot


def _local_backbone(spec: BackboneSpec) -> nn.Module:
    return load_backbone(replace(spec, hf_id=str(_cached_snapshot(spec).resolve())), local_files_only=True)


def guard_artifact_issues(root: Path) -> list[str]:
    """Check required E03 artifact pins and local resources without parsing Test rows."""
    problems: list[str] = []
    try:
        summary = _public(root, "e01_refit")
        entries = _refit_entries(summary)
        classical = summary["classical"]
        if set(classical) != set(CLASSICAL_MODELS):
            return ["E03 classical inventory differs from the frozen registry."]
        pins = {
            f"artifacts/e01/{entry['final_checkpoint_relative_path']}": entry["final_checkpoint_sha256"]
            for entry in entries.values()
        }
        pins["artifacts/e01/m5_category_vocabulary.json"] = summary["m5_category_vocabulary"]["sha256"]
        for entry in classical.values():
            base = f"artifacts/e01/{entry['artifact_relative_dir']}"
            pins[f"{base}/manifest.json"] = entry["manifest_sha256"]
            pins.update({f"{base}/{name}": digest for name, digest in entry["files_sha256"].items()})
        r1 = _public(root, "r1_dev")["kept_checkpoints_sha256"]
        if set(r1) != {f"N09.R1.phobert.seed{seed}" for seed in _SEEDS}:
            return ["E03 R1 inventory differs from the frozen registry."]
        pins.update({_r1_path(root, run).relative_to(root).as_posix(): digest for run, digest in r1.items()})
        anchor = _public(root, "eval_oof")["prediction_hashes"][_ANCHOR_RUN]
        pins.update({
            f"artifacts/n17/predictions/{_ANCHOR_RUN}/{name}": digest for name, digest in anchor.items()
        })
        annotation = _read_json(
            root / "reproducibility/agreement/a05_a06_adjudication_20261209.json"
        )["outputs"]["spam"]
        pins[annotation["output"]] = annotation["output_sha256"]
        pins.update({
            f"data/annotations/live.{annotator}.jsonl": digest
            for annotator, digest in annotation["source_sha256"].items()
        })
        for relative, digest in pins.items():
            path = root / relative
            if not path.is_file() or sha256_file(path) != digest:
                problems.append(f"E03 artifact missing or mismatched: {relative}")
        for model in ("M4", "M5"):
            _temperature(root, model, entries[(model, 42)])
    except (OSError, KeyError, TypeError, ValueError):
        problems.append("E03 artifact inventory or calibration evidence is incomplete or invalid.")
    try:
        for spec in load_backbone_specs(root / "configs/backbones.yaml").values():
            try:
                _cached_snapshot(spec)
                pinned_tokenizer(spec, local_files_only=True)
            except (OSError, ValueError, RuntimeError):
                problems.append(f"E03 pinned tokenizer or local pretrained model is unavailable: {spec.name}")
    except (ImportError, OSError, ValueError):
        problems.append("E03 local pretrained resource inventory is unavailable.")
    return problems


def _require_event(has_gate: Callable[[str], bool]) -> None:
    if has_gate("design-freeze") is not True:
        raise ValueError("E03 requires an active verified Test event.")


def _cache(root: Path) -> CachedSegmenter:
    return CachedSegmenter(
        root / _CACHE,
        expected_sha256=_public(root, "heldout_presegment")["cache_sha256"],
        config_path=root / "configs/text/segmenter.yaml",
    )


def _prepare(frame: pd.DataFrame, cache: CachedSegmenter, *, transform: str | None = None) -> pd.DataFrame:
    prepared = frame.copy()
    prepared["light_text"] = prepared["review_text"].map(project_light_v2)
    prepared["segmented_text"] = [
        cache.segment(row if transform is None else f"robustness:{transform}:{row}")
        for row in prepared["row_id"]
    ]
    prepared["length_syllables"] = prepared["light_text"].map(lambda text: len(text.split()))
    prepared["length_words"] = prepared["segmented_text"].map(lambda text: len(text.split()))
    if "product_description" in prepared:
        prepared["description_light"] = prepared["product_description"].map(project_light_v2)
        prepared["copy_containment"] = [
            copy_containment(review, description)
            for review, description in zip(prepared["light_text"], prepared["description_light"], strict=True)
        ]
    return prepared


def _benchmark(
    root: Path, cache: CachedSegmenter, has_gate: Callable[[str], bool], *, r1: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    corpus = root / "data/raw/vispamdetection"
    test = load_benchmark(corpus, ("test",), has_gate=has_gate, reproduction=r1)
    raw = load_raw(corpus, ("test",), has_gate=has_gate)
    train_keys = set(load_benchmark(corpus, ("train",), with_labels=False)["product_key"])
    keys = set(zip(test["product_key"], test["review_text"], strict=True))
    extras = raw.loc[
        [pair not in keys for pair in zip(raw["product_key"], raw["review_text"], strict=True)]
    ].copy()
    extras["row_id"] = "raw_only:" + extras["row_id"]
    if len(test) != 3963 or len(extras) != 11:
        raise ValueError("E03 Test and supplementary populations disagree with DATA_SPEC §5.")
    clusters = {
        key: index for index, key in enumerate(dict.fromkeys([*test["product_key"], *extras["product_key"]]))
    }
    for frame in (test, extras):
        frame["cluster"] = frame["product_key"].map(clusters)
        frame["train_unseen"] = ~frame["product_key"].isin(train_keys)
    if int(test["train_unseen"].sum()) != 28:
        raise ValueError("E03 Train-unseen Test count disagrees with ML_SPEC §10.")
    return _prepare(test, cache), _prepare(extras, cache)


def _robust_frames(
    root: Path, cache: CachedSegmenter, frame: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    path = root / "configs/robustness/robustness_v1.yaml"
    cfg = load_robustness_config(path)
    dictionary = load_teencode(path.parent / cfg["teencode_dictionary"])
    outputs = {}
    for name in TRANSFORMS:
        apply = transformer(name, cfg, dictionary)
        population = frame[frame["label"].eq(0)].copy() if name in NO_SPAM_ONLY else frame.copy()
        population["review_text"] = [
            apply(row, text) for row, text in zip(population["row_id"], population["review_text"], strict=True)
        ]
        outputs[name] = _prepare(population, cache, transform=name)
    return outputs


def prediction_rows(
    frame: pd.DataFrame,
    *,
    logits: NDArray[Any] | None = None,
    probabilities: NDArray[Any] | None = None,
    margins: NDArray[Any] | None = None,
    temperature: float | None = None,
    eligible: Sequence[bool] | None = None,
) -> bytes:
    """Encode gold labels and saved predictions with only registered slice metadata."""
    rows = list(frame.itertuples(index=False))
    included = [True] * len(rows) if eligible is None else list(eligible)
    inputs = [arr for arr in (logits, probabilities, margins) if arr is not None]
    if len(inputs) != 1 or len(included) != len(rows):
        raise ValueError("E03 requires one score array and aligned eligibility.")
    values = inputs[0]
    if values.shape != (sum(included), 4) or not np.isfinite(values).all():
        raise ValueError("E03 scores must be finite with four classes per eligible row.")
    if temperature is not None and (logits is None or not 0.05 <= temperature <= 20.0):
        raise ValueError("E03 temperature requires raw logits and the registered bounds.")
    if probabilities is not None and (
        (probabilities < 0).any() or not np.allclose(probabilities.sum(axis=1), 1.0)
    ):
        raise ValueError("E03 probabilities must be nonnegative and sum to one.")
    raw_proba = _softmax_f64(logits.astype(np.float64)) if logits is not None else probabilities
    calibrated = (
        _softmax_f64(logits.astype(np.float64), temperature)
        if temperature is not None and logits is not None else None
    )
    offset = 0
    results: list[str] = []
    for row, use in zip(rows, included, strict=True):
        record = {
            "row_id": row.row_id,
            "gold": int(cast(int, row.label)),
            "predicted": int(values[offset].argmax()) if use else None,
            "probabilities": raw_proba[offset].tolist() if use and raw_proba is not None else None,
            **{field: getattr(row, field) for field in _SELECTION_FIELDS if hasattr(row, field)},
        }
        if margins is not None:
            record["margins"] = margins[offset].tolist() if use else None
        if temperature is not None:
            record["calibrated_probabilities"] = calibrated[offset].tolist() if use and calibrated is not None else None
        if eligible is not None:
            record["context_eligible"] = bool(use)
        offset += int(use)
        results.append(json.dumps(record, ensure_ascii=False, allow_nan=False))
    return ("\n".join(results) + "\n").encode("utf-8")


def _classical_prediction(model: LoadedClassicalModel, frame: pd.DataFrame) -> bytes:
    if model.supports_proba:
        return prediction_rows(frame, probabilities=model.predict_proba(frame))
    return prediction_rows(frame, margins=model.decision_function(frame))


def run_guard_classical(root: Path, *, has_gate: Callable[[str], bool]) -> dict[str, bytes]:
    """Run each pinned classical artifact and the registered M2 robustness variants."""
    _require_event(has_gate)
    cache = _cache(root)
    test, raw_only = _benchmark(root, cache, has_gate)
    summary = _public(root, "e01_refit")["classical"]
    output: dict[str, bytes] = {}
    for name in CLASSICAL_MODELS:
        model_path = root / "artifacts/e01" / summary[name]["artifact_relative_dir"]
        _verify_file(model_path / "manifest.json", summary[name]["manifest_sha256"])
        model = load_classical(model_path, expected_model_id=name)
        for population, frame in (("benchmark", test), ("raw-only", raw_only)):
            output[_filename(population, name)] = _classical_prediction(model, frame)
        if name == "M2":
            for transform, frame in _robust_frames(root, cache, test).items():
                output[_filename(f"robustness-{transform}", name)] = _classical_prediction(model, frame)
    return output


@contextmanager
def _ieee_fp32(device: torch.device) -> Iterator[None]:
    cuda = device.type == "cuda"
    if cuda:
        saved = (torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    try:
        with torch.inference_mode(), torch.autocast(device.type, enabled=False):
            yield
    finally:
        if cuda:
            torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32 = saved


def _description_cache(
    frame: pd.DataFrame, cache: CachedSegmenter, adapter: TokenizerAdapter, encoder: nn.Module,
    device: torch.device,
) -> dict[str, NDArray[np.float32]]:
    """Cache pinned B* description windows once by segmented text in event memory."""
    by_text: dict[str, NDArray[np.float32] | None] = {}
    by_row: dict[str, NDArray[np.float32]] = {}
    collate = NeuralCollator(adapter.pad_token_id)
    with _ieee_fp32(device):
        for row_id in frame["row_id"]:
            text = cache.segment(row_id, "description")
            if text not in by_text:
                windows, _ = adapter.encode_description_prepared(text)
                if not windows:
                    by_text[text] = None
                else:
                    batch = collate([
                        NeuralExample("description", window.input_ids, window.special_tokens_mask, None)
                        for window in windows
                    ])
                    vectors = encode_description_windows(encoder, {key: val.to(device) for key, val in batch.items()})
                    if vectors.dtype != torch.float32 or not bool(torch.isfinite(vectors).all()):
                        raise ValueError("E03 description encoding did not produce finite fp32 windows.")
                    by_text[text] = vectors.numpy()
            result = by_text[text]
            if result is not None:
                by_row[row_id] = result
    return by_row


def _score_refit(
    model: nn.Module, frame: pd.DataFrame, adapter: TokenizerAdapter, device: torch.device,
    *, segmented: bool, temperature: float | None, descriptions: dict[str, NDArray[np.float32]] | None = None,
    vocabulary: dict[str, int],
) -> bytes:
    examples: list[NeuralExample] = []
    eligible: list[bool] = []
    for row in frame.itertuples(index=False):
        row_id = str(row.row_id)
        windows = descriptions.get(row_id) if descriptions is not None else None
        use = descriptions is None or windows is not None
        eligible.append(use)
        if not use:
            continue
        text = str(row.segmented_text if segmented else row.light_text)
        encoded = adapter.encode_prepared(text)
        examples.append(NeuralExample(
            row_id, encoded.input_ids, encoded.special_tokens_mask, None,
            description_embeddings=windows,
            category_id=vocabulary.get(str(row.product_category), 0),
            copy_containment=float(getattr(row, "copy_containment", 0.0)),
        ))
    with _ieee_fp32(device):
        logits = predict_logits_fp32(model, examples, batch_size=32, pad_token_id=adapter.pad_token_id, device=device)
    return prediction_rows(
        frame, logits=logits, temperature=temperature, eligible=eligible if descriptions is not None else None,
    )


def _r1_predictions(
    root: Path, frame: pd.DataFrame, specs: dict[str, BackboneSpec], tokenizer: Any, device: torch.device,
) -> dict[str, bytes]:
    cfg = load_r1_config(root / "configs/r1_v1.yaml")
    digest_map = _public(root, "r1_dev")["kept_checkpoints_sha256"]
    # R1 tokenization uses the author's preprocessed benchmark column only.
    inputs, _ = _encode_r1_split(frame, tokenizer, cfg["max_length"])
    output: dict[str, bytes] = {}
    for seed in _SEEDS:
        run_id = f"N09.R1.phobert.seed{seed}"
        path = _r1_path(root, run_id)
        _verify_file(path, digest_map[run_id])
        model = R1Model(_local_backbone(specs["phobert"]))
        model.load_state_dict(load_file(str(path), device="cpu"))
        model.float().to(device).eval()
        chunks = []
        with _ieee_fp32(device):
            for start in range(0, len(inputs), cfg["batch_size"]):
                batch = _collate_r1(inputs[start : start + cfg["batch_size"]])
                logits = model(batch["input_ids"].to(device), batch["attention_mask"].to(device))
                if logits.dtype != torch.float32:
                    raise ValueError("E03 R1 inference must return fp32 logits.")
                chunks.append(logits.cpu().numpy())
        output[_filename("benchmark", "R1", seed)] = prediction_rows(frame, logits=np.concatenate(chunks))
        del model
    return output


def _live_and_anchor(
    root: Path, cache: CachedSegmenter,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    data = root / "data"
    items = build_items("spam", "live", data, load_annotation_config(root / "configs/annotation.yaml"))
    receipt = _read_json(root / "reproducibility/agreement/a05_a06_adjudication_20261209.json")
    evidence = receipt["outputs"]["spam"]
    annotation_hashes = {"adjudicated": evidence["output_sha256"], **evidence["source_sha256"]}
    annotators = ("adjudicated", "SV1", "SV2")
    passes = []
    for annotator in annotators:
        label_file = data / f"annotations/live.{annotator}.jsonl"
        _verify_file(label_file, annotation_hashes[annotator])
        passes.append([json.loads(line) for line in label_file.read_text(encoding="utf-8").splitlines()])
    if len(items) != 382 or any(len(labels) != 382 for labels in passes):
        raise ValueError("E03 A06 labels must cover all 382 ordered source items.")
    # Reattach opaque label IDs to frozen source IDs only inside the event.
    live: dict[tuple[str, str], dict[str, int]] = {}
    anchor: dict[str, dict[str, int]] = {}
    for index, item in enumerate(items, 1):
        record = {}
        for key, annotator, labels in zip(("label", "sv1", "sv2"), annotators, passes, strict=True):
            row = labels[index - 1]
            validate_annotation(row, item.text, "spam")
            if row["item_id"] != index or row["annotator"] != annotator:
                raise ValueError("E03 A06 label identities do not match the frozen source order.")
            record[key] = row["spam_label"]
        identity = item.identity
        if "live_id" in identity:
            live[(identity["source"], identity["live_id"])] = record
        else:
            anchor[identity["row_id"]] = record
    train = load_benchmark(data / "raw/vispamdetection", ("train",)).set_index("row_id", drop=False)
    train_names = {_normalized_name(name) for name in train["product_name"]}
    prepared: list[dict[str, Any]] = []
    for split, facts_name, relative in (
        ("v1", "LIVE_FACTS.json", "live/viettrust_live.json"),
        ("v3", "LIVE_V3_FACTS.json", "live/v3/viettrust_live_v3.json"),
    ):
        facts = _read_json(root / "reproducibility" / facts_name)
        raw = (data / relative).read_bytes()
        verify_digest(raw, facts["dataset_sha256"])
        document = json.loads(raw)
        products = {product["product_index"]: product for product in document["products"]}
        overlapping = {
            index for index, product in products.items() if _normalized_name(product["name"]) in train_names
        }
        # DATA_AUDIT records one overlapping name in each version and both names occur in Train.
        if len(overlapping) != 1:
            raise ValueError("E03 Live sensitivity slice disagrees with the frozen name-overlap audit.")
        for review in document["reviews"]:
            live_id = review["live_id"]
            product = products[review["product_index"]]
            prepared.append({
                "row_id": f"live:{split}:{live_id}", "review_text": review["text"],
                "product_category": product["model_category"], "platform": facts["platform"],
                "cluster": f"{split}:{review['product_index']}",
                "live_version": split, "same_name_overlap": review["product_index"] in overlapping,
                **live.pop((facts_name, live_id)),
            })
    if live or len(anchor) != 167 or len(prepared) != 215:
        raise ValueError("E03 A06 live or Anchor source coverage differs from DATA_SPEC.")
    ids = [record["row_id"] for record in load_anchor_manifest(data)]
    if set(ids) != set(anchor):
        raise ValueError("E03 Anchor records differ from the frozen manifest.")
    anchor_frame = train.loc[ids].copy()
    anchor_frame["corpus_gold"] = anchor_frame["label"]
    anchor_frame["sample_weight"] = anchor_frame["corpus_gold"].map(dict(enumerate(_ANCHOR_WEIGHTS)))
    for field in ("label", "sv1", "sv2"):
        anchor_frame[field] = anchor_frame["row_id"].map({row: values[field] for row, values in anchor.items()})
    anchor_frame["cluster"] = pd.factorize(anchor_frame["product_key"], sort=False)[0]
    return _prepare(pd.DataFrame(prepared), cache), anchor_frame


def _normalized_name(value: str) -> str:
    """Reproduce the archived DATA_AUDIT name match used by D-34."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value)).strip().lower()


def _anchor_oof(root: Path, frame: pd.DataFrame, temperature: float) -> bytes:
    directory = root / f"artifacts/n17/predictions/{_ANCHOR_RUN}"
    hashes = _public(root, "eval_oof")["prediction_hashes"][_ANCHOR_RUN]
    for name in ("row_ids.npy", "logits.npy", "folds.npy"):
        _verify_file(directory / name, hashes[name])
    ids = np.load(directory / "row_ids.npy", allow_pickle=False)
    logits = np.load(directory / "logits.npy", allow_pickle=False)
    folds = np.load(directory / "folds.npy", allow_pickle=False)
    if ids.tolist() != frame["row_id"].tolist() or not np.isin(folds, [0, 1, 2]).all():
        raise ValueError("E03 N17 Anchor OOF rows or folds differ from the frozen manifest.")
    scored = frame.assign(oof_fold=folds)
    return prediction_rows(scored, logits=logits, temperature=temperature)


def run_guard_neural(root: Path, *, device: str, has_gate: Callable[[str], bool]) -> dict[str, bytes]:
    """Run the eight E01 refits and three R1 checkpoints once in fp32."""
    _require_event(has_gate)
    torch_device = torch.device(device)
    if torch_device.type not in {"cpu", "cuda"} or (torch_device.type == "cuda" and not torch.cuda.is_available()):
        raise ValueError("E03 requires an available CPU or CUDA device.")
    summary = _public(root, "e01_refit")
    entries = _refit_entries(summary)
    temps = {name: _temperature(root, name, entries[(name, 42)]) for name in ("M4", "M5")}
    vocabulary_path = root / "artifacts/e01/m5_category_vocabulary.json"
    _verify_file(vocabulary_path, summary["m5_category_vocabulary"]["sha256"])
    vocabulary = _read_json(vocabulary_path)["categories"]
    specs = load_backbone_specs(root / "configs/backbones.yaml")
    tokenizers = {key: pinned_tokenizer(spec, local_files_only=True)[0] for key, spec in specs.items()}
    cache = _cache(root)
    test, raw_only = _benchmark(root, cache, has_gate, r1=True)
    robust = _robust_frames(root, cache, test)
    live, anchor = _live_and_anchor(root, cache)
    adapter = TokenizerAdapter(tokenizers["phobert"], "phobert")
    encoder = _local_backbone(specs["phobert"]).float().to(torch_device).eval()
    context_frames = pd.concat([test, raw_only], ignore_index=True)
    frozen = _description_cache(context_frames, cache, adapter, encoder, torch_device)
    del encoder
    output = {_filename("anchor", "M4"): _anchor_oof(root, anchor, temps["M4"])}
    for name, seed in _REFITS:
        entry = entries[(name, seed)]
        spec = specs[entry["backbone"]]
        adapter = TokenizerAdapter(tokenizers[spec.name], spec.name)
        checkpoint = root / "artifacts/e01" / entry["final_checkpoint_relative_path"]
        _verify_file(checkpoint, entry["final_checkpoint_sha256"])
        encoder = _local_backbone(spec)
        model: nn.Module = M5Model(encoder, len(vocabulary)) if name == "M5" else M4Model(encoder)
        model.load_state_dict(load_file(str(checkpoint), device="cpu"))
        model.float().to(torch_device).eval()
        panels = {"benchmark": test, "raw-only": raw_only}
        if seed == 42 and name in _ROBUST_REFITS:
            panels.update({f"robustness-{key}": value for key, value in robust.items()})
        if (name, seed) == ("M4", 42):
            panels["live"] = live
        for population, frame in panels.items():
            output[_filename(population, name, seed)] = _score_refit(
                model, frame, adapter, torch_device, segmented=spec.segmented,
                temperature=temps.get(name) if seed == 42 else None,
                descriptions=frozen if name == "M5" else None, vocabulary=vocabulary,
            )
        del model, encoder
        if torch_device.type == "cuda":
            torch.cuda.empty_cache()
    output.update(_r1_predictions(root, test, specs, tokenizers["phobert"], torch_device))
    return output
