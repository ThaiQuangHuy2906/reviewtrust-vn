"""N09 (R1): authors' PhoBERT reproduction recipe on ViSpamReviews Train/Dev (ML_SPEC 4.4).

This module implements the registered Extension-tier authors' recipe:
- ``vinai/phobert-base`` (pinned revision, slow tokenizer) -> ``pooler_output`` -> ``Dropout(0.3)`` -> ``Linear(768, 4)``
- Input column ``clean_tokenized_comment`` via ``load_benchmark(..., reproduction=True)``
- Static ``max_length=100`` padding and truncation
- Batch 16 shuffled, ``torch.optim.AdamW(lr=2e-5)`` (PyTorch default weight decay 0.01),
  linear decay without warmup for 20 epochs, gradient clipping 1.0, fp32
- ``CrossEntropyLoss`` with Train ``class_weight="balanced"`` (``N / (4 * n_k)``)
- Early stopping patience 3 on Dev weighted loss, restoring the best-Dev-loss checkpoint
- Seeds ``{42, 13, 2026}``.

R1 is research-only (AGENTS rule 11). It uses the registered Dev early-stopping
exception, never reads Test labels, and never influences project design decisions.
"""

import importlib.metadata
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray
from safetensors.torch import load_file
from torch import Tensor, nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.fingerprints import ARCHIVES, FILES, verify_corpora
from reviewtrust.data.storage import json_bytes
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.metrics import macro_f1
from reviewtrust.models.backbones import load_backbone, load_backbone_specs
from reviewtrust.models.neural import R1Model
from reviewtrust.training.neural import (
    _prune_checkpoints,
    _restore_rng,
    _rng_state,
    _save_weights,
    _seed,
    _synchronize,
)
from reviewtrust.training.neural_runner import _require_cuda, _resource
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    verify_predictions,
    write_matching,
)
from reviewtrust.training.screen import (
    _read_verified,
    _recover_result,
    _remove_completed_checkpoints,
    _report,
    _write_result,
)

_FIELDS = {
    "version", "backbone", "input_column", "max_length", "padding", "truncation", "dropout",
    "batch_size", "learning_rate", "weight_decay", "max_epochs", "warmup_ratio", "grad_clip_norm",
    "class_weight", "early_stopping_patience", "early_stopping_metric", "seeds", "precision",
    "device", "backbones_config", "local_files_only",
}
_EXPECTED: dict[str, Any] = {
    "version": "r1_reproduction_v1",
    "backbone": "phobert",
    "input_column": "clean_tokenized_comment",
    "max_length": 100,
    "padding": "max_length",
    "truncation": True,
    "dropout": 0.3,
    "batch_size": 16,
    "learning_rate": 2e-5,
    "weight_decay": 0.01,
    "max_epochs": 20,
    "warmup_ratio": 0.0,
    "grad_clip_norm": 1.0,
    "class_weight": "balanced",
    "early_stopping_patience": 3,
    "early_stopping_metric": "dev_weighted_loss",
    "seeds": [42, 13, 2026],
    "precision": "fp32",
}
_TRAIN_ROWS = 14284
_DEV_ROWS = 1589


@dataclass(frozen=True)
class R1Example:
    """Private, pre-tokenized fixed-length R1 example."""

    row_id: str
    input_ids: tuple[int, ...]
    attention_mask: tuple[int, ...]
    label: int


@dataclass(frozen=True)
class R1TrainConfig:
    """Single-seed R1 fit recipe with resumable epoch checkpoints."""

    model_factory: Callable[[], nn.Module]
    checkpoint_dir: Path
    model_identity: str
    seed: int = 42
    learning_rate: float = 2e-5
    weight_decay: float = 0.01
    max_epochs: int = 20
    batch_size: int = 16
    patience: int = 3
    grad_clip_norm: float = 1.0
    device: str = "cpu"
    resume: bool = True
    stop_after_epoch: int | None = None


@dataclass(frozen=True)
class R1EpochResult:
    """Aggregate per-epoch Train and Dev metrics (learning curves, no row outputs)."""

    epoch: int
    train_loss: float
    train_macro_f1: float
    dev_weighted_loss: float
    dev_unweighted_nll: float
    dev_macro_f1: float
    dev_accuracy: float
    optimizer_steps: int
    train_seconds: float
    dev_seconds: float


