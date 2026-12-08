"""Synthetic CPU tests for E01 full-Train refit configuration, epochs, trainer and CLI."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from safetensors.torch import load_file
from torch import nn

from reviewtrust.data.errors import SchemaError
from reviewtrust.models.neural import M4Model, M5Model
from reviewtrust.training.neural import NeuralExample
from reviewtrust.training.refit import (
    FullTrainConfig,
    build_public_e01_summary,
    compute_final_epochs,
    load_refit_config,
    refit_plan,
    run_refit,
    train_full_train,
)

REPO = Path(__file__).resolve().parents[1]


class _TinyEncoder(nn.Module):
    """Minimal 768-dim encoder with tiny embedding table for fast CPU tests."""

    def __init__(self, vocab_size: int = 32) -> None:
        super().__init__()
        self.config = SimpleNamespace(hidden_size=768)
        self.embed = nn.Embedding(vocab_size, 16, padding_idx=1)
        self.up = nn.Linear(16, 768)
        self.norm = nn.LayerNorm(768)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor, return_dict: bool = True):
        hidden = self.norm(self.up(self.embed(input_ids)))
        return SimpleNamespace(last_hidden_state=hidden)


def _synthetic_examples(count: int = 20, *, with_context: bool = False) -> list[NeuralExample]:
    rng = np.random.default_rng(7)
    examples: list[NeuralExample] = []
    for i in range(count):
        tokens = (0, 3 + (i % 10), 4 + ((i * 3) % 10), 5 + (i % 5), 2)
        specials = (1, 0, 0, 0, 1)
        desc = rng.standard_normal((1 + (i % 2), 768)).astype(np.float32) if with_context else None
        examples.append(
            NeuralExample(
                row_id=f"train:{i}",
                input_ids=tokens,
                special_tokens_mask=specials,
                label=i % 4,
                product_group=f"g{i % 5}",
                description_embeddings=desc,
                category_id=(i % 3) + 1 if with_context else 0,
                copy_containment=float((i % 5) / 10.0),
            )
        )
    return examples


def test_compute_final_epochs_half_up_and_frozen_values():
    assert compute_final_epochs([2, 2, 2, 2, 2, 3, 2, 2, 3], expected_count=9) == 2
    assert compute_final_epochs([2, 2, 3, 2, 2, 3, 2, 2, 3], expected_count=9) == 2
    assert compute_final_epochs([3, 2, 2], expected_count=3) == 2
    assert compute_final_epochs([3, 4, 4], expected_count=3) == 4
    # Even count median 2.5 rounds half-up to 3 (not banker's rounding to 2).
    assert compute_final_epochs([2, 3], expected_count=2) == 3
    with pytest.raises(ValueError):
        compute_final_epochs([2, 2], expected_count=3)
    with pytest.raises(ValueError):
        compute_final_epochs([True, 2, 2], expected_count=3)  # type: ignore[list-item]
    with pytest.raises(ValueError):
        compute_final_epochs([0, 2, 2], expected_count=3)


def test_refit_config_and_data_free_plan():
    cfg_path = REPO / "configs/refit_v1.yaml"
    cfg = load_refit_config(cfg_path)
    assert cfg["loss_id"] == "L0"
    assert cfg["batch_size"] * cfg["gradient_accumulation_steps"] == 16
    assert cfg["classical"] == {
        "M0": None,
        "M1": 2.0,
        "M1w": 2.0,
        "M2": 2.0,
        "M2w": 0.5,
        "M3": None,
        "M1c": 2.0,
    }
    plan = refit_plan(cfg_path)
    assert plan["classical_fits"] == 7
    assert plan["neural_fits"] == 8
    assert plan["neural_total_epochs"] == 2 * 3 + 2 * 3 + 2 + 4
    assert plan["reused_r1_checkpoints"] == 3
    assert plan["early_stopping"] is False
    assert plan["held_out_used"] is False
    assert plan["fits_started"] == 0


def test_run_refit_refuses_without_design_freeze_gate(tmp_path: Path):
    with pytest.raises(SchemaError, match="design-freeze"):
        run_refit(
            REPO / "configs/refit_v1.yaml",
            tmp_path / "absent",
            tmp_path / "out",
            has_gate=lambda _: False,
        )


def test_train_full_train_m4_exact_resume_parity(tmp_path: Path):
    examples = _synthetic_examples(20, with_context=False)
    continuous_dir = tmp_path / "continuous"
    resumed_dir = tmp_path / "resumed"

    def factory() -> nn.Module:
        return M4Model(_TinyEncoder())

    common = {
        "model_factory": factory,
        "learning_rate": 1e-3,
        "pad_token_id": 1,
        "model_identity": "synthetic:M4:ep2",
        "epochs": 2,
        "seed": 42,
        "batch_size": 8,
        "gradient_accumulation_steps": 2,
        "loss_id": "L0",
        "device": "cpu",
    }
    full = train_full_train(FullTrainConfig(checkpoint_dir=continuous_dir, **common), examples)
    assert full.completed is True
    assert full.epochs_run == 2
    assert full.total_optimizer_steps == 4
    assert full.final_checkpoint_path is not None and full.final_checkpoint_path.is_file()
    assert full.final_checkpoint_sha256 is not None

    part1 = train_full_train(
        FullTrainConfig(checkpoint_dir=resumed_dir, stop_after_epoch=1, **common),
        examples,
    )
    assert part1.completed is False
    assert part1.epochs_run == 1
    assert part1.final_checkpoint_path is None

    part2 = train_full_train(FullTrainConfig(checkpoint_dir=resumed_dir, **common), examples)
    assert part2.completed is True
    assert part2.epochs_run == 2
    assert part2.final_checkpoint_sha256 == full.final_checkpoint_sha256

    w_full = load_file(str(full.final_checkpoint_path), device="cpu")
    w_resumed = load_file(str(part2.final_checkpoint_path), device="cpu")
    assert set(w_full) == set(w_resumed)
    for key in w_full:
        assert torch.equal(w_full[key], w_resumed[key])
        if w_full[key].is_floating_point():
            assert w_full[key].dtype == torch.float32
            assert torch.isfinite(w_full[key]).all()

    # Identity mismatch on resume must fail closed.
    wrong_id = FullTrainConfig(
        checkpoint_dir=resumed_dir,
        **{**common, "model_identity": "synthetic:M4:tampered"},
    )
    with pytest.raises(ValueError, match="differ from the checkpoint"):
        train_full_train(wrong_id, examples)


def test_train_full_train_m5_with_cached_descriptions(tmp_path: Path):
    examples = _synthetic_examples(18, with_context=True)
    result = train_full_train(
        FullTrainConfig(
            model_factory=lambda: M5Model(_TinyEncoder(), category_count=3),
            checkpoint_dir=tmp_path / "m5",
            learning_rate=1e-3,
            pad_token_id=1,
            model_identity="synthetic:M5:ep2",
            epochs=2,
            seed=13,
            batch_size=16,
            gradient_accumulation_steps=1,
            loss_id="L0",
            device="cpu",
        ),
        examples,
    )
    assert result.completed is True
    assert result.epochs_run == 2
    assert result.total_optimizer_steps == 4
    assert result.final_checkpoint_sha256 is not None
    assert len(result.history) == 2


def test_public_e01_summary_contains_no_row_data():
    dummy = {
        "train_rows": 14284,
        "train_class_counts": {"0": 10507, "1": 211, "2": 1103, "3": 2463},
        "fold_epoch_steps_note": "note",
        "loss_id": "L0",
        "effective_batch_size": 16,
        "final_epochs_derivation": {},
        "best_classical_from_cv": "M2w",
        "m5_category_vocabulary": {"size": 12, "sha256": "a" * 64},
        "classical": {},
        "neural": {},
        "reused_r1_from_n09": {},
        "totals": {"classical_fits": 7, "neural_fits": 8},
        "execution": {"device": "cuda"},
        "summary_sha256": "b" * 64,
        "identity_sha256": "c" * 64,
        "config_sha256": "d" * 64,
        "reference_hashes": {},
    }
    public = build_public_e01_summary(dummy)

    def _all_keys(obj: object) -> set[str]:
        if isinstance(obj, dict):
            keys = set(obj.keys())
            for val in obj.values():
                keys.update(_all_keys(val))
            return keys
        if isinstance(obj, list):
            keys = set()
            for item in obj:
                keys.update(_all_keys(item))
            return keys
        return set()

    forbidden = {"review_text", "product_description", "row_id", "row_ids", "product_key", "predictions", "logits"}
    assert not (forbidden & _all_keys(public))
    assert public["held_out_used"] is False
    assert public["early_stopping"] is False


def test_cli_plan_and_locked_execute(capsys, tmp_path: Path):
    spec = importlib.util.spec_from_file_location("run_refit", REPO / "scripts/run_refit.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.main(["--config", str(REPO / "configs/refit_v1.yaml")]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["neural_fits"] == 8 and plan["classical_fits"] == 7

    rc = module.main(
        ["--config", str(REPO / "configs/refit_v1.yaml"), "--data", str(tmp_path), "--execute"],
        has_gate=lambda _: False,
    )
    assert rc == 1
    assert "SchemaError" in capsys.readouterr().err
