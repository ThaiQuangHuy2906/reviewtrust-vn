"""Check the D-82 bundle using authored probes, without corpus access or fitting."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from reviewtrust.models.m1_experimental import load_experimental
from reviewtrust.text.segment import Segmenter


def main() -> None:
    """Compare raw inference with the handoff reference and print only authored examples."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=Path("artifacts/experiments/m1_c_none_d82/bundle"))
    parser.add_argument("--resources", type=Path, help="Optional directory containing the pinned VnCoreNLP files.")
    args = parser.parse_args()
    reference = json.loads((Path(__file__).resolve().parents[1] /
                            "reproducibility/experiments/d82_authored_probes.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256((args.bundle / "manifest.json").read_bytes()).hexdigest()
    if digest != reference["manifest_sha256"]:
        raise ValueError("The candidate manifest differs from the D-82 handoff.")
    model = load_experimental(args.bundle)
    probes = reference["probes"]
    actual = model.predict_raw([p["text"] for p in probes], segmenter=Segmenter(resource_dir=args.resources))
    expected = np.asarray([p["probabilities"] for p in probes])
    np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)
    print(json.dumps({"status": "passed", "authored_probes": len(probes),
                      "max_abs_delta": float(np.abs(actual - expected).max()),
                      "manifest_sha256": digest}, ensure_ascii=False))


if __name__ == "__main__":
    main()