@dataclass(frozen=True)
class R1SeedResult:
    """Best-Dev-loss checkpoint outputs and aggregate history for one R1 seed."""

    dev_row_ids: tuple[str, ...]
    dev_logits: NDArray[np.float32]
    class_weights: tuple[float, ...]
    best_epoch: int
    best_dev_weighted_loss: float
    epochs_run: int
    history: tuple[R1EpochResult, ...]
    checkpoint_dir: Path
    runtime_seconds: float
    device: str


class _R1Dataset(Dataset[R1Example]):
    def __init__(self, items: Sequence[R1Example]) -> None:
        self.items = items

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, index: int) -> R1Example:
        return self.items[index]


def _collate_r1(examples: Sequence[R1Example]) -> dict[str, Tensor]:
    if not examples:
        raise ValueError("Cannot collate an empty R1 batch.")
    width = len(examples[0].input_ids)
    if any(len(item.input_ids) != width or len(item.attention_mask) != width for item in examples):
        raise ValueError("R1 examples must share the padded sequence width.")
    return {
        "input_ids": torch.tensor([item.input_ids for item in examples], dtype=torch.long),
        "attention_mask": torch.tensor([item.attention_mask for item in examples], dtype=torch.long),
        "labels": torch.tensor([item.label for item in examples], dtype=torch.long),
    }


def balanced_class_weights(labels: Sequence[int]) -> NDArray[np.float32]:
    """Compute Train balanced class weights ``N / (4 * n_k)`` for classes 0..3."""
    counts = np.bincount(np.asarray(labels, dtype=np.int64), minlength=4)
    if len(counts) != 4 or (counts <= 0).any():
        raise ValueError("R1 balanced class weights require positive counts for all four classes.")
    return cast(NDArray[np.float32], (counts.sum() / (4.0 * counts)).astype(np.float32))


def _validate_r1_train_config(cfg: R1TrainConfig) -> torch.device:
    if not isinstance(cfg.model_identity, str) or not cfg.model_identity.strip():
        raise ValueError("R1 requires a nonempty model identity.")
    if type(cfg.max_epochs) is not int or not 1 <= cfg.max_epochs <= 20:
        raise ValueError("R1 max_epochs must be an integer in [1, 20].")
    if type(cfg.batch_size) is not int or cfg.batch_size < 1:
        raise ValueError("R1 batch_size must be a positive integer.")
    if type(cfg.patience) is not int or cfg.patience < 1:
        raise ValueError("R1 early-stopping patience must be a positive integer.")
    if not math.isfinite(cfg.learning_rate) or cfg.learning_rate <= 0:
        raise ValueError("R1 learning rate must be finite and positive.")
    if not math.isfinite(cfg.weight_decay) or cfg.weight_decay < 0:
        raise ValueError("R1 weight decay must be finite and nonnegative.")
    if not math.isfinite(cfg.grad_clip_norm) or cfg.grad_clip_norm <= 0:
        raise ValueError("R1 grad_clip_norm must be finite and positive.")
    if type(cfg.seed) is not int or not 0 <= cfg.seed < 2**32:
        raise ValueError("R1 seed must be an unsigned 32-bit integer.")
    if cfg.stop_after_epoch is not None and (
        type(cfg.stop_after_epoch) is not int or not 1 <= cfg.stop_after_epoch <= cfg.max_epochs
    ):
        raise ValueError("R1 interruption epoch must lie inside [1, max_epochs].")
    device = torch.device(cfg.device)
    if device.type not in ("cpu", "cuda"):
        raise ValueError("R1 supports CPU or CUDA.")
    if device.type == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested, but no CUDA device is available.")
    return device


def _validate_r1_partitions(train: Sequence[R1Example], dev: Sequence[R1Example]) -> None:
    if not train or not dev:
        raise ValueError("R1 requires nonempty Train and Dev partitions.")
    seen: set[str] = set()
    width = len(train[0].input_ids)
    for item in (*train, *dev):
        if not item.row_id or item.row_id in seen:
            raise ValueError("R1 row IDs must be nonempty and disjoint across Train and Dev.")
        seen.add(item.row_id)
        if len(item.input_ids) != width or len(item.attention_mask) != width or not 1 <= width <= 256:
            raise ValueError("R1 inputs must have uniform padded length in [1, 256].")
        if type(item.label) is not int or item.label not in range(4):
            raise ValueError("R1 labels must be integers in [0, 3].")


