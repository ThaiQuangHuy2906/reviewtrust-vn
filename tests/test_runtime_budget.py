"""Reject incomplete or invalid CPU evidence before deciding the I2 budget."""

import hashlib
import json

import pytest

from reviewtrust.insight.runtime import choose_runtime
from reviewtrust.insight.runtime_budget import read_runtime_budget

M4 = {"model_id": "M4", "weights_sha256": "a" * 64, "revision": "a" * 40}
M5 = {"model_id": "M5", "weights_sha256": "b" * 64, "revision": "b" * 40}
I2 = {"model_id": "I2", "weights_sha256": "c" * 64, "revision": "c" * 40}
I1_BASELINE = "d" * 64
I1 = {"model_id": "I1", "weights_sha256": "e" * 64, "baseline_sha256": I1_BASELINE}


@pytest.fixture
def measure(tmp_path):
    shared = {
        "device": "cpu", "vcpus": 2, "memory_limit_gib": 4, "torch_threads": 2, "m4": M4,
        "hardware": "synthetic host", "workload": "authored samples", "method": "synthetic measurement",
        "warmup_requests": 3, "measured_requests": 20,
    }
    endpoint = {"endpoint": "/api/v1/product/analyze", "review_count": 50}
    records = {
        "i2_latency": {**shared, **endpoint, "insight": I2, "p95_seconds": 20},
        "i2_memory": {
            **shared, "peak_rss_gib": 3.6, "simultaneously_loaded": True,
            "loaded_encoders": {"m4": M4, "m5_review": M5, "m5_description": M5, "i2": I2},
        },
        "i1_latency": {**shared, **endpoint, "insight": I1, "p95_seconds": 8},
    }

    def check(key=None, **overrides):
        if key:
            records[key].update(overrides)
        index = {"version": "n15_cpu_budget_v1", "m4": M4}
        for name, evidence in records.items():
            content = json.dumps(evidence).encode()
            filename = f"{name}.json"
            (tmp_path / filename).write_bytes(content)
            index[name] = {"path": filename, "sha256": hashlib.sha256(content).hexdigest()}
        path = tmp_path / "index.json"
        path.write_text(json.dumps(index), encoding="utf-8")
        return read_runtime_budget(
            path, i2_weights=I2["weights_sha256"], i2_revision=I2["revision"], i1_baseline=I1_BASELINE,
        )

    return check


def test_correct_boundaries_and_exceeded_budget(measure):
    result = measure()
    assert result.i2_passed is True and result.i1_latency == "passed"
    assert measure("i1_latency", p95_seconds=8.01).i1_latency == "exceeded"
    assert measure("i2_memory", peak_rss_gib=3.61).i2_passed is False


@pytest.mark.parametrize("value", [-1, 0, float("nan"), float("inf"), True, "1"])
def test_invalid_measurements_are_pending(measure, value):
    assert measure("i2_latency", p95_seconds=value).i2_passed is None
    assert measure("i2_memory", peak_rss_gib=value).i2_passed is None


def test_wrong_model_and_missing_encoder_are_pending(measure):
    assert measure("i2_latency", insight={**I2, "weights_sha256": "0" * 64}).i2_passed is None
    result = measure("i2_memory", loaded_encoders={"m4": M4, "m5_review": M5, "i2": I2})
    assert result.i2_memory == "pending" and result.i2_passed is None
    assert choose_runtime(0.7, 0.72, 0.75, i2_budget_passed=result.i2_passed).reason == "BUDGET_PENDING"
