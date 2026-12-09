"""Verify E04 Test-event statistics and leak-checked public aggregate export on synthetic data."""

import json
import math
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from statistics import mean, stdev
from typing import Any

import numpy as np
import pytest

from reviewtrust.constants import LABELS
from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import macro_f1
from reviewtrust.evaluation.stats import holm, wilson_interval
from reviewtrust.evaluation.test_event import (
    EVENT_PATH,
    VERSION,
    EventError,
    phase_registry,
    record_phase,
    summarize_event,
)
from reviewtrust.evaluation.test_event_guard import GUARD_CLASSICAL_FILES, GUARD_NEURAL_FILES
from reviewtrust.evaluation.test_event_guard_metrics import guard_saved_report
from reviewtrust.evaluation.test_event_insight import INSIGHT_CLASSICAL_FILES, INSIGHT_NEURAL_FILES
from reviewtrust.evaluation.test_event_stats import (
    PUBLIC_EXPORT_FILES,
    _fast_macro_f1,
    adjust_primary_family,
    assert_public_aggregate_safe,
    compute_e04_statistics,
    export_public_test_metrics,
    load_best_classical,
    verify_event_receipt,
)

ROOT = Path(__file__).resolve().parents[1]


def _encode_jsonl(rows: list[dict[str, Any]]) -> bytes:
    return "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows).encode("utf-8")


