"""Unit tests for the R05 scripted load-test helpers."""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location("load_test", ROOT / "scripts/load_test.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_load_test_payload_sizes_and_summary_metrics() -> None:
    mod = _load_module()
    product = mod.build_product_50_payload()
    assert len(product["reviews"]) == 50
    assert product["product"]["category"] == "Điện Thoai - Máy Tính"

    csv_lines = mod.build_batch_200_csv().decode("utf-8").strip().splitlines()
    assert len(csv_lines) == 201  # header + 200 rows

    assert mod.percentile([], 95.0) is None
    assert mod.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50.0) == 3.0
    assert mod.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 95.0) == 4.8

    summary = mod.summarize_latencies([0.2, 0.4, 0.6], Counter({200: 3, 429: 1}), 10.0)
    assert summary["total_requests"] == 4
    assert summary["ok_count"] == 3
    assert summary["p50_s"] == 0.4
    assert summary["throughput_rps"] == 0.4
    assert summary["ok_throughput_rps"] == 0.3
