"""Keep legacy probabilities intact when exporting raw I2 logits."""

from unittest.mock import Mock

import numpy as np
import pytest
import torch

from reviewtrust.insight.i2_artifact import i2_run_id
from reviewtrust.insight.i2_logit_export import export_i2_job
from reviewtrust.text.segment import sha256_file
from reviewtrust.training.registry import save_predictions, verify_predictions


def test_logit_export_validates_rows_and_scores_and_is_repeatable(tmp_path):
    run_id = i2_run_id("phobert", 2e-5, 42)
    checkpoint = tmp_path / "jobs" / run_id / "checkpoints/best.safetensors"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_bytes(b"synthetic checkpoint")
    row_ids = ["synthetic:0", "synthetic:1"]
    logits = np.arange(-30, 30, dtype=np.float32).reshape(2, 30) / 4
    hashes = save_predictions(
        run_id, directory=tmp_path / "predictions",
        row_ids=row_ids, probabilities=torch.from_numpy(logits).sigmoid().numpy().astype(np.float64),
    )
    result = {
        "record": {"run_id": run_id, "seed": 42, "config": {"backbone": "phobert", "learning_rate": 2e-5}},
        "weights_sha256": sha256_file(checkpoint), "prediction_sha256": hashes,
    }
    infer = Mock(return_value=logits)
    with pytest.raises(ValueError, match="row order"):
        export_i2_job(tmp_path, result, row_ids[::-1], infer)
    with pytest.raises(ValueError, match="probabilities"):
        export_i2_job(tmp_path, result, row_ids, lambda _: -logits)
    assert export_i2_job(tmp_path, result, row_ids, infer) == 0
    assert export_i2_job(tmp_path, result, row_ids, infer) == 0
    infer.assert_called_once_with(checkpoint)
    assert verify_predictions(run_id, directory=tmp_path / "predictions") == hashes
    np.testing.assert_array_equal(
        np.load(tmp_path / "dev_logits" / run_id / "logits.npy", allow_pickle=False), logits,
    )
    checkpoint.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checkpoint"):
        export_i2_job(tmp_path, result, row_ids, infer)