def _benchmark_rows(
    predictions: list[int | None],
    *,
    golds: list[int],
    clusters: list[int],
    include_proba: bool = True,
    calibrated: bool = False,
    with_eligibility: bool = False,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, (gold, pred, cluster) in enumerate(zip(golds, predictions, clusters, strict=True)):
        proba: list[float] | None = None
        if include_proba and pred is not None:
            proba = [0.05] * 4
            proba[pred] = 0.85
        record: dict[str, Any] = {
            "row_id": f"synth:test:{index}",
            "gold": gold,
            "predicted": pred,
            "probabilities": proba,
            "cluster": cluster,
            "platform": "tiki",
            "product_category": "Equipment",
            "length_words": 8,
            "train_unseen": index == 0,
            "live_version": "v1" if index % 2 == 0 else "v3",
            "same_name_overlap": index == 1,
            "corpus_gold": gold,
            "sample_weight": 1.0,
            "sv1": gold,
            "sv2": gold,
        }
        if calibrated:
            record["calibrated_probabilities"] = proba
        if with_eligibility:
            record["context_eligible"] = pred is not None
        rows.append(record)
    return rows


def _flip(golds: list[int], indices: set[int]) -> list[int]:
    return [(label + 1) % 4 if idx in indices else label for idx, label in enumerate(golds)]


def _build_synthetic_event(
    directory: Path,
    *,
    mode: str = "synthetic",
    overrides: Mapping[str, list[int | None]] | None = None,
    e03_extra: Mapping[str, Any] | None = None,
    n_clusters: int = 8,
) -> tuple[list[int], list[int], dict[str, Any]]:
    # Every cluster contains all 4 classes so every bootstrap replicate is valid.
    golds = [label for _ in range(n_clusters) for label in range(4)]
    clusters = [cluster for cluster in range(n_clusters) for _ in range(4)]
    total = len(golds)
    default_preds: dict[str, list[int | None]] = {
        "guard-benchmark.M2w.seed42.jsonl": _flip(golds, set(range(0, total, 2))),
        "guard-benchmark.M4.seed42.jsonl": list(golds),
        "guard-benchmark.M4.seed13.jsonl": _flip(golds, {0, 1}),
        "guard-benchmark.M4.seed2026.jsonl": _flip(golds, {0, 1, 2, 3}),
        "guard-benchmark.M5.seed42.jsonl": _flip(golds, {0, 4, 8, 12, 16, 20}),
        "guard-benchmark.M5.seed13.jsonl": _flip(golds, {1, 5}),
        "guard-benchmark.M5.seed2026.jsonl": _flip(golds, {2}),
        "guard-benchmark.R1.seed42.jsonl": _flip(golds, {0, 2, 4}),
        "guard-benchmark.R1.seed13.jsonl": _flip(golds, {1, 3, 5, 7, 9}),
        "guard-benchmark.R1.seed2026.jsonl": _flip(golds, {6}),
    }
    if overrides:
        default_preds.update(overrides)

    registry = phase_registry()
    identity: dict[str, object] = {
        "mode": mode,
        "version": VERSION,
        "code_commit": "a" * 40,
        "freeze_tags": {"insight-freeze": "1" * 40, "design-freeze": "2" * 40},
        "input_receipts_sha256": {"reproducibility/metrics/calibration.json": "3" * 64},
    }

    def guard_payload(name: str) -> bytes:
        preds = list(default_preds.get(name, golds))
        no_proba = ".M2." in name or ".M2w." in name
        calibrated = name.endswith((".M4.seed42.jsonl", ".M5.seed42.jsonl"))
        with_elig = ".M5." in name and any(item is None for item in preds)
        rows = _benchmark_rows(
            preds,
            golds=golds,
            clusters=clusters,
            include_proba=not no_proba,
            calibrated=calibrated,
            with_eligibility=with_elig,
        )
        if name.startswith("guard-robustness-repeated_characters."):
            rows = [row for row in rows if row["gold"] == 0]
        return _encode_jsonl(rows)

    def insight_payload(name: str) -> bytes:
        prefix = "synth:eval" if name.endswith("_viettrust_eval.jsonl") else "synth:uit"
        return _encode_jsonl([{"row_id": f"{prefix}:0", "gold_pairs": [], "predictions": []}])

    classical = {
        **{name: guard_payload(name) for name in GUARD_CLASSICAL_FILES},
        **{name: insight_payload(name) for name in INSIGHT_CLASSICAL_FILES},
    }
    neural = {
        **{name: guard_payload(name) for name in GUARD_NEURAL_FILES},
        **{name: insight_payload(name) for name in INSIGHT_NEURAL_FILES},
    }
    record_phase(directory, identity, "classical", registry, lambda: classical)
    record_phase(directory, identity, "neural", registry, lambda: neural)

    def build_replay() -> dict[str, bytes]:
        e03 = guard_saved_report(directory)
        if e03_extra:
            e03.update(e03_extra)
        return {
            "e03_guard_metrics.json": json_bytes(e03),
            "e07_insight_metrics.json": json_bytes({"status": "synthetic", "pair_micro_f1": 0.75}),
            "e08_policy_metrics.json": json_bytes({"natural_products": 30, "precision": 0.8}),
            "e09_matchgate_metrics.json": json_bytes({"frozen_runtime_mode": "display_only"}),
            "e09_matchgate_predictions.jsonl": _encode_jsonl(
                [{"item_id": 1, "match": "MATCH", "reason": "NONE", "target_type": None, "guard_route": "product"}]
            ),
        }

    record_phase(directory, identity, "replay", registry, build_replay)
    receipt = summarize_event(directory, registry)
    return golds, clusters, receipt


def test_fast_macro_f1_matches_frozen_sklearn_metric() -> None:
    rng = np.random.default_rng(7)
    for size in (4, 17, 128):
        y = rng.integers(0, 4, size=size)
        p = rng.integers(0, 4, size=size)
        assert math.isclose(_fast_macro_f1(y, p), macro_f1(y, p), rel_tol=0.0, abs_tol=1e-15)
    # Missing predicted and gold classes trigger zero_division=0 parity.
    assert _fast_macro_f1(np.array([0, 0, 1]), np.array([0, 0, 0])) == macro_f1([0, 0, 1], [0, 0, 0])


def test_compute_e04_matches_frozen_bootstrap_holm_seeds_and_wilson(tmp_path: Path) -> None:
    event_dir = tmp_path / "event"
    golds, clusters, _ = _build_synthetic_event(event_dir, mode="test")
    report = compute_e04_statistics(event_dir, replicates=2000, seed=2026, alpha=0.05)

    def read_preds(filename: str) -> list[int]:
        return [json.loads(line)["predicted"] for line in (event_dir / filename).read_text(encoding="utf-8").splitlines()]

    m2w = read_preds("guard-benchmark.M2w.seed42.jsonl")
    m4_42 = read_preds("guard-benchmark.M4.seed42.jsonl")
    m5_42 = read_preds("guard-benchmark.M5.seed42.jsonl")
    expected_c1 = paired_cluster_bootstrap(golds, m4_42, m2w, clusters, macro_f1, n=2000, seed=2026)
    expected_c2 = paired_cluster_bootstrap(golds, m5_42, m4_42, clusters, macro_f1, n=2000, seed=2026)
    assert expected_c1.p_value is not None and expected_c2.p_value is not None
    expected_holm = holm([expected_c1.p_value, expected_c2.p_value])

    c1 = report["primary_comparisons"]["C1"]
    c2 = report["primary_comparisons"]["C2"]
    assert c1["status"] == "ok" and c2["status"] == "ok"
    assert c1["valid_replicates"] == 2000 and c1["missing_class_replicates"] == 0
    assert math.isclose(c1["estimate"], expected_c1.estimate, abs_tol=1e-12)
    assert math.isclose(c1["ci95_lower"], expected_c1.ci_lower or 0.0, abs_tol=1e-12)
    assert math.isclose(c1["ci95_upper"], expected_c1.ci_upper or 0.0, abs_tol=1e-12)
    assert math.isclose(c1["p_value"], expected_c1.p_value, abs_tol=1e-12)
    assert math.isclose(c2["estimate"], expected_c2.estimate, abs_tol=1e-12)
    assert math.isclose(c2["p_value"], expected_c2.p_value, abs_tol=1e-12)
    assert math.isclose(c1["p_value_holm"], expected_holm[0], abs_tol=1e-12)
    assert math.isclose(c2["p_value_holm"], expected_holm[1], abs_tol=1e-12)
    assert c1["significant"] is (expected_holm[0] < 0.05)
    assert c2["significant"] is (expected_holm[1] < 0.05)

    for model in ("M4", "M5", "R1"):
        scores = [macro_f1(golds, read_preds(f"guard-benchmark.{model}.seed{seed}.jsonl")) for seed in (13, 42, 2026)]
        summary = report["seed_summaries"][model]["macro_f1"]
        assert summary["ddof"] == 1 and summary["n"] == 3
        assert math.isclose(summary["mean"], mean(scores), abs_tol=1e-12)
        assert math.isclose(summary["sd"], stdev(scores), abs_tol=1e-12)
    assert report["seed_summaries"]["R1"]["role"] == "extension_author_protocol_research_only"

    m5_wilson = report["per_class_recall_wilson"]["guard-benchmark.M5.seed42.jsonl"]["per_class"]
    for idx, label in enumerate(LABELS):
        tp = sum(g == idx and p == idx for g, p in zip(golds, m5_42, strict=True))
        support = sum(g == idx for g in golds)
        low, high = wilson_interval(tp, support)
        assert m5_wilson[label]["tp"] == tp and m5_wilson[label]["support"] == support
        assert math.isclose(m5_wilson[label]["recall"], tp / support, abs_tol=1e-12)
        assert math.isclose(m5_wilson[label]["ci95_lower"], low, abs_tol=1e-12)
        assert math.isclose(m5_wilson[label]["ci95_upper"], high, abs_tol=1e-12)

    assert "synth:test:0" not in json.dumps(report)


def test_adjust_primary_family_matches_hand_holm_and_preserves_family_size_when_not_estimable() -> None:
    both = adjust_primary_family(
        {
            "C1": {"status": "ok", "p_value": 0.04},
            "C2": {"status": "ok", "p_value": 0.01},
        },
        alpha=0.05,
    )
    assert math.isclose(both["C2"]["p_value_holm"], 0.02, abs_tol=1e-15)
    assert math.isclose(both["C1"]["p_value_holm"], 0.04, abs_tol=1e-15)
    assert both["C1"]["significant"] is True and both["C2"]["significant"] is True

    # Monotonicity clamp when second raw p-value is smaller than 2 * first.
    monotone = adjust_primary_family(
        {
            "C1": {"status": "ok", "p_value": 0.03},
            "C2": {"status": "ok", "p_value": 0.04},
        },
        alpha=0.05,
    )
    assert math.isclose(monotone["C1"]["p_value_holm"], 0.06, abs_tol=1e-15)
    assert math.isclose(monotone["C2"]["p_value_holm"], 0.06, abs_tol=1e-15)
    assert monotone["C1"]["significant"] is False and monotone["C2"]["significant"] is False

    # Missing hypothesis keeps m = 2 conservatively instead of shrinking denominator to 1.
    partial = adjust_primary_family(
        {
            "C1": {"status": "ok", "p_value": 0.03},
            "C2": {"status": "not_estimable", "p_value": None},
        },
        alpha=0.05,
    )
    assert math.isclose(partial["C1"]["p_value_holm"], 0.06, abs_tol=1e-15)
    assert partial["C1"]["significant"] is False
    assert partial["C2"]["p_value_holm"] is None and partial["C2"]["significant"] is None


def test_not_estimable_below_min_valid_and_excludes_ineligible_m5_rows(tmp_path: Path) -> None:
    event_dir = tmp_path / "event"
    golds = [label for _ in range(4) for label in range(4)]
    m5_preds: list[int | None] = [None, *golds[1:]]
    _build_synthetic_event(
        event_dir,
        mode="synthetic",
        n_clusters=4,
        overrides={"guard-benchmark.M5.seed42.jsonl": m5_preds},
    )
    report = compute_e04_statistics(event_dir, replicates=50, seed=2026, allow_synthetic=True)
    c2 = report["primary_comparisons"]["C2"]
    assert c2["total_rows"] == 16
    assert c2["paired_scored_rows"] == 15
    assert c2["excluded_ineligible_rows"] == 1
    assert c2["status"] == "not_estimable"
    assert c2["ci95_lower"] is None and c2["p_value"] is None and c2["p_value_holm"] is None
    assert c2["significant"] is None


def test_alignment_rejects_swapped_clusters_and_synthetic_mode_fails_closed(tmp_path: Path) -> None:
    event_dir = tmp_path / "event"
    _build_synthetic_event(event_dir, mode="synthetic", n_clusters=4)
    with pytest.raises(EventError, match="mode"):
        verify_event_receipt(event_dir, allow_synthetic=False)

    # Swap cluster labels between two rows in M5 without receipt bypass.
    m5_path = event_dir / "guard-benchmark.M5.seed42.jsonl"
    rows = [json.loads(line) for line in m5_path.read_text(encoding="utf-8").splitlines()]
    rows[0]["cluster"], rows[4]["cluster"] = rows[4]["cluster"], rows[0]["cluster"]
    m5_path.write_bytes(_encode_jsonl(rows))
    with pytest.raises(ValueError, match="align"):
        compute_e04_statistics(event_dir, replicates=10, verify_receipt=False)


def test_verify_event_receipt_detects_tampered_receipt_and_prediction(tmp_path: Path) -> None:
    event_dir = tmp_path / "event"
    _build_synthetic_event(event_dir, mode="test", n_clusters=4)
    receipt_path = event_dir / "event_receipt.json"
    original_receipt = receipt_path.read_bytes()
    tampered = json.loads(original_receipt)
    tampered["started_utc"] = "2026-01-01T00:00:00+00:00"
    receipt_path.write_bytes(json_bytes(tampered))
    with pytest.raises(EventError, match="receipt"):
        verify_event_receipt(event_dir)

    receipt_path.write_bytes(original_receipt)
    pred_path = event_dir / "guard-benchmark.M4.seed42.jsonl"
    pred_path.write_bytes(pred_path.read_bytes() + b"\n")
    with pytest.raises(EventError, match="checksum"):
        verify_event_receipt(event_dir)


def test_leak_guard_rejects_private_keys_row_ids_and_non_finite_values() -> None:
    assert_public_aggregate_safe({"macro_f1": 0.75, "nested": [{"support": 10}]}, forbidden_values={"r:1"})
    for bad in (
        {"review_text": "private content"},
        {"nested": {"Product_Key": "shop-1"}},
        {"leaked": "r:1"},
        {"embedded": "prefix (r:1) suffix"},
        {"nan_score": float("nan")},
    ):
        with pytest.raises(ValueError):
            assert_public_aggregate_safe(bad, forbidden_values={"r:1"})


def test_export_writes_six_aggregate_files_once_and_blocks_leaks(tmp_path: Path) -> None:
    event_dir = tmp_path / "event"
    out_dir = tmp_path / "public"
    _build_synthetic_event(event_dir, mode="test", n_clusters=4)
    manifest = export_public_test_metrics(event_dir, out_dir, root=ROOT, replicates=20, seed=2026)

    written = {path.name for path in out_dir.iterdir()}
    assert written == PUBLIC_EXPORT_FILES
    assert "e09_matchgate_predictions.jsonl" not in written
    assert all(not name.endswith(".jsonl") for name in written)
    assert "e09_matchgate_predictions.jsonl" in manifest["phase_files_sha256"]["replay"]
    assert set(manifest["exported_files_sha256"]) == PUBLIC_EXPORT_FILES - {"test_event_manifest.json"}
    assert load_best_classical(ROOT) == "M2w"

    # Re-exporting to the same folder must refuse without overwriting.
    with pytest.raises(FrozenArtifactError):
        export_public_test_metrics(event_dir, out_dir, root=ROOT, replicates=20, seed=2026)

    # Overlapping directories are rejected before creating files.
    with pytest.raises(EventError, match="separate"):
        export_public_test_metrics(event_dir, event_dir / "sub", replicates=20, seed=2026)

    # A leaked row_id inside a replay report aborts cleanly with zero output files written.
    leaky_event = tmp_path / "leaky"
    leaky_out = tmp_path / "leaky_out"
    _build_synthetic_event(leaky_event, mode="synthetic", n_clusters=4, e03_extra={"example": "synth:uit:0"})
    with pytest.raises(ValueError, match="private"):
        export_public_test_metrics(leaky_event, leaky_out, replicates=20, seed=2026, allow_synthetic=True)
    assert not leaky_out.exists()


def test_cli_plan_and_synthetic_export_and_production_guard(tmp_path: Path) -> None:
    script = ROOT / "scripts/export_test_metrics.py"
    plan = subprocess.run(
        [sys.executable, str(script), "--root", str(tmp_path)],
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    payload = json.loads(plan.stdout)
    assert payload["status"] == "plan"
    assert set(payload["outputs"]) == PUBLIC_EXPORT_FILES
    assert not list(tmp_path.iterdir())

    event_dir = tmp_path / "synthetic_event"
    out_dir = tmp_path / "synthetic_out"
    _build_synthetic_event(event_dir, mode="synthetic", n_clusters=4)
    run = subprocess.run(
        [
            sys.executable,
            str(script),
            "--root",
            str(tmp_path),
            "--synthetic-event",
            str(event_dir),
            "--out",
            str(out_dir),
            "--replicates",
            "20",
        ],
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    assert json.loads(run.stdout)["status"] == "exported"
    assert {path.name for path in out_dir.iterdir()} == PUBLIC_EXPORT_FILES

    blocked = subprocess.run(
        [
            sys.executable,
            str(script),
            "--root",
            str(tmp_path),
            "--synthetic-event",
            str(tmp_path / EVENT_PATH),
            "--out",
            str(tmp_path / "other"),
        ],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    assert blocked.returncode == 2

    override_blocked = subprocess.run(
        [sys.executable, str(script), "--execute", "--replicates", "10"],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    assert override_blocked.returncode == 2
