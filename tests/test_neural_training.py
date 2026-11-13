"""Fold-local training, epoch checkpoints and deterministic CPU continuation."""

from dataclasses import replace

import numpy as np
import pytest


def examples(prefix, size, *, labels=True):
    from reviewtrust.training.neural import NeuralExample

    return [NeuralExample(
        row_id=f"{prefix}:{i}", input_ids=(0, 4 + i % 4, 5, 2),
        special_tokens_mask=(1, 0, 0, 1), label=i % 4 if labels else None,
    ) for i in range(size)]


def factory():
    from test_neural import tiny_encoder

    from reviewtrust.models.neural import M4Model

    return M4Model(tiny_encoder())


def config(path):
    from reviewtrust.training.neural import NeuralTrainConfig

    return NeuralTrainConfig(
        model_factory=factory, checkpoint_dir=path, learning_rate=1e-4,
        max_epochs=3, batch_size=4, gradient_accumulation_steps=4,
        pad_token_id=1, model_identity="tiny-random-roberta-M4-v1", resume=True,
    )


def test_resume_reproduces_continuous_cpu_training(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.training.neural import train_fold

    torch.set_num_threads(1)
    fit, stop, score = examples("fit", 20), examples("stop", 4), examples("score", 5, labels=False)
    continuous = train_fold(config(tmp_path / "continuous"), fit, stop, score)
    partial_cfg = replace(config(tmp_path / "resumed"), stop_after_epoch=1)
    partial = train_fold(partial_cfg, fit, stop, score)
    assert partial.epochs_run == 1
    resumed = train_fold(replace(partial_cfg, stop_after_epoch=None), fit, stop, score)
    assert resumed.best_epoch == continuous.best_epoch
    assert resumed.best_stop_nll == continuous.best_stop_nll
    assert np.array_equal(resumed.score_logits, continuous.score_logits)
    assert resumed.score_row_ids == tuple(item.row_id for item in score)
    assert len(list((tmp_path / "resumed").glob("epoch-*.safetensors"))) == resumed.epochs_run
    assert (tmp_path / "resumed" / "best.safetensors").is_file()
    assert all(item.optimizer_steps == 2 for item in resumed.history)


def test_score_labels_cannot_change_training_or_checkpoint_selection(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.training.neural import train_fold

    torch.set_num_threads(1)
    cfg = replace(config(tmp_path / "first"), max_epochs=1, loss_id="L2")
    fit, stop, score = examples("fit", 16), examples("stop", 4), examples("score", 4)
    first = train_fold(cfg, fit, stop, score)
    changed = [replace(item, label=(item.label + 1) % 4) for item in score]
    second = train_fold(replace(cfg, checkpoint_dir=tmp_path / "second"), fit, stop, changed)
    assert first.best_stop_nll == second.best_stop_nll
    assert np.array_equal(first.score_logits, second.score_logits)


def test_training_rejects_overlap_bad_effective_batch_and_changed_resume(tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.training.neural import train_fold

    cfg = config(tmp_path)
    fit, stop, score = examples("fit", 16), examples("stop", 4), examples("score", 4)
    with pytest.raises(ValueError, match="disjoint"):
        train_fold(cfg, fit, stop, fit[:4])
    with pytest.raises(ValueError, match="16"):
        train_fold(replace(cfg, batch_size=8), fit, stop, score)
    grouped = [replace(item, product_group="same") for item in fit]
    with pytest.raises(ValueError, match="group"):
        train_fold(replace(cfg, grouped=True), grouped, stop, score)
    train_fold(replace(cfg, stop_after_epoch=1), fit, stop, score)
    with pytest.raises(ValueError, match="Resume config"):
        train_fold(replace(cfg, learning_rate=2e-4), fit, stop, score)
    with pytest.raises(ValueError, match="Resume config"):
        train_fold(replace(cfg, model_identity="other-same-shape-model"), fit, stop, score)


def test_dynamic_padding_and_invalid_boundaries():
    torch = pytest.importorskip("torch")
    from reviewtrust.training.neural import NeuralCollator, NeuralExample

    first = examples("fit", 1)[0]
    short = NeuralExample("fit:1", (0, 4, 2), (1, 0, 1), 0)
    batch = NeuralCollator(pad_token_id=7)([first, short])
    assert batch["input_ids"].tolist()[-1] == [0, 4, 2, 7]
    assert batch["attention_mask"].tolist()[-1] == [1, 1, 1, 0]
    assert batch["special_tokens_mask"].tolist()[-1] == [1, 0, 1, 1]
    assert batch["labels"].dtype == torch.long
    with pytest.raises(ValueError, match="256"):
        NeuralCollator(pad_token_id=1)([replace(first, input_ids=(4,) * 257)])
    with pytest.raises(ValueError, match="content"):
        NeuralCollator(pad_token_id=1)([replace(first, input_ids=(0, 2), special_tokens_mask=(1, 1))])


def test_weight_decay_excludes_layernorm_and_bias():
    torch = pytest.importorskip("torch")
    from reviewtrust.training.neural import adamw_parameter_groups

    model = torch.nn.Sequential(torch.nn.Linear(4, 4), torch.nn.LayerNorm(4))
    groups = adamw_parameter_groups(model)
    decayed = {id(parameter) for group in groups if group["weight_decay"] for parameter in group["params"]}
    assert decayed == {id(model[0].weight)}


def test_timing_uses_actual_device_and_measured_epoch(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.training.timing import measure_fold_epoch

    torch.set_num_threads(1)
    result = measure_fold_epoch(
        config(tmp_path / "timing"), examples("fit", 16), examples("stop", 4),
    )
    assert result.device == "cpu" and result.gpu_name is None
    assert result.epoch_seconds > 0 and result.fit_rows == 16
    assert result.epoch_hours == result.epoch_seconds / 3600


def test_patience_and_stop_nll_use_unadjusted_unweighted_logits(tmp_path):
    torch = pytest.importorskip("torch")
    from reviewtrust.training.neural import train_fold

    class FixedLogits(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.anchor = torch.nn.Parameter(torch.tensor(0.0))

        def forward(self, input_ids, attention_mask, special_tokens_mask):
            return torch.tensor([0.2, -0.4, 0.7, -0.1]).repeat(len(input_ids), 1) + self.anchor * 0

    fit = examples("fit", 16)
    imbalanced = [0] * 8 + [1] * 4 + [2] * 2 + [3] * 2
    fit = [replace(item, label=imbalanced[index]) for index, item in enumerate(fit)]
    stop = [replace(item, label=3) for item in examples("stop", 4)]
    cfg = replace(config(tmp_path), model_factory=FixedLogits, max_epochs=10, loss_id="L2")
    result = train_fold(cfg, fit, stop, examples("score", 4))
    expected = torch.nn.functional.cross_entropy(torch.tensor([[0.2, -0.4, 0.7, -0.1]]), torch.tensor([3]))
    assert result.best_epoch == 1 and result.epochs_run == 3
    assert result.best_stop_nll == pytest.approx(expected.item())
    # An interrupted transaction's newer best file must not override latest.json.
    (tmp_path / "best.safetensors").write_bytes(b"interrupted private best export")
    resumed = train_fold(cfg, fit, stop, examples("score", 4))
    assert np.array_equal(resumed.score_logits, result.score_logits)


def test_i2_trainer_uses_30_binary_targets(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from test_neural import tiny_encoder

    from reviewtrust.models.neural import InsightModel
    from reviewtrust.training.neural import train_fold

    torch.set_num_threads(1)
    fit = [replace(item, label=tuple(float(i % 3 == 0) for i in range(30))) for item in examples("fit", 16)]
    stop = [replace(item, label=tuple(0.0 for _ in range(30))) for item in examples("stop", 4)]
    cfg = replace(config(tmp_path), model_factory=lambda: InsightModel(tiny_encoder()), task="insight", max_epochs=1)
    result = train_fold(cfg, fit, stop, examples("score", 4, labels=False))
    assert result.score_logits.shape == (4, 30)
    assert np.isfinite(result.score_logits).all()
    assert result.best_stop_nll > 0


def test_bounded_checkpoints_preserve_exact_resume(tmp_path):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.training.neural import train_fold

    torch.set_num_threads(1)
    fit, stop, score = examples("fit", 20), examples("stop", 4), examples("score", 5, labels=False)
    complete = train_fold(config(tmp_path / "all"), fit, stop, score)
    cfg = replace(config(tmp_path / "bounded"), checkpoint_retention="latest_best", stop_after_epoch=2)
    train_fold(cfg, fit, stop, score)
    resumed = train_fold(replace(cfg, stop_after_epoch=None), fit, stop, score)
    assert resumed.best_epoch == complete.best_epoch
    assert np.array_equal(resumed.score_logits, complete.score_logits)
    assert len(list((tmp_path / "bounded").glob("trainer-*.pt"))) == 1
    assert 1 <= len(list((tmp_path / "bounded").glob("epoch-*.safetensors"))) <= 2
    assert len(list((tmp_path / "all").glob("trainer-*.pt"))) == complete.epochs_run
