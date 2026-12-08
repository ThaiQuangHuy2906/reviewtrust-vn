"""I2 inference and the registered UIT Dev selection rule."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

import numpy as np
import torch
from numpy.typing import NDArray
from torch import nn

from reviewtrust.training.neural import NeuralCollator, NeuralExample

BACKBONE_ORDER = ("phobert", "visobert", "bamibert")
RATES = (2e-5, 3e-5, 5e-5)
THRESHOLDS = (0.3, 0.4, 0.5)


@dataclass(frozen=True)
class I2Trial:
    """One backbone, rate and threshold scored on UIT Dev."""

    backbone: str
    rate: float
    threshold: float
    pair_micro_f1: float


def select_i2(trials: Sequence[I2Trial]) -> I2Trial:
    """Resolve the registered margin from the maximum, without inventing a tie break."""
    if not trials or any(
        t.backbone not in BACKBONE_ORDER or t.rate not in RATES or t.threshold not in THRESHOLDS
        or not isfinite(t.pair_micro_f1) or not 0 <= t.pair_micro_f1 <= 1 for t in trials
    ):
        raise ValueError("Invalid I2 grid scores.")
    peak = max(t.pair_micro_f1 for t in trials)
    contenders = [t for t in trials if peak - t.pair_micro_f1 <= 0.002 + 1e-12]
    ranked = sorted(contenders, key=lambda t: (BACKBONE_ORDER.index(t.backbone), t.rate, t.threshold != 0.5))
    winner = ranked[0]
    peers = [t for t in ranked if (t.backbone, t.rate) == (winner.backbone, winner.rate)]
    if len(peers) > 1 and winner.threshold != 0.5:
        raise ValueError("I2 Dev selection has an unresolved threshold tie.")
    return winner


def i2_probabilities(
    model: nn.Module, examples: Sequence[NeuralExample], *, pad_id: int,
    device: torch.device, batch_size: int = 16,
) -> NDArray[np.float64]:
    """Score inference inputs in fp32 and apply independent sigmoid probabilities."""
    logits = i2_logits(model, examples, pad_id=pad_id, device=device, batch_size=batch_size)
    return torch.from_numpy(logits).to(device).sigmoid().cpu().numpy().astype(np.float64)


def i2_logits(
    model: nn.Module, examples: Sequence[NeuralExample], *, pad_id: int,
    device: torch.device, batch_size: int = 16,
) -> NDArray[np.float32]:
    """Return the unscaled fp32 logits in the order of the input rows."""
    collate = NeuralCollator(pad_id)
    model.eval()
    score = []
    with torch.inference_mode(), torch.autocast(device.type, enabled=False):
        for start in range(0, len(examples), batch_size):
            batch = collate(examples[start:start + batch_size])
            batch.pop("labels", None)
            logits = model(**{key: value.to(device) for key, value in batch.items()})
            score.append(logits.float().cpu().numpy())
    return np.concatenate(score, axis=0) if score else np.empty((0, 30), dtype=np.float32)
