"""E01: full-Train refit of the frozen ReviewGuard Test registry (ML_SPEC §7.3, §10.1).

Refits all seven registered classical models (M0, M1, M1w, M2, M2w, M3, M1c) and
eight neural models (M4 × 3 seeds, M5 × 3 seeds, M4-V seed 42, M4-B seed 42) on
the full ``P_bench`` Train split (14,284 rows) using frozen G2 ``final_epochs``
with no early stopping and no Dev/Test access. Also verifies the three kept N09
R1 checkpoints by SHA-256 without inspecting Dev predictions.
"""

import importlib.metadata
import json
import math
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, replace
from decimal import ROUND_HALF_UP, Decimal
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
from typing import Any, Literal, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray
from safetensors.torch import load_file
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]
from torch import nn

from reviewtrust.data.annotation_io import git_gate
from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.storage import json_bytes
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.classical import CLASSICAL_MODELS, make_classical
from reviewtrust.models.classical_registry import (
    export_classical,
    load_classical,
    verify_classical_manifest,
    verify_classical_parity,
)
from reviewtrust.models.losses import make_loss
from reviewtrust.models.neural import M4Model, M5Model
from reviewtrust.text.segment import sha256_file
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.context_cv import _fold_vocabulary
from reviewtrust.training.description_cache import CACHE_MANIFEST
from reviewtrust.training.group_cv import _verified_summary
from reviewtrust.training.neural import (
    NeuralExample,
    NeuralTrainConfig,
    _loader,
    _restore_rng,
    _rng_state,
    _save_weights,
    _seed,
    _synchronize,
    _train_epoch,
    _validate_example,
    adamw_parameter_groups,
)
from reviewtrust.training.neural_runner import _description_cache, _require_cuda, _review_examples
from reviewtrust.training.registry import RunRecord, append_run, code_identity, write_matching
from reviewtrust.training.screen import _read_verified, _recover_result, _write_result
from reviewtrust.training.threading import configure_threadpools

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_CONFIG_FIELDS = {
    "version",
    "task",
    "loss_id",
    "batch_size",
    "gradient_accumulation_steps",
    "device",
    "local_files_only",
    "parity_sample_rows",
    "backbones_config",
    "backbones_config_sha256",
    "segmenter_config",
    "segmenter_config_sha256",
    "d05_cache_sha256",
    "classical_reference",
    "classical_reference_sha256",
    "n03_reference_dir",
    "n03_reference_summary_sha256",
    "rq1_reference",
    "rq1_reference_sha256",
    "description_cache_dir",
    "description_cache_summary_sha256",
    "r1_reference",
    "r1_reference_sha256",
    "r1_artifacts_dir",
    "classical",
    "neural",
}
_NEURAL_KEYS = {"M4", "M5", "M4-V", "M4-B"}
_NEURAL_SPEC_FIELDS = {"backbone", "architecture", "learning_rate", "final_epochs", "seeds", "role"}


@dataclass(frozen=True)
class FullTrainConfig:
    """Fixed-epoch full-Train neural recipe with resumable private checkpoints."""

    model_factory: Callable[[], nn.Module]
    checkpoint_dir: Path
    learning_rate: float
    pad_token_id: int
    model_identity: str
    epochs: int
    seed: int = 42
    batch_size: int = 16
    gradient_accumulation_steps: int = 1
    loss_id: str = "L0"
    device: str = "cpu"
    resume: bool = True
    stop_after_epoch: int | None = None


@dataclass(frozen=True)
class RefitEpochResult:
    """Aggregate epoch summary for a fixed-epoch full-Train refit."""

    epoch: int
    train_loss: float
    optimizer_steps: int
    train_seconds: float
    lr_end: float


@dataclass(frozen=True)
class FullTrainResult:
    """Completed full-Train checkpoint metadata; weights remain private."""

    completed: bool
    epochs_run: int
    target_epochs: int
    total_optimizer_steps: int
    history: tuple[RefitEpochResult, ...]
    checkpoint_dir: Path
    final_checkpoint_path: Path | None
    final_checkpoint_sha256: str | None
    tensor_count: int | None
    parameter_count: int
    runtime_seconds: float
    device: str


def _repo_root(config_path: Path) -> Path:
    resolved = config_path.resolve()
    for parent in resolved.parents:
        if (parent / "configs").is_dir() and (parent / "reproducibility").is_dir():
            return parent
    return Path(__file__).resolve().parents[3]


def _resolve(root: Path, reference: str) -> Path:
    path = Path(reference)
    return path if path.is_absolute() else (root / path).resolve()


