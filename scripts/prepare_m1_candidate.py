"""D-82: prepare one isolated C_none integration bundle, with no quality evaluation."""

import argparse
import hashlib
import json
import subprocess
import sys
import warnings
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.models.m1_experimental import (
    RawM1Adapter,
    export_experimental,
    load_experimental,
    make_experimental,
)
from reviewtrust.text.segment import Segmenter
from reviewtrust.training.classical import _execution_identity, prepared_train
from reviewtrust.training.registry import code_identity
from reviewtrust.training.threading import configure_threadpools


def main() -> None:
    """Use the registered recipe once; refuse an existing output and keep corpus data private."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/experiments/m1_c_none_d82"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if (output.exists() or not output.is_relative_to(root / "artifacts/experiments")
            or subprocess.run(["git", "check-ignore", "--quiet", str(output)], check=False).returncode):
        raise ValueError("Use a new ignored experimental destination.")
    frame = prepared_train(root / "data", root / "configs/text/segmenter.yaml")
    adapter = RawM1Adapter("C", Segmenter())
    prepared = adapter.prepare(frame.review_text.tolist())
    configure_threadpools()
    started = perf_counter()
    with threadpool_limits(limits=2), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = make_experimental("C").fit(prepared, frame.label)
    if any(issubclass(w.category, ConvergenceWarning) for w in caught):
        raise ValueError("Candidate did not converge.")
    hashes = export_experimental(model, output / "bundle", policy="C")
    loaded = load_experimental(output / "bundle")
    probes = ["Pin tốt 😍", "PIN TỐT 😍", "hòa hợp &amp; sạc", "sa\u0323c tốt", "pin &eacute;", "PIN &EACUTE;"]
    expected = model.predict_proba(adapter.prepare(probes))
    actual = loaded.predict_raw(probes, segmenter=adapter.segmenter)
    np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)
    source = Path(__file__).read_bytes()
    write_once(output / "executed_prepare.py", source)
    result = {"decision": "D-82", "purpose": "integration_only_not_promoted", "rows": len(frame),
              "policy": "C", "class_weight": None, "C": 2, "seed": 42, "full_train_fits": 1,
              "calibration_applied": False, "held_out_evaluated": False,
              "iterations": model.named_steps["classifier"].n_iter_.tolist(),
              "warnings": [w.category.__name__ for w in caught], "seconds": perf_counter() - started,
              "raw_roundtrip_max_abs": float(np.abs(actual - expected).max()),
              "bundle_hashes": hashes, "code": code_identity(), "execution": _execution_identity(root),
              "runner_sha256": hashlib.sha256(source).hexdigest()}
    write_once(output / "validation.json", json_bytes(result))
    print(json.dumps({"status": "prepared", "rows": len(frame), "raw_roundtrip_max_abs": result["raw_roundtrip_max_abs"]}))


if __name__ == "__main__":
    main()
