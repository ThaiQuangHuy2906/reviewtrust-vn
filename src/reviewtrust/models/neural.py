"""ReviewGuard and ReviewInsight heads from the registered neural contracts."""

from collections.abc import Mapping
from typing import Any, Literal, cast

import torch
from torch import Tensor, nn

M5ContextMode = Literal["full", "category_only", "description_only", "no_copy_signal"]
M5_CONTEXT_MODES: tuple[M5ContextMode, ...] = (
    "full", "category_only", "description_only", "no_copy_signal",
)


def masked_mean(hidden: Tensor, mask: Tensor) -> Tensor:
    """Average only selected content positions; empty content gives zeros."""
    if hidden.ndim != 3 or mask.shape != hidden.shape[:2]:
        raise ValueError("Pooling needs hidden [batch, tokens, hidden] and an aligned mask.")
    selected = mask.bool().unsqueeze(-1)
    numerator = hidden.masked_fill(~selected, 0).sum(dim=1)
    return numerator / selected.sum(dim=1).clamp_min(1).to(hidden.dtype)


def _validate_inputs(input_ids: Tensor, attention_mask: Tensor, special_tokens_mask: Tensor) -> None:
    if input_ids.ndim != 2 or not 2 <= input_ids.shape[1] <= 256:
        raise ValueError("Input sequences must contain 2 to 256 tokens.")
    if input_ids.dtype != torch.long or (input_ids < 0).any():
        raise ValueError("Input token IDs must be nonnegative int64 values.")
    if attention_mask.shape != input_ids.shape or special_tokens_mask.shape != input_ids.shape:
        raise ValueError("Attention and special-token masks must align with input IDs.")
    for mask in (attention_mask, special_tokens_mask):
        if not ((mask == 0) | (mask == 1)).all():
            raise ValueError("Token masks must contain only zero or one.")


def _pooled(encoder: nn.Module, input_ids: Tensor, attention_mask: Tensor, special_tokens_mask: Tensor) -> Tensor:
    _validate_inputs(input_ids, attention_mask, special_tokens_mask)
    output = encoder(input_ids=input_ids, attention_mask=attention_mask, return_dict=True)
    hidden = cast(Tensor, output.last_hidden_state)
    if hidden.shape != (*input_ids.shape, 768):
        raise ValueError("The registered backbone must return hidden size 768.")
    return masked_mean(hidden, attention_mask.bool() & ~special_tokens_mask.bool())


def _check_encoder(encoder: nn.Module) -> None:
    if cast(Any, encoder).config.hidden_size != 768:
        raise ValueError("The registered architectures require a 768-dimensional backbone.")


def _projection(dropout: float = 0.2) -> nn.Sequential:
    return nn.Sequential(nn.Linear(768, 256), nn.LayerNorm(256), nn.GELU(), nn.Dropout(dropout))


class M4Model(nn.Module):
    """Review-only M4. Forward always returns the four unadjusted logits."""

    def __init__(self, encoder: nn.Module) -> None:
        super().__init__()
        _check_encoder(encoder)
        self.encoder = encoder
        self.projection = _projection()
        self.classifier = nn.Linear(256, 4)

    def forward(self, input_ids: Tensor, attention_mask: Tensor, special_tokens_mask: Tensor) -> Tensor:
        """Pool non-special, non-padding tokens and apply the M4 head."""
        pooled = _pooled(self.encoder, input_ids, attention_mask, special_tokens_mask)
        return cast(Tensor, self.classifier(self.projection(pooled)))


