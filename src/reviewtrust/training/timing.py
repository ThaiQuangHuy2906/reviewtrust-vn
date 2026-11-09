"""Measure actual fold epochs for N02 without extrapolating device performance."""

from collections.abc import Sequence
from dataclasses import dataclass, replace

import torch

from reviewtrust.training.neural import NeuralExample, NeuralTrainConfig, train_fold


@dataclass(frozen=True)
class EpochTiming:
    """Measured duration and hardware for one supplied model and fitting set."""

    epoch_seconds: float
    train_seconds: float
    stop_seconds: float
    setup_and_checkpoint_seconds: float
    fit_rows: int
    stop_rows: int
    device: str
    gpu_name: str | None
    effective_batch_size: int
    optimizer_steps: int
    task: str

    @property
    def epoch_hours(self) -> float:
        """Measured fold-epoch duration in hours for budget inputs."""
        return self.epoch_seconds / 3600


def measure_fold_epoch(
    cfg: NeuralTrainConfig, fit: Sequence[NeuralExample], stop: Sequence[NeuralExample],
) -> EpochTiming:
    """Time one real training epoch plus stopping evaluation on the named device.

    Use a fresh private checkpoint directory for each measurement. Description
    cache generation, downloads and tokenization must be measured separately.
    A CPU measurement is recorded as CPU and gives no estimate of GPU speed.
    This callable performs one timing fit; it does not start the backbone screen.
    """
    measured = train_fold(replace(cfg, resume=False, stop_after_epoch=1), fit, stop, ())
    epoch = measured.history[0]
    device = torch.device(measured.device)
    gpu_name = torch.cuda.get_device_name(device) if device.type == "cuda" else None
    return EpochTiming(
        epoch.epoch_seconds, epoch.train_seconds, epoch.stop_seconds,
        max(0.0, measured.runtime_seconds - epoch.epoch_seconds), len(fit), len(stop),
        measured.device, gpu_name, cfg.batch_size * cfg.gradient_accumulation_steps,
        epoch.optimizer_steps, cfg.task,
    )
