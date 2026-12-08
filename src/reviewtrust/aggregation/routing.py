"""Route an unrounded ReviewGuard distribution under routing_v1."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from reviewtrust.aggregation.decision import decision_state
from reviewtrust.constants import LABELS

Bucket = Literal["product", "service", "flagged", "uncertain", "context_mismatch"]
MatchMode = Literal["active", "display_only"]
BUCKETS: tuple[Bucket, ...] = ("product", "service", "flagged", "uncertain", "context_mismatch")


@dataclass(frozen=True)
class Route:
    """Keep the guard result alongside the report bucket."""

    bucket: Bucket
    label: str
    decision_state: str
    spam_probability: float


def route_v1(
    probabilities: Sequence[float],
    match_status: str | None = None,
    *,
    mode: MatchMode = "display_only",
) -> Route:
    """Apply the initial route and, if supplied, the MatchGate result."""
    state = decision_state(probabilities)
    label = LABELS[max(range(len(LABELS)), key=probabilities.__getitem__)]
    bucket: Bucket
    if state == "NO_SPAM_TOP":
        bucket = "context_mismatch" if mode == "active" and match_status == "MISMATCH" else "product"
    elif state == "MIXED_EVIDENCE":
        bucket = "uncertain"
    else:
        bucket = "service" if label == "SPAM-2" else "flagged"
    return Route(bucket, label, state, 1.0 - probabilities[0])
