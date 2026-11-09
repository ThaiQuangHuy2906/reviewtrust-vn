"""Refit the selected M1 recipe for Minh's private G1 integration work."""

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1, load_m1
from reviewtrust.training.classical import _execution_identity, prepared_train
from reviewtrust.training.registry import code_identity
from reviewtrust.training.threading import configure_threadpools


def prepare_m1_handoff(root: Path) -> dict[str, Any]:
    """Use only Train; export arrays and check loader parity without scoring labels."""
    root = root.resolve()
    study_path = root / "reproducibility/metrics/classical_cv.json"
    study = json.loads(study_path.read_text(encoding="utf-8"))
    identity = _execution_identity(root)
    if study["identity"]["execution_identity"] != identity or study["held_out_evaluated"]:
        raise ValueError("M1 handoff requires the current verified Train-only study.")
    destination = root / "models/baseline_m1_week6"
    report_path = root / "reproducibility/week6/m1_handoff.json"
    if destination.exists() or report_path.exists():
        raise FileExistsError("M1 handoff already exists.")
    C = float(study["selected_C"]["M1"])
    frame = prepared_train(root / "data", root / "configs/text/segmenter.yaml")
    configure_threadpools()
    started = time.perf_counter()
    with threadpool_limits(limits=2):
        model = make_classical("M1", C)
        model.fit(frame, frame["label"].to_numpy())
        fit_seconds = time.perf_counter() - started
        hashes = export_m1(
            model,
            destination,
            {
                "C": C,
                "seed": 42,
                "train_rows": len(frame),
                "selection_sha256": hashlib.sha256(study_path.read_bytes()).hexdigest(),
                "execution_identity": identity,
                **code_identity(),
            },
        )
        # This checks serialization, not model quality. Do not report resubstitution metrics.
        check = frame.iloc[:64]
        expected = model.predict_proba(check)
        actual = load_m1(destination).predict_proba(check)
        np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
    report = {
        "version": "m1_handoff_v1",
        "model_id": "M1",
        "C": C,
        "seed": 42,
        "train_rows": len(frame),
        "fit_seconds": fit_seconds,
        "files": hashes,
        "artifact_directory": "models/baseline_m1_week6",
        "loader_parity_rows": len(check),
        "loader_max_absolute_error": float(np.max(np.abs(expected - actual))),
        "held_out_evaluated": False,
        "calibration_applied": False,
        "production_release": False,
        "execution_identity": identity,
        **code_identity(),
    }
    write_once(report_path, json_bytes(report))
    return report
