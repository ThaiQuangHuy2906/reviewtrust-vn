"""Fold-local neural fitting with resumable, private epoch checkpoints.

Scoring labels never enter the training loop. The caller supplies the frozen
outer and inner partitions and constructs the model from its recorded pin.
"""

import json
import math
import random
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any, Literal, cast

import numpy as np
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file, save_file
from torch import Tensor, nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

from reviewtrust.models.losses import ImbalanceLoss, make_loss


@dataclass(frozen=True)
class NeuralExample:
    """Private, pre-encoded input. No raw review or description text is needed."""

    row_id: str
    input_ids: tuple[int, ...]
    special_tokens_mask: tuple[int, ...]
    label: int | tuple[float, ...] | None
    product_group: str | None = None
    description_embeddings: NDArray[np.float32] | None = None
    category_id: int = 0
    copy_containment: float = 0.0


@dataclass(frozen=True)
class NeuralTrainConfig:
    """One preselected fit recipe; this object does not perform any search."""

    model_factory: Callable[[], nn.Module]
    checkpoint_dir: Path
    learning_rate: float
    pad_token_id: int
    model_identity: str
    seed: int = 42
    max_epochs: int = 10
    batch_size: int = 16
    gradient_accumulation_steps: int = 1
    loss_id: str = "L0"
    device: str = "cpu"
    task: Literal["reviewguard", "insight"] = "reviewguard"
    grouped: bool = False
    resume: bool = True
    stop_after_epoch: int | None = None
    checkpoint_retention: Literal["all", "latest_best"] = "all"


@dataclass(frozen=True)
class EpochResult:
    """Aggregate epoch measurements without row-level outputs."""

    epoch: int
    train_loss: float
    stop_nll: float
    optimizer_steps: int
    train_seconds: float
    stop_seconds: float

    @property
    def epoch_seconds(self) -> float:
        """Training plus stopping evaluation, excluding model/cache loading."""
        return self.train_seconds + self.stop_seconds


@dataclass(frozen=True)
class FoldResult:
    """Best-checkpoint logits and aggregate evidence; logits stay private."""

    score_row_ids: tuple[str, ...]
    score_logits: NDArray[np.float32]
    best_epoch: int
    best_stop_nll: float
    epochs_run: int
    history: tuple[EpochResult, ...]
    checkpoint_dir: Path
    runtime_seconds: float
    device: str


class _Examples(Dataset[NeuralExample]):
    def __init__(self, values: Sequence[NeuralExample]) -> None:
        self.values = values

    def __len__(self) -> int:
        return len(self.values)

    def __getitem__(self, index: int) -> NeuralExample:
        return self.values[index]


def _validate_example(item: NeuralExample) -> None:
    if not isinstance(item.row_id, str) or not item.row_id:
        raise ValueError("Each example needs a nonempty private row ID.")
    if not 2 <= len(item.input_ids) <= 256:
        raise ValueError("Each encoded sequence must contain 2 to 256 tokens.")
    if len(item.input_ids) == 2:
        raise ValueError("A review must contain at least one usable content token.")
    if any(type(token) is not int or token < 0 for token in item.input_ids):
        raise ValueError("Input token IDs must be nonnegative integers.")
    mask = item.special_tokens_mask
    if len(mask) != len(item.input_ids) or any(type(value) is not int or value not in (0, 1) for value in mask):
        raise ValueError("A binary special-token mask must align with the input IDs.")
    if sum(mask) != 2 or mask[0] != 1 or mask[-1] != 1:
        raise ValueError("Each unpadded sequence must identify its two boundary special tokens.")
    if type(item.category_id) is not int or item.category_id < 0:
        raise ValueError("Category ID must be a nonnegative fitting-vocabulary index.")
    if not math.isfinite(item.copy_containment) or not 0 <= item.copy_containment <= 1:
        raise ValueError("Copy containment must be finite and in [0, 1].")
    if item.description_embeddings is not None:
        embeddings = item.description_embeddings
        if (not isinstance(embeddings, np.ndarray) or embeddings.ndim != 2
                or not 1 <= embeddings.shape[0] <= 4 or embeddings.shape[1] != 768
                or not np.issubdtype(embeddings.dtype, np.floating) or not np.isfinite(embeddings).all()):
            raise ValueError("Description cache must contain finite [windows<=4, 768] floating-point values.")