def _r1_identity(cfg: R1TrainConfig, train: Sequence[R1Example], dev: Sequence[R1Example]) -> str:
    metadata = {
        "model_identity": cfg.model_identity, "seed": cfg.seed, "learning_rate": cfg.learning_rate,
        "weight_decay": cfg.weight_decay, "max_epochs": cfg.max_epochs, "batch_size": cfg.batch_size,
        "patience": cfg.patience, "grad_clip_norm": cfg.grad_clip_norm, "device": cfg.device,
    }
    digest = sha256(json.dumps(metadata, sort_keys=True).encode())
    for index, partition in enumerate((train, dev)):
        digest.update(f"partition:{index}:size:{len(partition)}".encode())
        for item in partition:
            payload = [item.row_id, item.input_ids, item.attention_mask, item.label]
            digest.update(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode())
    return digest.hexdigest()


def _evaluate_r1(
    model: nn.Module, loader: DataLoader[dict[str, Tensor]], weights: Tensor, device: torch.device,
) -> tuple[float, float, NDArray[np.float32]]:
    model.eval()
    weighted_sum, weight_total, unweighted_sum, count = 0.0, 0.0, 0.0, 0
    chunks: list[NDArray[np.float32]] = []
    with torch.inference_mode():
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)
            logits = cast(Tensor, model(input_ids=input_ids, attention_mask=attention_mask)).float()
            weighted_sum += float(F.cross_entropy(logits, labels, weight=weights, reduction="sum").item())
            weight_total += float(weights[labels].sum().item())
            unweighted_sum += float(F.cross_entropy(logits, labels, reduction="sum").item())
            count += len(labels)
            chunks.append(logits.cpu().numpy())
    if not math.isfinite(weighted_sum) or not math.isfinite(unweighted_sum) or weight_total <= 0 or count == 0:
        raise FloatingPointError("R1 Dev loss is nonfinite.")
    logits_all = np.concatenate(chunks).astype(np.float32)
    return weighted_sum / weight_total, unweighted_sum / count, logits_all


def _save_r1_checkpoint(
    model: nn.Module, optimizer: torch.optim.Optimizer, scheduler: torch.optim.lr_scheduler.LambdaLR,
    generator: torch.Generator, directory: Path, epoch: int, identity: str,
    best_epoch: int, best_loss: float, stale_epochs: int, history: Sequence[R1EpochResult],
) -> None:
    _save_weights(model, directory / f"epoch-{epoch:02d}.safetensors")
    trainer = {
        "identity": identity, "epoch": epoch, "best_epoch": best_epoch, "best_loss": best_loss,
        "stale_epochs": stale_epochs, "history": [asdict(item) for item in history],
        "optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(),
        "rng": _rng_state(generator),
    }
    temporary = directory / "trainer.tmp"
    torch.save(trainer, temporary)
    temporary.replace(directory / f"trainer-{epoch:02d}.pt")
    pointer = directory / "latest.tmp"
    pointer.write_text(json.dumps({"epoch": epoch}), encoding="utf-8")
    pointer.replace(directory / "latest.json")


