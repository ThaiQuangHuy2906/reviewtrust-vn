"""Export raw UIT Dev logits from completed I2 jobs."""

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import torch
from numpy.typing import NDArray

from reviewtrust.data.storage import json_bytes
from reviewtrust.insight.i2_artifact import i2_run_id
from reviewtrust.text.segment import sha256_file
from reviewtrust.training.registry import save_predictions, verify_predictions, write_matching

# Cross-device fp32 scores can differ because matrix reductions use a different order.
PROBABILITY_ATOL = 2e-5


def export_i2_job(
    run: Path, result: dict[str, Any], row_ids: Sequence[str], infer: Callable[[Path], NDArray[np.float32]],
) -> float:
    """Check the original arrays and publish a separate, repeatable logit record."""
    record = result["record"]
    run_id = i2_run_id(record["config"]["backbone"], record["config"]["learning_rate"], record["seed"])
    if record["run_id"] != run_id:
        raise ValueError("Invalid I2 result identity.")
    checkpoint = run / "jobs" / run_id / "checkpoints/best.safetensors"
    if sha256_file(checkpoint) != result["weights_sha256"]:
        raise ValueError("I2 best checkpoint differs from its recorded hash.")

    predictions = run / "predictions"
    if verify_predictions(run_id, directory=predictions) != result["prediction_sha256"]:
        raise ValueError("I2 Dev predictions differ from their recorded hashes.")
    recorded_ids = np.load(predictions / run_id / "row_ids.npy", allow_pickle=False)
    if not np.array_equal(recorded_ids, np.asarray(row_ids)):
        raise ValueError("I2 Dev row order differs from the original inference.")
    probabilities = np.load(predictions / run_id / "probabilities.npy", allow_pickle=False)

    destination = run / "dev_logits"
    existing = (destination / run_id / "manifest.json").exists()
    if existing:
        verify_predictions(run_id, directory=destination)
        exported_ids = np.load(destination / run_id / "row_ids.npy", allow_pickle=False)
        if not np.array_equal(exported_ids, recorded_ids):
            raise ValueError("Exported I2 Dev row order differs from the original.")
        logits = np.load(destination / run_id / "logits.npy", allow_pickle=False)
    else:
        logits = infer(checkpoint)
        if sha256_file(checkpoint) != result["weights_sha256"]:
            raise ValueError("I2 best checkpoint changed during inference.")
    if logits.shape != (len(row_ids), 30) or logits.dtype != np.float32 or not np.isfinite(logits).all():
        raise ValueError("Invalid I2 Dev logits.")
    reproduced = torch.from_numpy(logits).sigmoid().numpy()
    if probabilities.shape != reproduced.shape or not np.allclose(
        probabilities, reproduced, atol=PROBABILITY_ATOL, rtol=0,
    ):
        raise ValueError("I2 Dev logits do not reproduce the recorded probabilities.")
    max_error = float(np.abs(probabilities - reproduced).max())
    source = json_bytes({
        "weights_sha256": result["weights_sha256"],
        "prediction_sha256": result["prediction_sha256"],
        "probability_atol": PROBABILITY_ATOL,
    })
    receipt = destination / run_id / "source.json"
    if receipt.exists() and receipt.read_bytes() != source:
        raise ValueError("I2 logit export source differs from the recorded identity.")
    save_predictions(run_id, directory=destination, logits=logits, row_ids=recorded_ids)
    write_matching(receipt, source)
    return max_error