class NeuralCollator:
    """Pad only to this batch's longest sequence, using the declared pad ID."""

    def __init__(self, pad_token_id: int) -> None:
        if type(pad_token_id) is not int or pad_token_id < 0:
            raise ValueError("A nonnegative explicit pad token ID is required.")
        self.pad_token_id = pad_token_id

    def __call__(self, examples: Sequence[NeuralExample]) -> dict[str, Tensor]:
        """Build masks, labels and optional cached context without tokenizing."""
        if not examples:
            raise ValueError("Cannot collate an empty batch.")
        for item in examples:
            _validate_example(item)
        size, length = len(examples), max(len(item.input_ids) for item in examples)
        ids = torch.full((size, length), self.pad_token_id, dtype=torch.long)
        attention = torch.zeros((size, length), dtype=torch.long)
        specials = torch.ones((size, length), dtype=torch.long)
        for index, item in enumerate(examples):
            end = len(item.input_ids)
            ids[index, :end] = torch.tensor(item.input_ids)
            attention[index, :end] = 1
            specials[index, :end] = torch.tensor(item.special_tokens_mask)
        batch = {"input_ids": ids, "attention_mask": attention, "special_tokens_mask": specials}
        labels = [item.label for item in examples]
        if all(label is not None for label in labels):
            dtype = torch.long if all(type(label) is int for label in labels) else torch.float32
            batch["labels"] = torch.tensor(labels, dtype=dtype)
        elif any(label is not None for label in labels):
            raise ValueError("A batch must have all labels present or all absent.")
        has_description = [item.description_embeddings is not None for item in examples]
        if any(has_description):
            if not all(has_description):
                raise ValueError("M5 context is required for every example in its fitting population.")
            caches = [cast(NDArray[np.float32], item.description_embeddings) for item in examples]
            windows = max(cache.shape[0] for cache in caches)
            embeddings = torch.zeros((size, windows, 768), dtype=torch.float32)
            window_mask = torch.zeros((size, windows), dtype=torch.long)
            for index, cache in enumerate(caches):
                embeddings[index, :len(cache)] = torch.from_numpy(np.array(cache, dtype=np.float32, copy=True))
                window_mask[index, :len(cache)] = 1
            batch.update({
                "description_embeddings": embeddings, "description_mask": window_mask,
                "category_ids": torch.tensor([item.category_id for item in examples], dtype=torch.long),
                "copy_containment": torch.tensor([item.copy_containment for item in examples], dtype=torch.float32),
            })
        return batch


def adamw_parameter_groups(model: nn.Module) -> list[dict[str, Any]]:
    """Apply weight decay 0.01 except to every bias and LayerNorm parameter."""
    no_decay = {
        id(parameter) for module in model.modules() if isinstance(module, nn.LayerNorm)
        for parameter in module.parameters(recurse=False)
    }
    decayed: list[nn.Parameter] = []
    undecayed: list[nn.Parameter] = []
    for name, parameter in model.named_parameters():
        if parameter.requires_grad:
            destination = undecayed if name.endswith("bias") or id(parameter) in no_decay else decayed
            destination.append(parameter)
    return [{"params": decayed, "weight_decay": 0.01}, {"params": undecayed, "weight_decay": 0.0}]