def train_r1_seed(
    cfg: R1TrainConfig, train: Sequence[R1Example], dev: Sequence[R1Example],
) -> R1SeedResult:
    """Fit one R1 seed in fp32 with Dev-loss early stopping and restore best checkpoint."""
    started = perf_counter()
    device = _validate_r1_train_config(cfg)
    _validate_r1_partitions(train, dev)
    _seed(cfg.seed)
    weights_np = balanced_class_weights([item.label for item in train])
    weights = torch.tensor(weights_np, dtype=torch.float32, device=device)
    model = cfg.model_factory().to(device)
    criterion = nn.CrossEntropyLoss(weight=weights, reduction="mean")
    optimizer = torch.optim.AdamW(
        [param for param in model.parameters() if param.requires_grad],
        lr=cfg.learning_rate, weight_decay=cfg.weight_decay,
    )
    generator = torch.Generator().manual_seed(cfg.seed)
    train_loader = cast(DataLoader[dict[str, Tensor]], DataLoader(
        _R1Dataset(train), batch_size=cfg.batch_size, shuffle=True,
        collate_fn=_collate_r1, generator=generator, num_workers=0,
    ))
    dev_loader = cast(DataLoader[dict[str, Tensor]], DataLoader(
        _R1Dataset(dev), batch_size=cfg.batch_size, shuffle=False,
        collate_fn=_collate_r1, num_workers=0,
    ))
    total_steps = len(train_loader) * cfg.max_epochs
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lambda step: max(0.0, (total_steps - step) / total_steps),
    )
    directory = Path(cfg.checkpoint_dir)
    directory.mkdir(parents=True, exist_ok=True)
    identity = _r1_identity(cfg, train, dev)
    last_epoch, best_epoch, stale_epochs = 0, 0, 0
    best_loss = float("inf")
    history: list[R1EpochResult] = []
    pointer = directory / "latest.json"
    if pointer.exists():
        if not cfg.resume:
            raise FileExistsError("R1 checkpoint directory already contains a run.")
        last_epoch = json.loads(pointer.read_text(encoding="utf-8"))["epoch"]
        if type(last_epoch) is not int or not 1 <= last_epoch <= cfg.max_epochs:
            raise ValueError("Invalid private R1 checkpoint epoch.")
        trainer = torch.load(directory / f"trainer-{last_epoch:02d}.pt", map_location="cpu", weights_only=True)
        if trainer["identity"] != identity:
            raise ValueError("Resume config or private R1 partitions differ from the checkpoint.")
        model.load_state_dict(load_file(str(directory / f"epoch-{last_epoch:02d}.safetensors"), device=str(device)))
        optimizer.load_state_dict(trainer["optimizer"])
        scheduler.load_state_dict(trainer["scheduler"])
        best_epoch, best_loss, stale_epochs = trainer["best_epoch"], trainer["best_loss"], trainer["stale_epochs"]
        history = [R1EpochResult(**item) for item in trainer["history"]]
        _restore_rng(trainer["rng"], generator)

    dev_gold = np.asarray([item.label for item in dev], dtype=np.int64)
    limit = cfg.stop_after_epoch if cfg.stop_after_epoch is not None else cfg.max_epochs
    for epoch in range(last_epoch + 1, limit + 1):
        if stale_epochs >= cfg.patience:
            break
        _synchronize(device)
        train_start = perf_counter()
        model.train()
        total_loss, total_weight, steps = 0.0, 0.0, 0
        train_trues: list[int] = []
        train_preds: list[int] = []
        for batch in train_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = cast(Tensor, model(input_ids=input_ids, attention_mask=attention_mask))
            loss = criterion(logits, labels)
            if not torch.isfinite(loss):
                raise FloatingPointError("R1 training loss is nonfinite.")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=cfg.grad_clip_norm)
            optimizer.step()
            scheduler.step()
            steps += 1
            batch_weight = float(weights[labels].sum().item())
            total_loss += float(loss.detach().item()) * batch_weight
            total_weight += batch_weight
            train_trues.extend(labels.cpu().tolist())
            train_preds.extend(logits.detach().argmax(dim=1).cpu().tolist())
        _synchronize(device)
        train_seconds = perf_counter() - train_start

        dev_start = perf_counter()
        dev_weighted, dev_unweighted, dev_logits = _evaluate_r1(model, dev_loader, weights, device)
        _synchronize(device)
        dev_seconds = perf_counter() - dev_start

        dev_preds = dev_logits.argmax(axis=1)
        history.append(R1EpochResult(
            epoch=epoch,
            train_loss=total_loss / total_weight,
            train_macro_f1=macro_f1(train_trues, train_preds),
            dev_weighted_loss=dev_weighted,
            dev_unweighted_nll=dev_unweighted,
            dev_macro_f1=macro_f1(dev_gold, dev_preds),
            dev_accuracy=float((dev_preds == dev_gold).mean()),
            optimizer_steps=steps,
            train_seconds=train_seconds,
            dev_seconds=dev_seconds,
        ))
        if dev_weighted < best_loss:
            best_loss, best_epoch, stale_epochs = dev_weighted, epoch, 0
            _save_weights(model, directory / "best.safetensors")
        else:
            stale_epochs += 1
        _save_r1_checkpoint(
            model, optimizer, scheduler, generator, directory, epoch, identity,
            best_epoch, best_loss, stale_epochs, history,
        )
        _prune_checkpoints(directory, epoch, best_epoch)

    model.load_state_dict(load_file(str(directory / f"epoch-{best_epoch:02d}.safetensors"), device=str(device)))
    _save_weights(model, directory / "best.safetensors")
    best_weighted, _, best_logits = _evaluate_r1(model, dev_loader, weights, device)
    return R1SeedResult(
        dev_row_ids=tuple(item.row_id for item in dev),
        dev_logits=best_logits,
        class_weights=tuple(float(value) for value in weights_np),
        best_epoch=best_epoch,
        best_dev_weighted_loss=best_weighted,
        epochs_run=len(history),
        history=tuple(history),
        checkpoint_dir=directory,
        runtime_seconds=perf_counter() - started,
        device=str(device),
    )