def compute_final_epochs(best_epochs: Sequence[int], *, expected_count: int) -> int:
    """Compute ML_SPEC §7.3 step 5 ``final_epochs``: median rounded half-up in [1, 10]."""
    if len(best_epochs) != expected_count or expected_count < 1:
        raise ValueError(f"Expected exactly {expected_count} fold best_epoch values.")
    if any(type(value) is not int or not 1 <= value <= 10 for value in best_epochs):
        raise ValueError("Every fold best_epoch must be an integer in [1, 10].")
    rounded = int(Decimal(str(median(best_epochs))).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return min(10, max(1, rounded))


def load_refit_config(path: Path) -> dict[str, Any]:
    """Validate the frozen E01 full-Train refit configuration strictly."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _CONFIG_FIELDS:
        raise ValueError("Expected the complete refit_v1 YAML configuration.")
    if cfg["version"] != "refit_v1" or cfg["task"] != "E01" or cfg["loss_id"] != "L0":
        raise ValueError("E01 refit config differs from frozen G2 recipe.")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("local_files_only must be a boolean.")
    for name in ("batch_size", "gradient_accumulation_steps", "parity_sample_rows"):
        if type(cfg[name]) is not int or cfg[name] < 1:
            raise ValueError(f"{name} must be a positive integer.")
    if cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16:
        raise ValueError("E01 requires effective batch size 16 (ML_SPEC §7.1).")
    for name in (
        "device",
        "backbones_config",
        "segmenter_config",
        "classical_reference",
        "n03_reference_dir",
        "rq1_reference",
        "description_cache_dir",
        "r1_reference",
        "r1_artifacts_dir",
    ):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError(f"{name} must be a nonempty string.")
    for name in (
        "backbones_config_sha256",
        "segmenter_config_sha256",
        "d05_cache_sha256",
        "classical_reference_sha256",
        "n03_reference_summary_sha256",
        "rq1_reference_sha256",
        "description_cache_summary_sha256",
        "r1_reference_sha256",
    ):
        if not isinstance(cfg[name], str) or _DIGEST_RE.fullmatch(cfg[name]) is None:
            raise ValueError(f"{name} must be a 64-character lowercase SHA-256 hex digest.")
    classical = cfg["classical"]
    if not isinstance(classical, dict) or set(classical) != set(CLASSICAL_MODELS):
        raise ValueError("E01 classical registry must include all seven registered models.")
    for model_id, c_val in classical.items():
        if model_id in ("M0", "M3"):
            if c_val is not None:
                raise ValueError(f"{model_id} has no C hyperparameter.")
        elif type(c_val) not in (int, float) or float(c_val) not in (0.5, 1.0, 2.0):
            raise ValueError(f"{model_id} requires a registered C value.")
    neural = cfg["neural"]
    if not isinstance(neural, dict) or set(neural) != _NEURAL_KEYS:
        raise ValueError("E01 neural registry must include M4, M5, M4-V and M4-B.")
    for model_id, spec in neural.items():
        if not isinstance(spec, dict) or set(spec) != _NEURAL_SPEC_FIELDS:
            raise ValueError(f"Incomplete neural spec for {model_id}.")
        if spec["backbone"] not in ("phobert", "visobert", "bamibert"):
            raise ValueError(f"Unknown backbone for {model_id}.")
        if spec["architecture"] not in ("M4", "M5"):
            raise ValueError(f"Unknown architecture for {model_id}.")
        if type(spec["learning_rate"]) is not float or not math.isfinite(spec["learning_rate"]) or spec["learning_rate"] <= 0:
            raise ValueError(f"Invalid learning_rate for {model_id}.")
        if type(spec["final_epochs"]) is not int or not 1 <= spec["final_epochs"] <= 10:
            raise ValueError(f"Invalid final_epochs for {model_id}.")
        seeds = spec["seeds"]
        if (
            not isinstance(seeds, list)
            or not seeds
            or any(type(seed) is not int or not 0 <= seed < 2**32 for seed in seeds)
            or len(set(seeds)) != len(seeds)
        ):
            raise ValueError(f"Invalid seed list for {model_id}.")
        if not isinstance(spec["role"], str) or not spec["role"].strip():
            raise ValueError(f"Invalid role string for {model_id}.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("E01 corpus neural refit requires CUDA.")
    return cast(dict[str, Any], cfg)


def refit_plan(config_path: Path) -> dict[str, Any]:
    """Describe the E01 full-Train refit plan without loading data or weights."""
    cfg = load_refit_config(config_path)
    neural_jobs = [
        {
            "model_id": model_id,
            "backbone": spec["backbone"],
            "architecture": spec["architecture"],
            "learning_rate": spec["learning_rate"],
            "final_epochs": spec["final_epochs"],
            "seed": seed,
            "role": spec["role"],
        }
        for model_id in ("M4", "M5", "M4-V", "M4-B")
        for spec in (cfg["neural"][model_id],)
        for seed in spec["seeds"]
    ]
    return {
        "version": "refit_plan_v1",
        "task": "E01",
        "config_sha256": sha256_file(config_path),
        "gate_required": "design-freeze",
        "population": "ViSpamReviews P_bench Train (14,284 rows)",
        "classical_fits": len(cfg["classical"]),
        "classical_models": dict(cfg["classical"]),
        "neural_fits": len(neural_jobs),
        "neural_total_epochs": sum(job["final_epochs"] for job in neural_jobs),
        "neural_jobs": neural_jobs,
        "reused_r1_checkpoints": 3,
        "early_stopping": False,
        "held_out_used": False,
        "fits_started": 0,
    }


def _verify_safetensors_weights(path: Path, expected_keys: set[str]) -> tuple[str, int]:
    """Verify saved safetensors keys and ensure all floating tensors are finite fp32."""
    digest = sha256_file(path)
    loaded = load_file(str(path), device="cpu")
    if set(loaded) != expected_keys:
        raise ValueError("Saved safetensors checkpoint keys disagree with model state_dict.")
    for name, tensor in loaded.items():
        if tensor.is_floating_point():
            if tensor.dtype != torch.float32:
                raise ValueError(f"Expected float32 master weight for {name}, got {tensor.dtype}.")
            if not torch.isfinite(tensor).all():
                raise ValueError(f"Nonfinite weight detected in {name}.")
    return digest, len(loaded)


def _full_identity(cfg: FullTrainConfig, examples: Sequence[NeuralExample]) -> str:
    metadata = {
        "mode": "full_train_refit_v1",
        "learning_rate": cfg.learning_rate,
        "seed": cfg.seed,
        "epochs": cfg.epochs,
        "batch_size": cfg.batch_size,
        "gradient_accumulation_steps": cfg.gradient_accumulation_steps,
        "loss_id": cfg.loss_id,
        "pad_token_id": cfg.pad_token_id,
        "device": cfg.device,
        "model_identity": cfg.model_identity,
    }
    digest = sha256(json.dumps(metadata, sort_keys=True).encode("ascii"))
    digest.update(f"examples:{len(examples)}".encode("ascii"))
    for item in examples:
        fields = [
            item.row_id,
            item.input_ids,
            item.special_tokens_mask,
            item.label,
            item.product_group,
            item.category_id,
            item.copy_containment,
        ]
        digest.update(json.dumps(fields, ensure_ascii=True, separators=(",", ":")).encode("ascii"))
        if item.description_embeddings is not None:
            cache = np.asarray(item.description_embeddings, dtype=np.float32)
            digest.update(str(cache.shape).encode("ascii"))
            digest.update(cache.tobytes())
    return digest.hexdigest()


def _validate_full_examples(examples: Sequence[NeuralExample]) -> None:
    if not examples:
        raise ValueError("Full-Train refit requires at least one example.")
    seen: set[str] = set()
    has_desc: list[bool] = []
    for item in examples:
        _validate_example(item)
        if item.row_id in seen:
            raise ValueError("Duplicate row_id in full-Train examples.")
        seen.add(item.row_id)
        if type(item.label) is not int or item.label not in range(4):
            raise ValueError("Each full-Train ReviewGuard example needs an integer label in [0, 3].")
        has_desc.append(item.description_embeddings is not None)
    if any(has_desc) and not all(has_desc):
        raise ValueError("M5 full-Train population must provide description windows for every row.")


def train_full_train(cfg: FullTrainConfig, examples: Sequence[NeuralExample]) -> FullTrainResult:
    """Train one model for exactly ``cfg.epochs`` epochs on full Train, with zero early stopping.

    Reuses the frozen optimization primitives from ``reviewtrust.training.neural``
    (AdamW betas 0.9/0.999, eps 1e-8, weight decay 0.01 excluding bias/LayerNorm,
    linear schedule with 10% warmup over ``steps_per_epoch * cfg.epochs``, grad
    clip 1.0, fp16 autocast on CUDA with fp32 master weights, dynamic padding,
    and deterministic resumable epoch checkpoints).
    """
    started = perf_counter()
    if type(cfg.epochs) is not int or not 1 <= cfg.epochs <= 10:
        raise ValueError("Full-Train refit permits 1 to 10 epochs.")
    if (
        type(cfg.batch_size) is not int
        or type(cfg.gradient_accumulation_steps) is not int
        or cfg.batch_size < 1
        or cfg.gradient_accumulation_steps < 1
        or cfg.batch_size * cfg.gradient_accumulation_steps != 16
    ):
        raise ValueError("Effective batch size must be 16.")
    if not math.isfinite(cfg.learning_rate) or cfg.learning_rate <= 0:
        raise ValueError("Learning rate must be finite and positive.")
    if type(cfg.seed) is not int or not 0 <= cfg.seed < 2**32:
        raise ValueError("Seed must be an unsigned 32-bit integer.")
    if not isinstance(cfg.model_identity, str) or not cfg.model_identity.strip():
        raise ValueError("A nonempty model_identity is required for checkpoint binding.")
    if cfg.stop_after_epoch is not None and (
        type(cfg.stop_after_epoch) is not int or not 1 <= cfg.stop_after_epoch <= cfg.epochs
    ):
        raise ValueError("stop_after_epoch must be an integer in [1, cfg.epochs].")
    device = torch.device(cfg.device)
    if device.type not in ("cpu", "cuda"):
        raise ValueError("Supported devices are cpu and cuda.")
    if device.type == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested, but no CUDA device is available.")

    _validate_full_examples(examples)
    _seed(cfg.seed)
    model = cfg.model_factory().to(device)
    parameter_count = sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
    class_counts = [sum(item.label == label for item in examples) for label in range(4)]
    criterion: nn.Module = make_loss(cfg.loss_id, class_counts).to(device)
    optimizer = torch.optim.AdamW(
        adamw_parameter_groups(model),
        lr=cfg.learning_rate,
        betas=(0.9, 0.999),
        eps=1e-8,
    )
    batches_per_epoch = math.ceil(len(examples) / cfg.batch_size)
    steps_per_epoch = math.ceil(batches_per_epoch / cfg.gradient_accumulation_steps)
    total_steps = steps_per_epoch * cfg.epochs
    warmup_steps = 0.1 * total_steps

    def schedule(step: int) -> float:
        if step < warmup_steps:
            return step / warmup_steps
        return max(0.0, (total_steps - step) / (total_steps - warmup_steps))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, schedule)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    generator = torch.Generator().manual_seed(cfg.seed)

    helper_cfg = NeuralTrainConfig(
        model_factory=cfg.model_factory,
        checkpoint_dir=cfg.checkpoint_dir,
        learning_rate=cfg.learning_rate,
        pad_token_id=cfg.pad_token_id,
        model_identity=cfg.model_identity,
        seed=cfg.seed,
        max_epochs=cfg.epochs,
        batch_size=cfg.batch_size,
        gradient_accumulation_steps=cfg.gradient_accumulation_steps,
        loss_id=cfg.loss_id,
        device=cfg.device,
        resume=cfg.resume,
    )
    loader = _loader(examples, helper_cfg, shuffle=True, generator=generator)
    directory = Path(cfg.checkpoint_dir)
    directory.mkdir(parents=True, exist_ok=True)
    identity = _full_identity(cfg, examples)

    last_epoch = 0
    history: list[RefitEpochResult] = []
    pointer = directory / "latest.json"
    if pointer.exists():
        if not cfg.resume:
            raise FileExistsError("Checkpoint directory already contains a run; choose a new directory.")
        last_epoch = json.loads(pointer.read_text(encoding="utf-8"))["epoch"]
        if type(last_epoch) is not int or not 1 <= last_epoch <= cfg.epochs:
            raise ValueError("Invalid private checkpoint epoch.")
        trainer = torch.load(directory / f"trainer-{last_epoch:02d}.pt", map_location="cpu", weights_only=True)
        if trainer["identity"] != identity:
            raise ValueError("Resume config or private examples differ from the checkpoint.")
        model.load_state_dict(
            load_file(str(directory / f"epoch-{last_epoch:02d}.safetensors"), device=str(device))
        )
        optimizer.load_state_dict(trainer["optimizer"])
        scheduler.load_state_dict(trainer["scheduler"])
        scaler.load_state_dict(trainer["scaler"])
        history = [RefitEpochResult(**item) for item in trainer["history"]]
        _restore_rng(trainer["rng"], generator)

    limit = cfg.stop_after_epoch if cfg.stop_after_epoch is not None else cfg.epochs
    for epoch in range(last_epoch + 1, limit + 1):
        _synchronize(device)
        epoch_start = perf_counter()
        train_loss, optimizer_steps = _train_epoch(
            model, loader, criterion, optimizer, scheduler, scaler, helper_cfg, device
        )
        _synchronize(device)
        train_seconds = perf_counter() - epoch_start
        lr_end = float(optimizer.param_groups[0]["lr"])
        history.append(RefitEpochResult(epoch, train_loss, optimizer_steps, train_seconds, lr_end))
        _save_weights(model, directory / f"epoch-{epoch:02d}.safetensors")
        trainer_state = {
            "identity": identity,
            "epoch": epoch,
            "history": [asdict(item) for item in history],
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
            "scaler": scaler.state_dict(),
            "rng": _rng_state(generator),
        }
        tmp_trainer = directory / "trainer.tmp"
        torch.save(trainer_state, tmp_trainer)
        tmp_trainer.replace(directory / f"trainer-{epoch:02d}.pt")
        tmp_pointer = directory / "latest.tmp"
        tmp_pointer.write_text(json.dumps({"epoch": epoch}), encoding="utf-8")
        tmp_pointer.replace(pointer)
        # Keep only the latest epoch checkpoint during intermediate epochs.
        for previous in range(1, epoch):
            (directory / f"trainer-{previous:02d}.pt").unlink(missing_ok=True)
            (directory / f"epoch-{previous:02d}.safetensors").unlink(missing_ok=True)

    completed = len(history) == cfg.epochs
    final_path: Path | None = None
    final_sha: str | None = None
    tensor_count: int | None = None
    if completed:
        final_path = directory / "final.safetensors"
        model.load_state_dict(
            load_file(str(directory / f"epoch-{cfg.epochs:02d}.safetensors"), device="cpu")
        )
        _save_weights(model, final_path)
        expected_keys = set(model.state_dict().keys())
        final_sha, tensor_count = _verify_safetensors_weights(final_path, expected_keys)
    return FullTrainResult(
        completed=completed,
        epochs_run=len(history),
        target_epochs=cfg.epochs,
        total_optimizer_steps=sum(item.optimizer_steps for item in history),
        history=tuple(history),
        checkpoint_dir=directory,
        final_checkpoint_path=final_path,
        final_checkpoint_sha256=final_sha,
        tensor_count=tensor_count,
        parameter_count=parameter_count,
        runtime_seconds=perf_counter() - started,
        device=str(device),
    )


def _prune_transient_refit_checkpoints(directory: Path, expected_final_sha: str) -> None:
    """Remove trainer/epoch files only after verifying immutable ``final.safetensors``."""
    final_path = directory / "final.safetensors"
    if not final_path.is_file() or sha256_file(final_path) != expected_final_sha:
        raise ValueError("Cannot prune transient checkpoints: final.safetensors verification failed.")
    for pattern in ("trainer-*.pt", "epoch-*.safetensors"):
        for path in directory.glob(pattern):
            path.unlink(missing_ok=True)
    (directory / "latest.json").unlink(missing_ok=True)


def verify_frozen_references(root: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Verify all frozen G2 reference artifacts and recompute ``final_epochs`` before fitting."""
    backbones_path = _resolve(root, cfg["backbones_config"])
    segmenter_path = _resolve(root, cfg["segmenter_config"])
    if sha256_file(backbones_path) != cfg["backbones_config_sha256"]:
        raise ValueError("Frozen backbones.yaml differs from its pinned SHA-256.")
    if sha256_file(segmenter_path) != cfg["segmenter_config_sha256"]:
        raise ValueError("Frozen segmenter.yaml differs from its pinned SHA-256.")

    classical_path = _resolve(root, cfg["classical_reference"])
    if sha256_file(classical_path) != cfg["classical_reference_sha256"]:
        raise ValueError("Frozen classical_cv.json differs from its pinned SHA-256.")
    classical_doc = json.loads(classical_path.read_text(encoding="utf-8"))
    selected_c = classical_doc["selected_C"]
    expected_classical = {
        "M0": None,
        "M1": float(selected_c["M1"]),
        "M1w": float(selected_c["M1w"]),
        "M2": float(selected_c["M2"]),
        "M2w": float(selected_c["M2w"]),
        "M3": None,
        "M1c": float(selected_c["M1"]),
    }
    if {k: (None if v is None else float(v)) for k, v in cfg["classical"].items()} != expected_classical:
        raise ValueError("Configured classical C values disagree with frozen classical_cv.json.")

    n03 = _verified_summary(_resolve(root, cfg["n03_reference_dir"]), cfg["n03_reference_summary_sha256"], "N03")
    if n03.get("status") != "complete" or n03.get("B_star") != "phobert":
        raise ValueError("N03 summary does not select frozen B* = phobert.")
    m4_epochs_raw = [
        int(fold["best_epoch"])
        for seed in ("13", "42", "2026")
        for fold in n03["finalist_seeds"][seed]["folds"]
    ]
    m4_fe = compute_final_epochs(m4_epochs_raw, expected_count=9)

    def _screen_best_epochs(backbone: str, rate: float) -> list[int]:
        screen_entry = n03["screen"][backbone]
        if float(screen_entry["selected_learning_rate"]) != rate:
            raise ValueError(f"Selected learning rate mismatch for {backbone} in N03.")
        for candidate in screen_entry["candidates"]:
            if float(candidate["learning_rate"]) == rate:
                return [int(fold["best_epoch"]) for fold in candidate["folds"]]
        raise ValueError(f"Could not locate selected learning rate {rate} for {backbone} in N03.")

    m4v_epochs_raw = _screen_best_epochs("visobert", cfg["neural"]["M4-V"]["learning_rate"])
    m4v_fe = compute_final_epochs(m4v_epochs_raw, expected_count=3)
    m4b_epochs_raw = _screen_best_epochs("bamibert", cfg["neural"]["M4-B"]["learning_rate"])
    m4b_fe = compute_final_epochs(m4b_epochs_raw, expected_count=3)

    rq1_path = _resolve(root, cfg["rq1_reference"])
    if sha256_file(rq1_path) != cfg["rq1_reference_sha256"]:
        raise ValueError("Frozen rq1_cv.json differs from its pinned SHA-256.")
    rq1_doc = json.loads(rq1_path.read_text(encoding="utf-8"))
    if float(rq1_doc["selected_learning_rate"]) != cfg["neural"]["M5"]["learning_rate"]:
        raise ValueError("Configured M5 learning_rate disagrees with frozen rq1_cv.json.")
    m5_epochs_raw = [
        int(epoch)
        for seed in ("13", "42", "2026")
        for epoch in rq1_doc["cv3_row"][seed]["best_epochs"]
    ]
    m5_fe = compute_final_epochs(m5_epochs_raw, expected_count=9)
    if int(rq1_doc["final_epochs_M5"]) != m5_fe:
        raise ValueError("Recomputed M5 final_epochs disagrees with frozen rq1_cv.json.")

    recomputed = {"M4": m4_fe, "M5": m5_fe, "M4-V": m4v_fe, "M4-B": m4b_fe}
    for model_id, value in recomputed.items():
        if cfg["neural"][model_id]["final_epochs"] != value:
            raise ValueError(f"Configured final_epochs for {model_id} differs from ML_SPEC §7.3 recomputation.")

    n06_dir = _resolve(root, cfg["description_cache_dir"])
    n06 = _verified_summary(n06_dir, cfg["description_cache_summary_sha256"], "N06")
    if n06.get("status") != "complete" or n06.get("m4_e_required") is not False:
        raise ValueError("N06 description cache summary is incomplete or requires M4_E.")
    n06_manifest = n06_dir / CACHE_MANIFEST
    if not n06_manifest.is_file() or sha256_file(n06_manifest) != n06["cache_manifest_sha256"]:
        raise ValueError("N06 description cache manifest differs from its verified summary.")

    r1_path = _resolve(root, cfg["r1_reference"])
    if sha256_file(r1_path) != cfg["r1_reference_sha256"]:
        raise ValueError("Frozen r1_dev.json differs from its pinned SHA-256.")
    r1_doc = json.loads(r1_path.read_text(encoding="utf-8"))
    r1_dir = _resolve(root, cfg["r1_artifacts_dir"])
    r1_verified: dict[str, dict[str, Any]] = {}
    for run_id, expected_sha in sorted(r1_doc["kept_checkpoints_sha256"].items()):
        ckpt = r1_dir / "jobs" / run_id / "checkpoints" / "best.safetensors"
        if not ckpt.is_file():
            raise FileNotFoundError(f"Missing kept N09 R1 checkpoint: {run_id}.")
        actual_sha = sha256_file(ckpt)
        if actual_sha != expected_sha:
            raise ValueError(f"Kept N09 R1 checkpoint SHA-256 mismatch for {run_id}.")
        r1_verified[run_id] = {
            "relative_path": f"{cfg['r1_artifacts_dir']}/jobs/{run_id}/checkpoints/best.safetensors",
            "sha256": actual_sha,
            "verified": True,
            "best_epoch": int(r1_doc["seeds"][run_id.rsplit("seed", 1)[1]]["best_epoch"]),
        }

    return {
        "best_classical": classical_doc["best_classical"],
        "final_epochs_derivation": {
            "M4": {"fold_best_epochs": m4_epochs_raw, "count": 9, "final_epochs": m4_fe, "source": "N03 cv3_row"},
            "M5": {"fold_best_epochs": m5_epochs_raw, "count": 9, "final_epochs": m5_fe, "source": "N07 cv3_row"},
            "M4-V": {"fold_best_epochs": m4v_epochs_raw, "count": 3, "final_epochs": m4v_fe, "source": "N03 seed 42"},
            "M4-B": {"fold_best_epochs": m4b_epochs_raw, "count": 3, "final_epochs": m4b_fe, "source": "N03 seed 42"},
        },
        "n06_summary": n06,
        "r1_checkpoints": r1_verified,
    }


def build_public_e01_summary(summary: dict[str, Any]) -> dict[str, Any]:
    """Extract a safe, aggregate-only public JSON document for ``reproducibility/metrics/``."""
    return {
        "version": "e01_refit_evidence_v1",
        "task": "E01",
        "scope": (
            "Full-Train P_bench (14,284 rows) refit metadata, training losses, runtimes and "
            "artifact SHA-256 fingerprints only. No raw rows, row IDs, predictions, logits or weights."
        ),
        "gate": "design-freeze",
        "train_rows": summary["train_rows"],
        "train_class_counts": summary["train_class_counts"],
        "fold_epoch_steps_note": summary["fold_epoch_steps_note"],
        "loss_id": summary["loss_id"],
        "effective_batch_size": summary["effective_batch_size"],
        "early_stopping": False,
        "held_out_used": False,
        "final_epochs_derivation": summary["final_epochs_derivation"],
        "best_classical_from_cv": summary["best_classical_from_cv"],
        "m5_category_vocabulary": summary["m5_category_vocabulary"],
        "classical": summary["classical"],
        "neural": summary["neural"],
        "reused_r1_from_n09": summary["reused_r1_from_n09"],
        "totals": summary["totals"],
        "execution": summary["execution"],
        "private_outputs": {
            "directory": "artifacts/e01 (ignored)",
            "summary_sha256": summary["summary_sha256"],
            "identity_sha256": summary["identity_sha256"],
            "config_sha256": summary["config_sha256"],
        },
        "reference_hashes": summary["reference_hashes"],
    }


def run_refit(
    config_path: Path,
    data_dir: Path,
    output_dir: Path,
    *,
    part: Literal["all", "classical", "neural"] = "all",
    repo_root: Path | None = None,
    has_gate: Callable[[str], bool] | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Execute or resume E01 full-Train refits for classical and/or neural models."""
    if part not in ("all", "classical", "neural"):
        raise ValueError("part must be one of all, classical, neural.")
    root = (repo_root or _repo_root(config_path)).resolve()
    gate = (lambda tag: git_gate(root, tag)) if has_gate is None else has_gate
    if gate("design-freeze") is not True:
        raise SchemaError("E01 full-Train refit requires the design-freeze gate.")

    cfg = load_refit_config(config_path)
    refs = verify_frozen_references(root, cfg)

    output = output_dir.resolve()
    if output.is_symlink() or (
        output.exists()
        and (not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file()))
    ):
        raise ValueError("E01 output requires a new directory or an existing E01 identity.")

    need_neural = part in ("all", "neural")
    device = _require_cuda(cfg["device"]) if need_neural else torch.device("cpu")

    data_resolved = data_dir.resolve()
    d05_cache = data_resolved / "interim/segmented_v2.parquet"
    if not d05_cache.is_file() or sha256_file(d05_cache) != cfg["d05_cache_sha256"]:
        raise ValueError("Frozen D05 cache differs from its pinned SHA-256.")

    backbones_path = _resolve(root, cfg["backbones_config"])
    segmenter_path = _resolve(root, cfg["segmenter_config"])
    specs = load_backbone_specs(backbones_path)
    frame = prepared_train(data_resolved, config_path=segmenter_path)
    if len(frame) != 14284:
        raise ValueError("Expected 14,284 official ViSpamReviews Train rows.")
    if refs["n06_summary"]["train_rows"] != len(frame):
        raise ValueError("N06 description cache row count disagrees with Train.")

    all_ids = frame["row_id"].tolist()
    labels_np = frame["label"].to_numpy(dtype=np.int64)
    class_counts = {str(k): int(np.sum(labels_np == k)) for k in range(4)}
    category_of = dict(zip(all_ids, frame["product_category"], strict=True))
    m5_vocab = _fold_vocabulary(all_ids, category_of)

    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "torch",
            "transformers",
            "tokenizers",
            "sentencepiece",
            "numpy",
            "pandas",
            "scikit-learn",
            "scipy",
            "lightgbm",
            "threadpoolctl",
            "safetensors",
            "huggingface_hub",
            "pyarrow",
        )
    }
    dataset_hashes = {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}}
    train_sha = FILES["full_meta_data.zip:full_meta_data/preprocessed/train.csv"]
    reference_hashes = {
        "backbones_config": cfg["backbones_config_sha256"],
        "segmenter_config": cfg["segmenter_config_sha256"],
        "d05_cache": cfg["d05_cache_sha256"],
        "classical_cv": cfg["classical_reference_sha256"],
        "n03_summary": cfg["n03_reference_summary_sha256"],
        "rq1_cv": cfg["rq1_reference_sha256"],
        "n06_summary": cfg["description_cache_summary_sha256"],
        "n06_manifest": refs["n06_summary"]["cache_manifest_sha256"],
        "r1_dev": cfg["r1_reference_sha256"],
    }
    identity: dict[str, Any] = {
        "version": "e01_identity_v1",
        "config": cfg,
        "config_sha256": sha256_file(config_path),
        "backbones": {name: asdict(spec) for name, spec in specs.items()},
        "reference_hashes": reference_hashes,
        "dataset_hashes": dataset_hashes,
        "train_rows": len(frame),
        "train_class_counts": class_counts,
        "m5_category_vocabulary": m5_vocab,
        "versions": versions,
    }
    identity_sha = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config_path.read_bytes())

    vocab_doc = {"version": "m5_category_vocab_v1", "unknown_index": 0, "categories": m5_vocab}
    vocab_bytes = json_bytes(vocab_doc)
    vocab_sha = sha256(vocab_bytes).hexdigest()
    write_matching(output / "m5_category_vocabulary.json", vocab_bytes)

    classical_results: dict[str, dict[str, Any]] = {}
    if part in ("all", "classical"):
        configure_threadpools()
        parity_sample = frame.iloc[: cfg["parity_sample_rows"]]
        with threadpool_limits(limits=2):
            for model_id in CLASSICAL_MODELS:
                c_val = cfg["classical"][model_id]
                c_float = None if c_val is None else float(c_val)
                run_id = f"E01.{model_id}.full_train.seed42"
                job_dir = output / "classical" / model_id
                result_path = output / "classical_results" / f"{model_id}.json"
                _recover_result(result_path)
                if result_path.exists():
                    saved = _read_verified(result_path)
                    manifest_hashes = verify_classical_manifest(job_dir, expected_model_id=model_id)
                    if manifest_hashes != saved["files_sha256"]:
                        raise ValueError(f"Stored classical artifact for {model_id} differs from its result.")
                    if sha256_file(job_dir / "manifest.json") != saved["manifest_sha256"]:
                        raise ValueError(f"Stored manifest SHA-256 mismatch for {model_id}.")
                else:
                    started = perf_counter()
                    pipeline = make_classical(model_id, c_float)
                    pipeline.fit(frame, labels_np)
                    fit_seconds = perf_counter() - started
                    metadata = {
                        "task": "E01",
                        "run_id": run_id,
                        "seed": 42,
                        "train_rows": len(frame),
                        "identity_sha256": identity_sha,
                        "classical_cv_sha256": cfg["classical_reference_sha256"],
                        "test_evaluated": False,
                        **code_identity(),
                    }
                    files_sha = export_classical(model_id, pipeline, job_dir, metadata)
                    reloaded = load_classical(job_dir, expected_model_id=model_id)
                    max_abs_err = verify_classical_parity(model_id, pipeline, reloaded, parity_sample)
                    saved = {
                        "run_id": run_id,
                        "model_id": model_id,
                        "C": c_float,
                        "seed": 42,
                        "train_rows": len(frame),
                        "supports_proba": reloaded.supports_proba,
                        "fit_seconds": fit_seconds,
                        "parity_sample_rows": len(parity_sample),
                        "parity_max_abs_error": max_abs_err,
                        "artifact_relative_dir": f"classical/{model_id}",
                        "manifest_sha256": sha256_file(job_dir / "manifest.json"),
                        "files_sha256": files_sha,
                        "card_summary": {
                            k: reloaded.card[k]
                            for k in ("word_vocab_size", "char_vocab_size", "category_count", "num_trees", "num_features")
                            if k in reloaded.card
                        },
                        "code_identity": code_identity(),
                    }
                    _write_result(result_path, saved)
                classical_results[model_id] = saved
                append_run(
                    RunRecord(
                        run_id=run_id,
                        model_id=model_id,
                        manifest="vispam:train_full",
                        manifest_sha256=train_sha,
                        fold=None,
                        seed=42,
                        dataset_hashes=dataset_hashes,
                        config={"C": c_float, "identity_sha256": identity_sha, "task": "E01"},
                        metrics={
                            "fit_seconds": saved["fit_seconds"],
                            "parity_max_abs_error": saved["parity_max_abs_error"],
                            "manifest_sha256": saved["manifest_sha256"],
                            "held_out_used": False,
                        },
                        runtime_seconds=saved["fit_seconds"],
                        device="cpu",
                        library_versions=versions,
                        **saved["code_identity"],
                    ),
                    output / "runs.json",
                )
                if progress is not None:
                    progress({"stage": "classical", "run_id": run_id, "status": "verified", "fit_seconds": saved["fit_seconds"]})

    neural_results: dict[str, dict[str, Any]] = {}
    gpu_name: str | None = None
    if need_neural:
        gpu_name = torch.cuda.get_device_name(device)
        encoded_cache: dict[str, tuple[TokenizerAdapter, dict[str, NeuralExample], dict[str, Any], dict[str, str]]] = {}
        desc_caches: dict[str, NDArray[np.float32]] | None = None
        desc_meta: dict[str, Any] | None = None
        n06_dir = _resolve(root, cfg["description_cache_dir"])

        def _get_encoded(backbone: str, *, with_context: bool) -> tuple[TokenizerAdapter, list[NeuralExample], dict[str, Any]]:
            nonlocal desc_caches, desc_meta
            spec = specs[backbone]
            if backbone not in encoded_cache:
                tokenizer, tok_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
                adapter = TokenizerAdapter(tokenizer, backbone)
                examples_map, review_meta = _review_examples(frame, adapter, spec, {}, None)
                encoded_cache[backbone] = (adapter, examples_map, review_meta, tok_hashes)
                write_matching(
                    output / "tokenizers" / f"{backbone}.json",
                    json_bytes({"revision": spec.revision, "files_sha256": tok_hashes, "review_encoding": review_meta}),
                )
            adapter, base_map, review_meta, _ = encoded_cache[backbone]
            if not with_context:
                return adapter, [base_map[row_id] for row_id in all_ids], review_meta
            if desc_caches is None:
                desc_caches, raw_meta = _description_cache(
                    frame, data_resolved, n06_dir, adapter, spec, cfg, segmenter_path, device
                )
                desc_meta = {
                    k: v for k, v in raw_meta.items() if k not in {"setup_seconds", "temporary_for_timing"}
                }
            m5_examples = [
                replace(
                    base_map[row_id],
                    description_embeddings=desc_caches[row_id],
                    category_id=m5_vocab[str(category_of[row_id])],
                )
                for row_id in all_ids
            ]
            return adapter, m5_examples, review_meta

        for model_id in ("M4", "M5", "M4-V", "M4-B"):
            mspec = cfg["neural"][model_id]
            backbone = cast(str, mspec["backbone"])
            bspec: BackboneSpec = specs[backbone]
            arch = cast(str, mspec["architecture"])
            lr = float(mspec["learning_rate"])
            epochs = int(mspec["final_epochs"])
            for seed in mspec["seeds"]:
                run_id = f"E01.{model_id}.{backbone}.lr{lr:.0e}.ep{epochs}.seed{seed}"
                job_dir = output / "jobs" / run_id
                result_path = job_dir / "result.json"
                _recover_result(result_path)
                if result_path.exists():
                    saved = _read_verified(result_path)
                    ckpt_path = job_dir / "checkpoints/final.safetensors"
                    if not ckpt_path.is_file() or sha256_file(ckpt_path) != saved["final_checkpoint_sha256"]:
                        raise ValueError(f"Stored final.safetensors mismatch for {run_id}.")
                    _prune_transient_refit_checkpoints(job_dir / "checkpoints", saved["final_checkpoint_sha256"])
                else:
                    adapter, examples, review_meta = _get_encoded(backbone, with_context=(arch == "M5"))

                    def _factory(
                        spec_local: BackboneSpec = bspec,
                        arch_local: str = arch,
                        vocab_size: int = len(m5_vocab),
                        local_only: bool = bool(cfg["local_files_only"]),
                    ) -> nn.Module:
                        encoder = load_backbone(spec_local, local_files_only=local_only)
                        return M5Model(encoder, vocab_size) if arch_local == "M5" else M4Model(encoder)

                    tcfg = FullTrainConfig(
                        model_factory=_factory,
                        checkpoint_dir=job_dir / "checkpoints",
                        learning_rate=lr,
                        pad_token_id=adapter.pad_token_id,
                        model_identity=f"{identity_sha}:{model_id}:{backbone}:{bspec.revision}:ep{epochs}",
                        epochs=epochs,
                        seed=int(seed),
                        batch_size=int(cfg["batch_size"]),
                        gradient_accumulation_steps=int(cfg["gradient_accumulation_steps"]),
                        loss_id=cast(str, cfg["loss_id"]),
                        device=str(device),
                        resume=True,
                    )
                    if progress is not None:
                        progress({"stage": "neural", "run_id": run_id, "status": "starting", "epochs": epochs, "lr": lr})
                    result = train_full_train(tcfg, examples)
                    if not result.completed or result.final_checkpoint_sha256 is None:
                        raise RuntimeError(f"Full-Train refit did not finish all {epochs} epochs for {run_id}.")
                    saved = {
                        "run_id": run_id,
                        "model_id": model_id,
                        "architecture": arch,
                        "role": mspec["role"],
                        "backbone": backbone,
                        "backbone_hf_id": bspec.hf_id,
                        "backbone_revision": bspec.revision,
                        "backbone_licence": bspec.licence,
                        "loss_id": cfg["loss_id"],
                        "learning_rate": lr,
                        "final_epochs": epochs,
                        "seed": int(seed),
                        "train_rows": len(frame),
                        "batch_size": int(cfg["batch_size"]),
                        "gradient_accumulation_steps": int(cfg["gradient_accumulation_steps"]),
                        "train_precision": "cuda_amp_fp16_with_fp32_master_weights",
                        "saved_weights_dtype": "float32",
                        "total_optimizer_steps": result.total_optimizer_steps,
                        "parameter_count": result.parameter_count,
                        "tensor_count": result.tensor_count,
                        "history": [asdict(item) for item in result.history],
                        "runtime_seconds": result.runtime_seconds,
                        "final_checkpoint_relative_path": f"jobs/{run_id}/checkpoints/final.safetensors",
                        "final_checkpoint_sha256": result.final_checkpoint_sha256,
                        "category_vocabulary_size": len(m5_vocab) if arch == "M5" else None,
                        "category_vocabulary_sha256": vocab_sha if arch == "M5" else None,
                        "description_cache_manifest_sha256": (
                            refs["n06_summary"]["cache_manifest_sha256"] if arch == "M5" else None
                        ),
                        "review_encoding": review_meta,
                        "early_stopping": False,
                        "held_out_used": False,
                        "code_identity": code_identity(),
                    }
                    _write_result(result_path, saved)
                    _prune_transient_refit_checkpoints(job_dir / "checkpoints", saved["final_checkpoint_sha256"])
                    if device.type == "cuda":
                        torch.cuda.empty_cache()
                neural_results[run_id] = saved
                append_run(
                    RunRecord(
                        run_id=run_id,
                        model_id=model_id,
                        manifest="vispam:train_full",
                        manifest_sha256=train_sha,
                        fold=None,
                        seed=int(seed),
                        dataset_hashes=dataset_hashes,
                        config={
                            "backbone": backbone,
                            "architecture": arch,
                            "learning_rate": lr,
                            "final_epochs": epochs,
                            "loss_id": cfg["loss_id"],
                            "identity_sha256": identity_sha,
                            "task": "E01",
                        },
                        metrics={
                            "final_train_loss": saved["history"][-1]["train_loss"],
                            "total_optimizer_steps": saved["total_optimizer_steps"],
                            "final_checkpoint_sha256": saved["final_checkpoint_sha256"],
                            "held_out_used": False,
                        },
                        runtime_seconds=saved["runtime_seconds"],
                        backbone_revision=bspec.revision,
                        device=str(device),
                        library_versions=versions,
                        **saved["code_identity"],
                    ),
                    output / "runs.json",
                )
                if progress is not None:
                    progress(
                        {
                            "stage": "neural",
                            "run_id": run_id,
                            "status": "verified",
                            "runtime_seconds": saved["runtime_seconds"],
                            "final_train_loss": saved["history"][-1]["train_loss"],
                            "sha256_prefix": saved["final_checkpoint_sha256"][:12],
                        }
                    )

    if part != "all":
        return {
            "status": "partial",
            "part_completed": part,
            "classical_completed": len(classical_results),
            "neural_completed": len(neural_results),
            "held_out_used": False,
        }

    steps_per_full_epoch = math.ceil(len(frame) / 16)
    approx_fold_fit_rows = round(len(frame) * 0.6)
    approx_fold_steps = math.ceil(approx_fold_fit_rows / 16)
    classical_runtime = sum(item["fit_seconds"] for item in classical_results.values())
    neural_runtime = sum(item["runtime_seconds"] for item in neural_results.values())
    summary: dict[str, Any] = {
        "version": "e01_refit_v1",
        "status": "complete",
        "task": "E01",
        "train_rows": len(frame),
        "train_class_counts": class_counts,
        "loss_id": cfg["loss_id"],
        "effective_batch_size": 16,
        "early_stopping": False,
        "held_out_used": False,
        "fold_epoch_steps_note": (
            f"Each full-Train epoch runs {steps_per_full_epoch} optimizer steps on 14,284 rows, "
            f"approx. {steps_per_full_epoch / approx_fold_steps:.2f}x the ~{approx_fold_steps} steps "
            "per cv3_row inner-fit epoch (~60% of Train); reported as a limitation per ML_SPEC §7.3 step 5."
        ),
        "best_classical_from_cv": refs["best_classical"],
        "final_epochs_derivation": refs["final_epochs_derivation"],
        "m5_category_vocabulary": {
            "path": "m5_category_vocabulary.json",
            "unknown_index": 0,
            "size": len(m5_vocab),
            "sha256": vocab_sha,
            "categories": m5_vocab,
        },
        "classical": classical_results,
        "neural": neural_results,
        "reused_r1_from_n09": refs["r1_checkpoints"],
        "totals": {
            "classical_fits": len(classical_results),
            "neural_fits": len(neural_results),
            "neural_epochs": sum(item["final_epochs"] for item in neural_results.values()),
            "reused_r1_checkpoints": len(refs["r1_checkpoints"]),
            "classical_runtime_seconds": classical_runtime,
            "neural_runtime_seconds": neural_runtime,
            "total_runtime_seconds": classical_runtime + neural_runtime,
            "total_runtime_hours": (classical_runtime + neural_runtime) / 3600.0,
        },
        "execution": {
            "device": str(device),
            "gpu_name": gpu_name,
            "versions": versions,
            "code_identity": code_identity(),
        },
        "reference_hashes": reference_hashes,
        "config_sha256": sha256_file(config_path),
        "identity_sha256": identity_sha,
    }
    summary_path = output / "summary.json"
    _recover_result(summary_path)
    if summary_path.exists():
        existing = _read_verified(summary_path)
        existing["summary_sha256"] = sha256_file(summary_path)
        return existing
    _write_result(summary_path, summary)
    summary["summary_sha256"] = sha256_file(summary_path)
    return summary