def _seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def _validate_config(cfg: NeuralTrainConfig) -> torch.device:
    if cfg.checkpoint_retention not in ("all", "latest_best"):
        raise ValueError("Unknown checkpoint retention policy.")
    if not isinstance(cfg.model_identity, str) or not cfg.model_identity.strip():
        raise ValueError("A nonempty registered model identity is required for checkpoint binding.")
    if type(cfg.max_epochs) is not int or not 1 <= cfg.max_epochs <= 10:
        raise ValueError("The recipe permits 1 to 10 epochs.")
    if (type(cfg.batch_size) is not int or type(cfg.gradient_accumulation_steps) is not int
            or cfg.batch_size < 1 or cfg.gradient_accumulation_steps < 1
            or cfg.batch_size * cfg.gradient_accumulation_steps != 16):
        raise ValueError("The effective batch size must be 16.")
    if not math.isfinite(cfg.learning_rate) or cfg.learning_rate <= 0:
        raise ValueError("Learning rate must be finite and positive.")
    if type(cfg.seed) is not int or not 0 <= cfg.seed < 2**32:
        raise ValueError("The seed must be an unsigned 32-bit integer.")
    if cfg.task not in ("reviewguard", "insight") or (cfg.task == "insight" and cfg.loss_id != "L0"):
        raise ValueError("I2 uses unweighted BCE; ReviewGuard uses a registered imbalance loss.")
    if cfg.stop_after_epoch is not None and (
        type(cfg.stop_after_epoch) is not int or not 1 <= cfg.stop_after_epoch <= cfg.max_epochs
    ):
        raise ValueError("An interruption boundary must be an epoch in the configured schedule.")
    device = torch.device(cfg.device)
    if device.type not in ("cpu", "cuda"):
        raise ValueError("The registered trainer supports CPU or CUDA.")
    if device.type == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested, but no CUDA device is available.")
    return device


def _validate_partitions(
    cfg: NeuralTrainConfig, fit: Sequence[NeuralExample], stop: Sequence[NeuralExample],
    score: Sequence[NeuralExample],
) -> None:
    if not fit or not stop:
        raise ValueError("Fitting and stopping partitions must both be nonempty.")
    seen: set[str] = set()
    groups_seen: set[str] = set()
    for partition_index, partition in enumerate((fit, stop, score)):
        local_ids: set[str] = set()
        local_groups: set[str] = set()
        for item in partition:
            _validate_example(item)
            if item.row_id in seen or item.row_id in local_ids:
                raise ValueError("Fitting, stopping and scoring row IDs must be unique and disjoint.")
            local_ids.add(item.row_id)
            if cfg.grouped:
                if not item.product_group:
                    raise ValueError("Grouped training requires a product group for each example.")
                local_groups.add(item.product_group)
            if partition_index < 2:
                if cfg.task == "reviewguard":
                    if type(item.label) is not int or item.label not in range(4):
                        raise ValueError("Fitting and stopping need integer class labels in [0, 3].")
                elif (not isinstance(item.label, tuple) or len(item.label) != 30
                        or any(value not in (0, 1) for value in item.label)):
                    raise ValueError("I2 needs 30 binary targets per fitting or stopping example.")
        if cfg.grouped and groups_seen.intersection(local_groups):
            raise ValueError("Product groups must be disjoint across the three partitions.")
        groups_seen.update(local_groups)
        seen.update(local_ids)
    all_examples = [*fit, *stop, *score]
    if any(item.description_embeddings is not None for item in all_examples) and not all(
        item.description_embeddings is not None for item in all_examples
    ):
        raise ValueError("The M5 population must contain usable description windows for every example.")


def _loader(
    values: Sequence[NeuralExample], cfg: NeuralTrainConfig, *, shuffle: bool,
    generator: torch.Generator | None = None,
) -> DataLoader[dict[str, Tensor]]:
    if generator is None:
        generator = torch.Generator().manual_seed(cfg.seed)
    return cast(DataLoader[dict[str, Tensor]], DataLoader(
        _Examples(values), batch_size=cfg.batch_size, shuffle=shuffle,
        collate_fn=NeuralCollator(cfg.pad_token_id), generator=generator, num_workers=0,
    ))


def _forward(model: nn.Module, batch: dict[str, Tensor], device: torch.device) -> Tensor:
    inputs = {key: value.to(device) for key, value in batch.items() if key != "labels"}
    return cast(Tensor, model(**inputs))


