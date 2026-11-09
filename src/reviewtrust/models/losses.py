"""Fitting-partition imbalance losses; adjustments never enter model inference."""

from collections.abc import Sequence
from numbers import Integral

import torch
from torch import Tensor, nn
from torch.nn import functional as F


class ImbalanceLoss(nn.Module):
    """The registered L0/L1/L2 losses and optional focal/square-root variants."""

    weights: Tensor
    priors: Tensor

    def __init__(self, loss_id: str, counts: Tensor) -> None:
        super().__init__()
        if loss_id not in {"L0", "L1", "L2", "L3", "L4"}:
            raise ValueError("Unknown registered loss ID.")
        if loss_id in {"L1", "L2", "L4"} and (counts <= 0).any():
            raise ValueError("Each class needs fitting examples for this loss.")
        self.loss_id = loss_id
        self.register_buffer("priors", counts / counts.sum())
        if loss_id == "L1":
            weights = counts.sum() / (4 * counts)
        elif loss_id == "L4":
            inverse_sqrt = counts.rsqrt()
            weights = (inverse_sqrt / inverse_sqrt.mean()).clamp(0.5, 5)
        else:
            weights = torch.ones(4, dtype=torch.float32)
        self.register_buffer("weights", weights)

    def forward(self, logits: Tensor, targets: Tensor) -> Tensor:
        """Calculate training loss, without modifying the supplied raw logits."""
        if self.loss_id == "L2":
            return F.cross_entropy(logits + self.priors.log(), targets)
        if self.loss_id == "L3":
            nll = F.cross_entropy(logits, targets, reduction="none")
            return ((1 - (-nll).exp()).square() * nll).mean()
        weights = self.weights if self.loss_id in {"L1", "L4"} else None
        return F.cross_entropy(logits, targets, weight=weights)


def make_loss(loss_id: str, class_counts: Sequence[int]) -> ImbalanceLoss:
    """Estimate class counts only from the caller's fitting partition."""
    if (len(class_counts) != 4 or any(
        not isinstance(count, Integral) or isinstance(count, bool) or count < 0 for count in class_counts
    ) or sum(class_counts) == 0):
        raise ValueError("Fitting class counts must be four nonnegative integers with a nonzero total.")
    counts = torch.tensor([int(count) for count in class_counts], dtype=torch.float32)
    return ImbalanceLoss(loss_id, counts)