class M5Model(nn.Module):
    """ContextTrust using a fresh pretrained review encoder and cached windows.

    The caller must construct ``encoder`` from the pinned pretrained resource,
    never from a fine-tuned M4 checkpoint. The description branch is supplied
    as detached, frozen-encoder embeddings; no second trainable encoder exists.
    """

    def __init__(
        self, encoder: nn.Module, category_count: int, *, context_mode: M5ContextMode = "full",
    ) -> None:
        super().__init__()
        _check_encoder(encoder)
        if type(category_count) is not int or category_count < 0:
            raise ValueError("Category count must be a nonnegative integer.")
        if context_mode not in M5_CONTEXT_MODES:
            raise ValueError("Unknown M5 context mode.")
        self.encoder = encoder
        self.context_mode: M5ContextMode = context_mode
        self.review_projection = _projection()
        self.description_projection = _projection()
        self.category_embedding = nn.Embedding(category_count + 1, 32, padding_idx=0)
        self.fusion = nn.Sequential(
            nn.Linear(1057, 256), nn.LayerNorm(256), nn.GELU(), nn.Dropout(0.3), nn.Linear(256, 4),
        )

    def forward(
        self, input_ids: Tensor, attention_mask: Tensor, special_tokens_mask: Tensor,
        description_embeddings: Tensor, description_mask: Tensor, category_ids: Tensor,
        copy_containment: Tensor,
    ) -> Tensor:
        """Fuse review, attended description, category and copy-containment inputs."""
        batch = input_ids.shape[0]
        if (description_embeddings.ndim != 3 or description_embeddings.shape[0] != batch
                or not 1 <= description_embeddings.shape[1] <= 4 or description_embeddings.shape[2] != 768):
            raise ValueError("Description embeddings need [batch, windows<=4, 768].")
        if description_embeddings.requires_grad or not torch.isfinite(description_embeddings).all():
            raise ValueError("Cached description windows must be finite and detached.")
        if description_mask.shape != description_embeddings.shape[:2]:
            raise ValueError("Description window mask must align with the cache.")
        if not ((description_mask == 0) | (description_mask == 1)).all() or not description_mask.bool().any(1).all():
            raise ValueError("Each M5 review needs at least one usable description window.")
        if category_ids.shape != (batch,) or category_ids.dtype != torch.long:
            raise ValueError("Category IDs must be one int64 index per review.")
        if ((category_ids < 0) | (category_ids >= self.category_embedding.num_embeddings)).any():
            raise ValueError("Category IDs must use the fitting-partition vocabulary; unknown is zero.")
        if (copy_containment.shape not in ((batch,), (batch, 1))
                or not torch.isfinite(copy_containment).all()
                or ((copy_containment < 0) | (copy_containment > 1)).any()):
            raise ValueError("Copy containment must be a finite scalar in [0, 1] per review.")
        pooled = _pooled(self.encoder, input_ids, attention_mask, special_tokens_mask)
        review = self.review_projection(pooled)
        if self.context_mode == "category_only":
            description = torch.zeros_like(review)
        else:
            windows = self.description_projection(description_embeddings)
            scores = torch.einsum("bd,bkd->bk", review, windows) / 16.0
            attention = scores.masked_fill(~description_mask.bool(), float("-inf")).softmax(dim=1)
            description = torch.einsum("bk,bkd->bd", attention, windows)
        category = self.category_embedding(category_ids)
        category = category.masked_fill((category_ids == 0).unsqueeze(-1), 0)
        if self.context_mode == "description_only":
            category = torch.zeros_like(category)
        copy_signal = copy_containment.reshape(batch, 1).to(review.dtype)
        if self.context_mode in {"category_only", "no_copy_signal"}:
            copy_signal = torch.zeros_like(copy_signal)
        fused = torch.cat((
            review, description, (review - description).abs(), review * description,
            category, copy_signal,
        ), dim=-1)
        return cast(Tensor, self.fusion(fused))


class R1Model(nn.Module):
    """Authors' PhoBERT reproduction head: pooler_output -> Dropout(0.3) -> Linear(768, 4)."""

    def __init__(self, encoder: nn.Module) -> None:
        super().__init__()
        _check_encoder(encoder)
        self.encoder = encoder
        self.dropout = nn.Dropout(0.3)
        self.classifier = nn.Linear(768, 4)

    def forward(self, input_ids: Tensor, attention_mask: Tensor) -> Tensor:
        """Return four raw logits from the backbone pooler_output (ML_SPEC 4.4)."""
        if input_ids.ndim != 2 or not 1 <= input_ids.shape[1] <= 256:
            raise ValueError("Input sequences must contain 1 to 256 tokens.")
        if input_ids.dtype != torch.long or (input_ids < 0).any():
            raise ValueError("Input token IDs must be nonnegative int64 values.")
        if attention_mask.shape != input_ids.shape or not ((attention_mask == 0) | (attention_mask == 1)).all():
            raise ValueError("Attention mask must align with input IDs and contain only zero or one.")
        output = self.encoder(input_ids=input_ids, attention_mask=attention_mask, return_dict=True)
        pooled = getattr(output, "pooler_output", None)
        if not isinstance(pooled, Tensor) or pooled.shape != (input_ids.shape[0], 768):
            raise ValueError("R1 requires a 768-dimensional pooler_output from the backbone.")
        return cast(Tensor, self.classifier(self.dropout(pooled)))


class InsightModel(nn.Module):
    """I2: independent logits for the 30 ASPECT#POLARITY pairs."""

    def __init__(self, encoder: nn.Module) -> None:
        super().__init__()
        _check_encoder(encoder)
        self.encoder = encoder
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(768, 30)

    def forward(self, input_ids: Tensor, attention_mask: Tensor, special_tokens_mask: Tensor) -> Tensor:
        """Return raw pair logits; threshold selection belongs to the Dev protocol."""
        pooled = _pooled(self.encoder, input_ids, attention_mask, special_tokens_mask)
        return cast(Tensor, self.classifier(self.dropout(pooled)))


def encode_description_windows(encoder: nn.Module, batch: Mapping[str, Tensor]) -> Tensor:
    """Freeze a pretrained description encoder and encode a batch without gradients.

    Cache storage and its (description hash, preprocessing version, revision,
    window policy) identity belong to the caller. Returned tensors are on CPU.
    """
    _check_encoder(encoder)
    encoder.requires_grad_(False)
    encoder.eval()
    with torch.inference_mode():
        result = _pooled(encoder, batch["input_ids"], batch["attention_mask"], batch["special_tokens_mask"])
    return result.detach().cpu().clone()