def load_r1_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N09 R1 recipe (ML_SPEC 4.4)."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete r1_reproduction_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N09 config differs from the registered ML_SPEC 4.4 recipe.")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("N09 local_files_only must be a boolean.")
    for name in ("device", "backbones_config"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N09 requires explicit device and backbone config paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N09 corpus fitting requires CUDA.")
    return cast(dict[str, Any], cfg)


def r1_plan(config: Path) -> dict[str, Any]:
    """Describe N09 without loading corpus rows, tokenizers or model weights."""
    cfg = load_r1_config(config)
    specs = load_backbone_specs(_resource(config, cfg["backbones_config"]))
    spec = specs[cfg["backbone"]]
    return {
        "version": "r1_plan_v1",
        "task": "N09",
        "model": "R1",
        "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": asdict(spec),
        "input_column": cfg["input_column"],
        "max_length": cfg["max_length"],
        "seeds": cfg["seeds"],
        "total_fits": len(cfg["seeds"]),
        "max_epochs": cfg["max_epochs"],
        "early_stopping_patience": cfg["early_stopping_patience"],
        "precision": cfg["precision"],
        "dev_exception": "AGENTS rule 11 / ML_SPEC 4.4 (authors' Dev early stopping only; no design decisions)",
        "fits_started": 0,
        "test_used": False,
    }


def _encode_r1_split(frame: Any, tokenizer: Any, max_length: int) -> tuple[list[R1Example], dict[str, Any]]:
    examples: list[R1Example] = []
    empty_inputs = 0
    truncated = 0
    for row in frame.itertuples(index=False):
        text = row.clean_tokenized_comment
        if not isinstance(text, str):
            raise TypeError("clean_tokenized_comment must be a string.")
        if not text.strip():
            empty_inputs += 1
        untruncated = tokenizer.encode(text, add_special_tokens=True, truncation=False)
        truncated += int(len(untruncated) > max_length)
        encoded = tokenizer(
            text,
            padding="max_length",
            max_length=max_length,
            truncation=True,
            add_special_tokens=True,
            return_attention_mask=True,
            return_token_type_ids=False,
        )
        ids = tuple(int(value) for value in encoded["input_ids"])
        mask = tuple(int(value) for value in encoded["attention_mask"])
        if len(ids) != max_length or len(mask) != max_length:
            raise ValueError("R1 tokenizer did not produce fixed max_length sequences.")
        examples.append(R1Example(row.row_id, ids, mask, int(row.label)))
    return examples, {
        "rows": len(examples),
        "empty_inputs": empty_inputs,
        "truncated_rows": truncated,
        "truncation_rate": truncated / len(examples),
    }


def run_r1(
    config: Path,
    data: Path,
    output: Path,
    *,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run or resume N09 (3 seeds) and keep verified best-Dev-loss checkpoints for E03."""
    cfg = load_r1_config(config)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N09 output requires a new directory or an existing R1 identity.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    spec = load_backbone_specs(specs_path)[cfg["backbone"]]
    verify_corpora(data)
    # Registered R1 exception (AGENTS rule 11, ML_SPEC 4.4): Train + Dev only, never Test.
    frame = load_benchmark(data / "raw/vispamdetection", splits=("train", "dev"), reproduction=True)
    train_frame = frame.loc[frame["split"] == "train"].reset_index(drop=True)
    dev_frame = frame.loc[frame["split"] == "dev"].reset_index(drop=True)
    if len(train_frame) != _TRAIN_ROWS or len(dev_frame) != _DEV_ROWS:
        raise ValueError("Unexpected official ViSpamReviews Train/Dev counts for R1.")
    train_ids = train_frame["row_id"].tolist()
    dev_ids = dev_frame["row_id"].tolist()
    dev_gold = dev_frame["label"].to_numpy(dtype=np.int64)

    package = Path(__file__).resolve().parents[1]
    versions = {name: importlib.metadata.version(name) for name in (
        "torch", "transformers", "tokenizers", "numpy", "pandas", "scikit-learn",
        "safetensors", "huggingface_hub",
    )}
    identity: dict[str, Any] = {
        "config": cfg,
        "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": asdict(spec),
        "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
        "source_files_sha256": {
            path.relative_to(package).as_posix(): sha256(path.read_bytes()).hexdigest()
            for path in sorted(package.rglob("*.py"))
        },
        "versions": versions,
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(device),
        "dataset_hashes": {**ARCHIVES, **FILES},
    }
    identity_sha256 = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())

    cache: dict[str, Any] = {}

    def encoded() -> tuple[list[R1Example], list[R1Example], dict[str, Any]]:
        if "train" not in cache:
            tokenizer, tokenizer_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
            train_items, train_meta = _encode_r1_split(train_frame, tokenizer, cfg["max_length"])
            dev_items, dev_meta = _encode_r1_split(dev_frame, tokenizer, cfg["max_length"])
            encoding = {
                "files_sha256": tokenizer_hashes,
                "train": train_meta,
                "dev": dev_meta,
            }
            write_matching(output / "tokenizers" / f"{cfg['backbone']}.json", json_bytes(encoding))
            cache.update(train=train_items, dev=dev_items, encoding=encoding)
        return cache["train"], cache["dev"], cache["encoding"]

    seeds_out: dict[str, Any] = {}
    kept_checkpoints: dict[str, dict[str, str]] = {}
    total_runtime = 0.0

    for seed in cfg["seeds"]:
        run_id = f"N09.R1.{cfg['backbone']}.seed{seed}"
        job = output / "jobs" / run_id
        completed = job / "result.json"
        _recover_result(completed)
        if completed.exists():
            saved = _read_verified(completed)
            if verify_predictions(run_id, directory=output / "predictions") != saved["prediction_hashes"]:
                raise ValueError("N09 Dev predictions differ from the completed seed.")
        else:
            train_items, dev_items, encoding = encoded()
            train_cfg = R1TrainConfig(
                model_factory=lambda: R1Model(load_backbone(spec, local_files_only=cfg["local_files_only"])),
                checkpoint_dir=job / "checkpoints",
                model_identity=f"{identity_sha256}:R1:{cfg['backbone']}",
                seed=seed,
                learning_rate=cfg["learning_rate"],
                weight_decay=cfg["weight_decay"],
                max_epochs=cfg["max_epochs"],
                batch_size=cfg["batch_size"],
                patience=cfg["early_stopping_patience"],
                grad_clip_norm=cfg["grad_clip_norm"],
                device=str(device),
            )
            result = train_r1_seed(train_cfg, train_items, dev_items)
            if list(result.dev_row_ids) != dev_ids:
                raise ValueError("N09 trainer changed Dev row order.")
            hashes = save_predictions(
                run_id,
                directory=output / "predictions",
                row_ids=np.asarray(dev_ids),
                logits=result.dev_logits,
                labels=dev_gold,
            )
            best_sha = sha256((job / "checkpoints/best.safetensors").read_bytes()).hexdigest()
            saved = {
                "run_id": run_id,
                "task": "N09",
                "model": "R1",
                "seed": seed,
                "train_rows": len(train_ids),
                "dev_rows": len(dev_ids),
                "class_weights": list(result.class_weights),
                "best_epoch": result.best_epoch,
                "epochs_run": result.epochs_run,
                "best_dev_weighted_loss": result.best_dev_weighted_loss,
                "dev_metrics": _report(dev_gold, result.dev_logits),
                "history": [asdict(item) for item in result.history],
                "runtime_seconds": result.runtime_seconds,
                "prediction_hashes": hashes,
                "best_checkpoint_sha256": best_sha,
                "encoding": encoding,
                "code_identity": code_identity(),
                "checkpoint_policy": "kept_best_for_E03",
            }
            _write_result(completed, saved)
        arrays = output / "predictions" / run_id
        ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
        labels = np.load(arrays / "labels.npy", allow_pickle=False)
        logits = np.load(arrays / "logits.npy", allow_pickle=False)
        if ids != dev_ids or not np.array_equal(labels, dev_gold):
            raise ValueError("N09 Dev arrays do not match the official Dev split.")
        if _report(labels, logits) != saved["dev_metrics"]:
            raise ValueError("N09 Dev metrics do not match its private predictions.")
        _remove_completed_checkpoints(job, saved, keep_best=True)
        seeds_out[str(seed)] = saved
        kept_checkpoints[run_id] = {
            "path": f"jobs/{run_id}/checkpoints/best.safetensors",
            "sha256": saved["best_checkpoint_sha256"],
        }
        total_runtime += float(saved["runtime_seconds"])
        append_run(RunRecord(
            run_id=run_id,
            model_id="R1",
            manifest="official_train_dev_r1_exception",
            manifest_sha256=FILES["full_meta_data.zip:full_meta_data/preprocessed/dev.csv"],
            fold=None,
            seed=seed,
            dataset_hashes=identity["dataset_hashes"],
            config={"backbone": cfg["backbone"], "learning_rate": cfg["learning_rate"],
                    "max_length": cfg["max_length"], "identity_sha256": identity_sha256},
            metrics=saved["dev_metrics"],
            runtime_seconds=saved["runtime_seconds"],
            preprocess_version="author_clean_tokenized_comment",
            segmenter_version="author_prebuilt_column",
            backbone_revision=spec.revision,
            device=str(device),
            library_versions=versions,
            **saved["code_identity"],
        ), output / "runs.json")
        if progress is not None:
            progress({"run_id": run_id, "status": "verified", "best_epoch": saved["best_epoch"],
                      "dev_macro_f1": saved["dev_metrics"]["macro_f1"]})

    macro_values = [seeds_out[str(seed)]["dev_metrics"]["macro_f1"] for seed in cfg["seeds"]]
    summary: dict[str, Any] = {
        "version": "r1_reproduction_v1",
        "status": "complete",
        "task": "N09",
        "model": "R1",
        "backbone": cfg["backbone"],
        "backbone_revision": spec.revision,
        "recipe": {
            "input_column": cfg["input_column"],
            "max_length": cfg["max_length"],
            "batch_size": cfg["batch_size"],
            "learning_rate": cfg["learning_rate"],
            "weight_decay": cfg["weight_decay"],
            "optimizer": "torch.optim.AdamW",
            "schedule": "linear_without_warmup",
            "max_epochs": cfg["max_epochs"],
            "early_stopping_patience": cfg["early_stopping_patience"],
            "early_stopping_metric": cfg["early_stopping_metric"],
            "class_weight": cfg["class_weight"],
            "precision": cfg["precision"],
            "transformers_version": versions["transformers"],
            "authors_notebook_transformers_version": "4.27.3",
        },
        "seeds": seeds_out,
        "dev_macro_f1_mean": float(np.mean(macro_values)),
        "dev_macro_f1_sd": float(np.std(macro_values, ddof=1)),
        "seed_sd_ddof": 1,
        "kept_checkpoints": kept_checkpoints,
        "total_fits": len(cfg["seeds"]),
        "runtime_seconds_total": total_runtime,
        "device": str(device),
        "gpu_name": identity["gpu_name"],
        "versions": versions,
        "identity_sha256": identity_sha256,
        "dev_used_under_r1_exception": True,
        "test_used": False,
        "design_decisions_influenced": False,
        "interpretation": (
            "Authors' reproduction recipe (ML_SPEC 4.4, AGENTS rule 11); Dev early stopping only, "
            "no project design decisions, Test evaluation deferred to E03 after design-freeze"
        ),
    }
    _write_result(output / "summary.json", summary)
    return summary
