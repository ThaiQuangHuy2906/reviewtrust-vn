"""N09 (R1 authors' PhoBERT reproduction) config, trainer, resume and runner tests."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from reviewtrust.training import r1

CONFIG = Path("configs/r1_v1.yaml")


class _R1FakeTokenizer:
    def encode(self, text: str, *, add_special_tokens: bool = True, truncation: bool = False) -> list[int]:
        tokens = [4 + (index % 5) for index, _ in enumerate(text.split())]
        return [0, *tokens, 2] if add_special_tokens else tokens

    def __call__(
        self,
        text: str,
        *,
        padding: str,
        max_length: int,
        truncation: bool,
        add_special_tokens: bool,
        return_attention_mask: bool,
        return_token_type_ids: bool,
    ) -> dict[str, list[int]]:
        assert padding == "max_length" and truncation is True and add_special_tokens is True
        ids = self.encode(text, add_special_tokens=True, truncation=False)[:max_length]
        mask = [1] * len(ids) + [0] * (max_length - len(ids))
        ids = ids + [1] * (max_length - len(ids))
        return {"input_ids": ids, "attention_mask": mask}


def _tiny_r1_model():
    from transformers import RobertaConfig, RobertaModel

    from reviewtrust.models.neural import R1Model

    encoder = RobertaModel(RobertaConfig(
        vocab_size=32, hidden_size=768, num_hidden_layers=1, num_attention_heads=12,
        intermediate_size=24, max_position_embeddings=260, hidden_dropout_prob=0.0,
        attention_probs_dropout_prob=0.0, pad_token_id=1,
    ), add_pooling_layer=True)
    return R1Model(encoder)


def _synthetic_examples(prefix: str, count: int, width: int = 8) -> list[r1.R1Example]:
    items = []
    for index in range(count):
        label = index % 4
        ids = (0, 4 + label, 8 + (index % 3), 2) + (1,) * (width - 4)
        mask = (1, 1, 1, 1) + (0,) * (width - 4)
        items.append(r1.R1Example(f"{prefix}:{index}", ids, mask, label))
    return items


def test_r1_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(r1, "load_benchmark", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(r1, "load_backbone", lambda *a, **k: pytest.fail("No encoder in plan"))
    plan = r1.r1_plan(CONFIG)
    assert plan["task"] == "N09" and plan["model"] == "R1"
    assert plan["seeds"] == [42, 13, 2026] and plan["total_fits"] == 3
    assert plan["max_length"] == 100 and plan["max_epochs"] == 20 and plan["early_stopping_patience"] == 3
    assert plan["fits_started"] == 0 and plan["test_used"] is False


@pytest.mark.parametrize("change", [
    {"backbone": "visobert"}, {"input_column": "comment"}, {"max_length": 256},
    {"batch_size": 32}, {"learning_rate": 3e-5}, {"max_epochs": 10},
    {"warmup_ratio": 0.1}, {"early_stopping_patience": 2}, {"seeds": [42]},
    {"precision": "fp16"}, {"device": "cpu"}, {"local_files_only": "no"},
])
def test_r1_config_rejects_changed_recipe(tmp_path, change):
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document.update(change)
    path = tmp_path / "r1.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError):
        r1.load_r1_config(path)


def test_r1_model_and_balanced_weights():
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    model = _tiny_r1_model().eval()
    logits = model(torch.tensor([[0, 4, 5, 2, 1]]), torch.tensor([[1, 1, 1, 1, 0]]))
    assert logits.shape == (1, 4) and torch.isfinite(logits).all()
    weights = r1.balanced_class_weights([0, 0, 0, 0, 1, 2, 2, 3])
    assert np.allclose(weights, np.array([0.5, 2.0, 1.0, 2.0], dtype=np.float32))
    with pytest.raises(ValueError, match="four classes"):
        r1.balanced_class_weights([0, 1, 2])


def test_r1_train_seed_deterministic_and_resumable(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    torch.set_num_threads(1)
    train = _synthetic_examples("train", 12)
    dev = _synthetic_examples("dev", 8)

    full_cfg = r1.R1TrainConfig(
        model_factory=_tiny_r1_model, checkpoint_dir=tmp_path / "full",
        model_identity="synthetic-r1", seed=42, learning_rate=1e-3,
        max_epochs=4, batch_size=4, patience=2, device="cpu",
    )
    full = r1.train_r1_seed(full_cfg, train, dev)
    assert full.epochs_run <= 4 and 1 <= full.best_epoch <= full.epochs_run
    assert (tmp_path / "full/best.safetensors").is_file()
    assert full.dev_logits.shape == (8, 4) and np.isfinite(full.dev_logits).all()

    resumed_dir = tmp_path / "resumed"
    first = r1.train_r1_seed(
        r1.R1TrainConfig(
            model_factory=_tiny_r1_model, checkpoint_dir=resumed_dir,
            model_identity="synthetic-r1", seed=42, learning_rate=1e-3,
            max_epochs=4, batch_size=4, patience=2, device="cpu", stop_after_epoch=2,
        ),
        train, dev,
    )
    assert first.epochs_run == 2
    second = r1.train_r1_seed(
        r1.R1TrainConfig(
            model_factory=_tiny_r1_model, checkpoint_dir=resumed_dir,
            model_identity="synthetic-r1", seed=42, learning_rate=1e-3,
            max_epochs=4, batch_size=4, patience=2, device="cpu",
        ),
        train, dev,
    )
    assert second.best_epoch == full.best_epoch and second.epochs_run == full.epochs_run
    assert np.allclose(second.dev_logits, full.dev_logits, atol=1e-6)


def test_run_r1_uses_dev_exception_keeps_checkpoints_and_is_idempotent(tmp_path, monkeypatch):
    import torch

    train_df = pd.DataFrame([
        {"row_id": f"train:{i}", "split": "train", "label": i % 4, "clean_tokenized_comment": f"pin tốt {i}"}
        for i in range(12)
    ])
    dev_df = pd.DataFrame([
        {"row_id": f"dev:{i}", "split": "dev", "label": i % 4, "clean_tokenized_comment": f"hàng ổn {i}"}
        for i in range(8)
    ])
    combined = pd.concat([train_df, dev_df], ignore_index=True)

    seen_calls = []

    def fake_load_benchmark(repo_dir, *, splits, reproduction):
        assert splits == ("train", "dev") and reproduction is True
        return combined.copy()

    monkeypatch.setattr(r1, "_TRAIN_ROWS", 12)
    monkeypatch.setattr(r1, "_DEV_ROWS", 8)
    monkeypatch.setattr(r1, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(r1, "verify_corpora", lambda data: None)
    monkeypatch.setattr(r1, "load_benchmark", fake_load_benchmark)
    monkeypatch.setattr(r1, "pinned_tokenizer", lambda *a, **k: (_R1FakeTokenizer(), {"synthetic": "x"}))
    monkeypatch.setattr(r1, "load_backbone", lambda *a, **k: pytest.fail("Synthetic orchestration only"))

    def fake_train(cfg, train_items, dev_items):
        seen_calls.append(cfg.seed)
        cfg.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(f"r1-seed-{cfg.seed}".encode())
        (cfg.checkpoint_dir / "epoch-01.safetensors").write_bytes(b"transient")
        logits = np.zeros((len(dev_items), 4), dtype=np.float32)
        for index, item in enumerate(dev_items):
            logits[index, item.label] = 2.0 + 0.01 * cfg.seed
        return r1.R1SeedResult(
            dev_row_ids=tuple(item.row_id for item in dev_items),
            dev_logits=logits,
            class_weights=(1.0, 1.0, 1.0, 1.0),
            best_epoch=1,
            best_dev_weighted_loss=0.35,
            epochs_run=4,
            history=(),
            checkpoint_dir=cfg.checkpoint_dir,
            runtime_seconds=1.5,
            device="cpu",
        )

    monkeypatch.setattr(r1, "train_r1_seed", fake_train)
    cfg_doc = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cfg_doc["backbones_config"] = str(Path("configs/backbones.yaml").resolve())
    cfg_path = tmp_path / "r1.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg_doc), encoding="utf-8")

    out = tmp_path / "out"
    first = r1.run_r1(cfg_path, tmp_path / "data", out)
    assert seen_calls == [42, 13, 2026]
    assert first["status"] == "complete" and first["total_fits"] == 3 and first["test_used"] is False
    assert first["design_decisions_influenced"] is False
    for seed in (42, 13, 2026):
        ckpt = out / f"jobs/N09.R1.phobert.seed{seed}/checkpoints/best.safetensors"
        assert ckpt.is_file()
        assert not (out / f"jobs/N09.R1.phobert.seed{seed}/checkpoints/epoch-01.safetensors").exists()

    # Re-running verifies without refitting.
    second = r1.run_r1(cfg_path, tmp_path / "data", out)
    assert seen_calls == [42, 13, 2026]
    assert second["dev_macro_f1_mean"] == first["dev_macro_f1_mean"]
    assert isinstance(SimpleNamespace(**second), SimpleNamespace)