def _synchronize(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def _evaluate(
    model: nn.Module, values: Sequence[NeuralExample], cfg: NeuralTrainConfig, device: torch.device,
) -> float:
    model.eval()
    total, count = 0.0, 0
    with torch.inference_mode():
        for batch in _loader(values, cfg, shuffle=False):
            logits = _forward(model, batch, device).float()
            labels = batch["labels"].to(device)
            if cfg.task == "reviewguard":
                loss = F.cross_entropy(logits, labels, reduction="sum")
                count += len(labels)
            else:
                loss = F.binary_cross_entropy_with_logits(logits, labels, reduction="sum")
                count += labels.numel()
            total += float(loss.item())
    if not math.isfinite(total):
        raise FloatingPointError("Stopping loss is nonfinite; this fit cannot select a checkpoint.")
    return total / count


def _normalizer(batch: dict[str, Tensor], criterion: nn.Module) -> float:
    labels = batch["labels"]
    if isinstance(criterion, ImbalanceLoss) and criterion.loss_id in {"L1", "L4"}:
        return float(criterion.weights.detach().cpu()[labels].sum().item())
    return float(len(labels))


def _train_epoch(
    model: nn.Module, loader: DataLoader[dict[str, Tensor]], criterion: nn.Module,
    optimizer: torch.optim.Optimizer, scheduler: torch.optim.lr_scheduler.LambdaLR,
    scaler: Any, cfg: NeuralTrainConfig, device: torch.device,
) -> tuple[float, int]:
    model.train()
    total_loss, total_weight, steps = 0.0, 0.0, 0
    batches = iter(loader)
    while True:
        group: list[dict[str, Tensor]] = []
        for _ in range(cfg.gradient_accumulation_steps):
            try:
                group.append(next(batches))
            except StopIteration:
                break
        if not group:
            break
        denominator = sum(_normalizer(batch, criterion) for batch in group)
        optimizer.zero_grad(set_to_none=True)
        for batch in group:
            weight = _normalizer(batch, criterion)
            precision = torch.autocast("cuda", dtype=torch.float16) if device.type == "cuda" else nullcontext()
            with precision:
                logits = _forward(model, batch, device)
                labels = batch["labels"].to(device)
                loss = criterion(logits, labels)
            if not torch.isfinite(loss):
                raise FloatingPointError("Training loss is nonfinite.")
            scaler.scale(loss * (weight / denominator)).backward()
            total_loss += float(loss.detach().item()) * weight
            total_weight += weight
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        previous_scale = scaler.get_scale()
        scaler.step(optimizer)
        scaler.update()
        # An overflow skips the AdamW update, so it must also skip the schedule.
        if scaler.get_scale() >= previous_scale:
            scheduler.step()
            steps += 1
    return total_loss / total_weight, steps


def _identity(cfg: NeuralTrainConfig, partitions: Sequence[Sequence[NeuralExample]]) -> str:
    metadata = {
        "learning_rate": cfg.learning_rate, "seed": cfg.seed, "max_epochs": cfg.max_epochs,
        "batch_size": cfg.batch_size, "gradient_accumulation_steps": cfg.gradient_accumulation_steps,
        "loss_id": cfg.loss_id, "task": cfg.task, "grouped": cfg.grouped,
        "pad_token_id": cfg.pad_token_id, "device": cfg.device,
        "model_identity": cfg.model_identity,
    }
    digest = sha256(json.dumps(metadata, sort_keys=True).encode())
    for index, partition in enumerate(partitions):
        digest.update(f"partition:{index}:size:{len(partition)}".encode())
        for item in partition:
            fields: list[Any] = [
                item.row_id, item.input_ids, item.special_tokens_mask, item.product_group,
                item.category_id, item.copy_containment,
            ]
            if index < 2:
                fields.append(item.label)
            digest.update(json.dumps(fields, ensure_ascii=True, separators=(",", ":")).encode())
            if item.description_embeddings is not None:
                cache = np.asarray(item.description_embeddings, dtype=np.float32)
                digest.update(str(cache.shape).encode())
                digest.update(cache.tobytes())
    return digest.hexdigest()


def _rng_state(generator: torch.Generator) -> dict[str, Any]:
    numpy_state = np.random.get_state()
    assert isinstance(numpy_state, tuple)
    return {
        "python": random.getstate(),
        "numpy": [numpy_state[0], numpy_state[1].tolist(), *numpy_state[2:]],
        "torch": torch.get_rng_state(), "loader": generator.get_state(),
        "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
    }


def _restore_rng(state: dict[str, Any], generator: torch.Generator) -> None:
    random.setstate(state["python"])
    numpy_state = state["numpy"]
    np.random.set_state((
        numpy_state[0], np.asarray(numpy_state[1], dtype=np.uint32), *numpy_state[2:],
    ))
    torch.set_rng_state(state["torch"])
    generator.set_state(state["loader"])
    if state["cuda"]:
        torch.cuda.set_rng_state_all(state["cuda"])


def _save_weights(model: nn.Module, path: Path) -> None:
    state = {name: value.detach().cpu().contiguous() for name, value in model.state_dict().items()}
    temporary = path.with_suffix(".tmp")
    save_file(state, str(temporary))
    temporary.replace(path)


def _save_checkpoint(
    model: nn.Module, optimizer: torch.optim.Optimizer, scheduler: torch.optim.lr_scheduler.LambdaLR,
    scaler: Any, generator: torch.Generator, directory: Path, epoch: int, identity: str,
    best_epoch: int, best_nll: float, stale_epochs: int, history: Sequence[EpochResult],
) -> None:
    _save_weights(model, directory / f"epoch-{epoch:02d}.safetensors")
    trainer = {
        "identity": identity, "epoch": epoch, "best_epoch": best_epoch, "best_nll": best_nll,
        "stale_epochs": stale_epochs, "history": [asdict(item) for item in history],
        "optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(),
        "scaler": scaler.state_dict(), "rng": _rng_state(generator),
    }
    temporary = directory / "trainer.tmp"
    torch.save(trainer, temporary)
    temporary.replace(directory / f"trainer-{epoch:02d}.pt")
    pointer = directory / "latest.tmp"
    pointer.write_text(json.dumps({"epoch": epoch}), encoding="utf-8")
    pointer.replace(directory / "latest.json")


def _prune_checkpoints(directory: Path, epoch: int, best_epoch: int) -> None:
    """Remove only superseded trainer files after the latest pointer commits."""
    for previous in range(1, epoch):
        (directory / f"trainer-{previous:02d}.pt").unlink(missing_ok=True)
        if previous != best_epoch:
            (directory / f"epoch-{previous:02d}.safetensors").unlink(missing_ok=True)


def train_fold(
    cfg: NeuralTrainConfig, fit: Sequence[NeuralExample], stop: Sequence[NeuralExample],
    score: Sequence[NeuralExample],
) -> FoldResult:
    """Fit one supplied partition, restore best stop-NLL weights, then score.

    ``stop_after_epoch`` simulates a session interruption without changing the
    full learning-rate schedule. Resume reads only this trainer's private
    tensor/primitive checkpoint using ``weights_only=True``. Model weights
    are always stored and restored through safetensors.
    """
    started = perf_counter()
    device = _validate_config(cfg)
    _validate_partitions(cfg, fit, stop, score)
    _seed(cfg.seed)
    model = cfg.model_factory().to(device)
    criterion: nn.Module = (
        make_loss(cfg.loss_id, [sum(item.label == label for item in fit) for label in range(4)]).to(device)
        if cfg.task == "reviewguard" else nn.BCEWithLogitsLoss()
    )
    optimizer = torch.optim.AdamW(
        adamw_parameter_groups(model), lr=cfg.learning_rate, betas=(0.9, 0.999), eps=1e-8,
    )
    batches_per_epoch = math.ceil(len(fit) / cfg.batch_size)
    steps_per_epoch = math.ceil(batches_per_epoch / cfg.gradient_accumulation_steps)
    total_steps = steps_per_epoch * cfg.max_epochs
    warmup_steps = 0.1 * total_steps

    def schedule(step: int) -> float:
        if step < warmup_steps:
            return step / warmup_steps
        return max(0.0, (total_steps - step) / (total_steps - warmup_steps))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, schedule)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    generator = torch.Generator().manual_seed(cfg.seed)
    loader = _loader(fit, cfg, shuffle=True, generator=generator)
    directory = Path(cfg.checkpoint_dir)
    directory.mkdir(parents=True, exist_ok=True)
    identity = _identity(cfg, (fit, stop, score))
    last_epoch, best_epoch, stale_epochs = 0, 0, 0
    best_nll = float("inf")
    history: list[EpochResult] = []
    pointer = directory / "latest.json"
    if pointer.exists():
        if not cfg.resume:
            raise FileExistsError("Checkpoint directory already contains a run; choose a new directory.")
        last_epoch = json.loads(pointer.read_text(encoding="utf-8"))["epoch"]
        if type(last_epoch) is not int or not 1 <= last_epoch <= cfg.max_epochs:
            raise ValueError("Invalid private checkpoint epoch.")
        trainer = torch.load(directory / f"trainer-{last_epoch:02d}.pt", map_location="cpu", weights_only=True)
        if trainer["identity"] != identity:
            raise ValueError("Resume config or private partitions differ from the checkpoint.")
        model.load_state_dict(load_file(str(directory / f"epoch-{last_epoch:02d}.safetensors"), device=str(device)))
        optimizer.load_state_dict(trainer["optimizer"])
        scheduler.load_state_dict(trainer["scheduler"])
        scaler.load_state_dict(trainer["scaler"])
        best_epoch, best_nll, stale_epochs = trainer["best_epoch"], trainer["best_nll"], trainer["stale_epochs"]
        history = [EpochResult(**item) for item in trainer["history"]]
        _restore_rng(trainer["rng"], generator)
    limit = cfg.stop_after_epoch if cfg.stop_after_epoch is not None else cfg.max_epochs
    for epoch in range(last_epoch + 1, limit + 1):
        if stale_epochs >= 2:
            break
        _synchronize(device)
        epoch_start = perf_counter()
        train_loss, optimizer_steps = _train_epoch(model, loader, criterion, optimizer, scheduler, scaler, cfg, device)
        _synchronize(device)
        train_seconds = perf_counter() - epoch_start
        stop_start = perf_counter()
        stop_nll = _evaluate(model, stop, cfg, device)
        _synchronize(device)
        stop_seconds = perf_counter() - stop_start
        history.append(EpochResult(epoch, train_loss, stop_nll, optimizer_steps, train_seconds, stop_seconds))
        if stop_nll < best_nll:
            best_nll, best_epoch, stale_epochs = stop_nll, epoch, 0
            _save_weights(model, directory / "best.safetensors")
        else:
            stale_epochs += 1
        _save_checkpoint(
            model, optimizer, scheduler, scaler, generator, directory, epoch, identity,
            best_epoch, best_nll, stale_epochs, history,
        )
        if cfg.checkpoint_retention == "latest_best":
            _prune_checkpoints(directory, epoch, best_epoch)
    # Select from the epoch referenced by the completed trainer transaction.
    # A crash before latest.json was replaced cannot promote a newer best file.
    model.load_state_dict(load_file(str(directory / f"epoch-{best_epoch:02d}.safetensors"), device=str(device)))
    _save_weights(model, directory / "best.safetensors")
    model.eval()
    output: list[NDArray[np.float32]] = []
    # Scoring labels are deliberately erased before collation or inference.
    score_inputs = [NeuralExample(
        item.row_id, item.input_ids, item.special_tokens_mask, None, item.product_group,
        item.description_embeddings, item.category_id, item.copy_containment,
    ) for item in score]
    with torch.inference_mode():
        for batch in _loader(score_inputs, cfg, shuffle=False):
            output.append(_forward(model, batch, device).float().cpu().numpy())
    logits = np.concatenate(output) if output else np.empty((0, 4 if cfg.task == "reviewguard" else 30), np.float32)
    return FoldResult(
        tuple(item.row_id for item in score), logits, best_epoch, best_nll, len(history),
        tuple(history), directory, perf_counter() - started, str(device),
    )
