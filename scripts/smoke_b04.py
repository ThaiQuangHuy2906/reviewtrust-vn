"""Run the B04 API against a real M1 handoff and the pinned D05 segmenter."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient

from reviewtrust.serving.app import create_app
from reviewtrust.serving.bundle import load_bundle
from reviewtrust.serving.inference import InferenceService
from reviewtrust.text.segment import Segmenter


def main() -> int:
    """Check readiness, docs and direct/API parity without saving a prediction."""
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()

    bundle = load_bundle(args.bundle)
    segmenter = Segmenter()
    service = InferenceService(bundle, segmenter)
    direct = service.predict("Pin dùng ổn, giao hàng nhanh.")
    case_pairs = 0
    case_max_error = 0.0
    probes_max_error = 0.0
    with TestClient(create_app(args.bundle, bundle_mode="legacy")) as client:
        health = client.get("/healthz")
        ready = client.get("/readyz")
        model = client.get("/api/v1/model")
        docs = client.get("/docs")
        response = client.post(
            "/api/v1/analyze",
            json={"review_text": "Pin dùng ổn, giao hàng nhanh."},
        )
        if bundle.case_policy == "C":
            probes = ["sản phẩm sida", "sản phẩm cùi", "tôi bị ngu", "tôi rất ngu",
                      "Pin tốt 🔋", "sạc dùng ổn &amp;lt;"]
            for text in probes:
                pair = []
                for variant in (text, text.upper()):
                    probe = client.post("/api/v1/analyze", json={"review_text": variant})
                    if probe.status_code != 200:
                        raise RuntimeError("A C_none authored probe failed.")
                    prediction = probe.json()["prediction"]["probabilities"]
                    expected = service.predict(variant)["probabilities"]
                    if not isinstance(expected, dict):
                        raise TypeError("Invalid direct probe result.")
                    probes_max_error = max(probes_max_error, max(
                        abs(float(prediction[key]) - float(expected[key])) for key in expected
                    ))
                    pair.append(prediction)
                case_max_error = max(case_max_error, max(abs(pair[0][key] - pair[1][key]) for key in pair[0]))
                case_pairs += 1
            if case_max_error > 1e-12 or probes_max_error > 1e-12:
                raise RuntimeError("C_none authored parity or case stability failed.")
    endpoints = {
        "healthz": health.status_code,
        "readyz": ready.status_code,
        "model": model.status_code,
        "docs": docs.status_code,
        "analyze": response.status_code,
    }
    if set(endpoints.values()) != {200}:
        raise RuntimeError("A B04 smoke endpoint failed.")
    api = response.json()
    direct_values = direct["probabilities"]
    api_values = api["prediction"]["probabilities"]
    if not isinstance(direct_values, dict) or not isinstance(api_values, dict):
        raise TypeError("The smoke prediction shape is invalid.")
    max_error = max(abs(float(direct_values[key]) - float(api_values[key])) for key in direct_values)
    probability_sum = sum(float(value) for value in api_values.values())
    if max_error > 1e-12 or not math.isfinite(probability_sum) or abs(probability_sum - 1.0) > 1e-6:
        raise RuntimeError("Direct and API inference do not match.")
    model_body = model.json()
    evidence = {
        "version": "b04_smoke_v1",
        "input": "team-written synthetic sentence; no corpus row",
        "bundle_id": bundle.bundle_id,
        "manifest_sha256": hashlib.sha256((args.bundle / "manifest.json").read_bytes()).hexdigest(),
        "model_id": model_body["model_id"],
        "case_policy": model_body["case_policy"],
        "tfidf_lowercase": model_body["tfidf_lowercase"],
        "authored_case_pairs": case_pairs,
        "authored_case_max_absolute_error": case_max_error if case_pairs else None,
        "authored_direct_api_max_absolute_error": probes_max_error if case_pairs else None,
        "preprocessing": model_body["preprocessing"],
        "segmenter": model_body["segmenter"],
        "calibration_applied": model_body["calibration"]["applied"],
        "test_evaluated": model_body["test_evaluated"],
        "production_release": model_body["production_release"],
        "endpoints": endpoints,
        "probability_invariants": True,
        "direct_api_max_absolute_error": max_error,
        "prediction_values_saved": False,
    }
    output = json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.write is not None:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
