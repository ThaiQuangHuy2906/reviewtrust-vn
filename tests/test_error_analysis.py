"""Synthetic unit tests for E06 post-Test error analysis."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from textwrap import dedent
from typing import Any

import pytest

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.evaluation import error_analysis
from reviewtrust.evaluation.endtoend import EvaluationReview
from reviewtrust.evaluation.error_analysis import (
    PUBLIC_OUTPUT_PATH,
    copy_containment_bucket,
    endtoend_error_analysis,
    guard_error_analysis,
    insight_error_analysis,
    length_bucket,
    run_error_analysis,
)
from reviewtrust.evaluation.test_event import EventError
from reviewtrust.evaluation.test_event_stats import assert_public_aggregate_safe
from reviewtrust.insight.lexicon import InsightPair


def _guard_row(
    row_id: str,
    *,
    gold: int,
    predicted: int,
    probs: list[float],
    platform: str = "shopee",
    category: str = "Điện Tử",
    rating: int = 5,
    length_words: int = 12,
    copy_containment: float = 0.1,
    cluster: str = "c0",
) -> dict[str, Any]:
    return {
        "row_id": row_id,
        "gold": gold,
        "predicted": predicted,
        "probabilities": probs,
        "calibrated_probabilities": probs,
        "platform": platform,
        "product_category": category,
        "rating": rating,
        "length_words": length_words,
        "length_syllables": length_words,
        "copy_containment": copy_containment,
        "cluster": cluster,
        "train_unseen": False,
    }


def _insight_row(
    row_id: str,
    *,
    gold_pairs: list[str],
    pred_pairs: list[tuple[str, int, int]],
    gold_spans: list[list[Any]],
    gold_no_spam: bool | None = True,
    clause_count: int = 2,
) -> dict[str, Any]:
    return {
        "row_id": row_id,
        "product_cluster": 0,
        "gold_no_spam": gold_no_spam,
        "gold_pairs": gold_pairs,
        "gold_spans": gold_spans,
        "invalid_gold_spans": 0,
        "text_length": 40,
        "clause_count": clause_count,
        "predictions": [
            {"pair": pair, "score": 0.9, "raw_start": start, "raw_end": end}
            for pair, start, end in pred_pairs
        ],
        "probabilities": None,
    }


def test_bucket_helpers() -> None:
    assert length_bucket(5) == "le_5"
    assert length_bucket(6) == "6_20"
    assert length_bucket(50) == "21_50"
    assert length_bucket(51) == "gt_50"
    assert copy_containment_bucket(0.0) == "zero"
    assert copy_containment_bucket(0.25) == "low_0_025"
    assert copy_containment_bucket(0.50) == "mid_025_050"
    assert copy_containment_bucket(0.80) == "high_050_080"
    assert copy_containment_bucket(0.95) == "very_high_gt_080"


def test_guard_error_analysis_disagreements_slices_and_rq3c() -> None:
    m4 = [
        _guard_row("r1", gold=0, predicted=0, probs=[0.92, 0.03, 0.03, 0.02], platform="shopee", copy_containment=0.0),
        _guard_row("r2", gold=1, predicted=0, probs=[0.85, 0.10, 0.03, 0.02], platform="tiki", length_words=4, rating=4),
        _guard_row("r3", gold=2, predicted=2, probs=[0.05, 0.05, 0.85, 0.05], platform="shopee", copy_containment=0.6),
        _guard_row("r4", gold=3, predicted=3, probs=[0.05, 0.05, 0.05, 0.85], platform="tiki", length_words=35),
    ]
    m5 = [
        _guard_row("r1", gold=0, predicted=0, probs=[0.90, 0.04, 0.03, 0.03], platform="shopee", copy_containment=0.0),
        _guard_row("r2", gold=1, predicted=1, probs=[0.10, 0.80, 0.05, 0.05], platform="tiki", length_words=4, rating=4),
        _guard_row("r3", gold=2, predicted=0, probs=[0.70, 0.05, 0.20, 0.05], platform="shopee", copy_containment=0.6),
        _guard_row("r4", gold=3, predicted=3, probs=[0.05, 0.05, 0.05, 0.85], platform="tiki", length_words=35),
    ]
    m2w = [
        _guard_row("r1", gold=0, predicted=0, probs=[0.80, 0.10, 0.05, 0.05], platform="shopee", copy_containment=0.0),
        _guard_row("r2", gold=1, predicted=0, probs=[0.75, 0.15, 0.05, 0.05], platform="tiki", length_words=4, rating=4),
        _guard_row("r3", gold=2, predicted=0, probs=[0.65, 0.10, 0.20, 0.05], platform="shopee", copy_containment=0.6),
        _guard_row("r4", gold=3, predicted=0, probs=[0.60, 0.10, 0.10, 0.20], platform="tiki", length_words=35),
    ]
    anchor = [
        {
            **_guard_row("a1", gold=0, predicted=0, probs=[0.9, 0.05, 0.03, 0.02]),
            "corpus_gold": 0,
            "sv1": 0,
            "sv2": 0,
        },
        {
            **_guard_row("a2", gold=2, predicted=0, probs=[0.8, 0.05, 0.1, 0.05]),
            "corpus_gold": 0,
            "sv1": 2,
            "sv2": 0,
        },
    ]
    live = [
        {
            **_guard_row("l1", gold=0, predicted=0, probs=[0.9, 0.04, 0.03, 0.03]),
            "live_version": "v1",
            "sv1": 0,
            "sv2": 0,
            "same_name_overlap": False,
        },
        {
            **_guard_row("l2", gold=3, predicted=0, probs=[0.7, 0.1, 0.1, 0.1]),
            "live_version": "v1",
            "sv1": 3,
            "sv2": 0,
            "same_name_overlap": True,
        },
    ]

    result = guard_error_analysis({"M4": m4, "M5": m5, "M2w": m2w}, anchor, live)
    assert result["benchmark"]["M4"]["error_count"] == 1
    top_m4_err = result["benchmark"]["M4"]["off_diagonal"][0]
    assert (top_m4_err["gold"], top_m4_err["predicted"], top_m4_err["count"]) == ("SPAM-1", "NO-SPAM", 1)
    assert top_m4_err["high_conf_ge_080_count"] == 1

    dis = result["model_disagreements"]["M4_vs_M5"]
    assert dis["a_correct_b_wrong"]["count"] == 1
    assert dis["b_correct_a_wrong"]["count"] == 1
    assert set(result["slices"]) == {"platform", "product_category", "length_words", "rating", "copy_containment"}
    assert result["rq3c_live_and_anchor"]["descriptive_only"] is True
    assert result["rq3c_live_and_anchor"]["anchor"]["by_team_corpus_agreement"]["team_differs_corpus"]["vs_team_gold"]["rows"] == 1
    assert_public_aggregate_safe(result, forbidden_values={"r1", "r2", "r3", "r4", "a1", "a2", "l1", "l2", "c0"})


def test_insight_error_analysis_taxonomy_and_shift() -> None:
    uit_rows = [
        _insight_row(
            "uit:1",
            gold_pairs=["BATTERY#POSITIVE", "CAMERA#NEGATIVE"],
            pred_pairs=[("BATTERY#POSITIVE", 0, 10), ("CAMERA#POSITIVE", 12, 20)],
            gold_spans=[[0, 10, "BATTERY#POSITIVE"], [12, 20, "CAMERA#NEGATIVE"]],
            gold_no_spam=None,
            clause_count=2,
        ),
    ]
    eval_rows = [
        _insight_row(
            "ev:1",
            gold_pairs=["BATTERY#POSITIVE", "PRICE#NEGATIVE"],
            pred_pairs=[("BATTERY#POSITIVE", 25, 35), ("CAMERA#POSITIVE", 0, 8)],
            gold_spans=[[0, 10, "BATTERY#POSITIVE"], [11, 20, "PRICE#NEGATIVE"]],
            gold_no_spam=True,
            clause_count=2,
        ),
        _insight_row(
            "ev:2",
            gold_pairs=["GENERAL#POSITIVE"],
            pred_pairs=[("GENERAL#POSITIVE", 0, 10)],
            gold_spans=[[0, 10, "GENERAL#POSITIVE"]],
            gold_no_spam=False,
            clause_count=1,
        ),
    ]
    uit_map = {"I2": uit_rows, "I1": uit_rows, "I0": uit_rows}
    eval_map = {"I2": eval_rows, "I1": eval_rows, "I0": eval_rows}
    res = insight_error_analysis(uit_map, eval_map)
    uit_tax = res["models"]["I2"]["uit_test"]["error_taxonomy"]
    assert uit_tax["wrong_polarity_fn"] == 1
    assert uit_tax["wrong_polarity_fp"] == 1
    assert uit_tax["missing_aspect_fn"] == 0

    ev_rep = res["models"]["I2"]["viettrust_eval_primary_no_spam"]
    assert ev_rep["rows"] == 1
    assert ev_rep["error_taxonomy"]["missing_aspect_fn"] == 1
    assert ev_rep["error_taxonomy"]["spurious_aspect_fp"] == 1
    assert ev_rep["evidence"]["misses"] == 1
    assert_public_aggregate_safe(res, forbidden_values={"uit:1", "ev:1", "ev:2"})


def test_endtoend_error_analysis_unsupported_causes_and_contamination() -> None:
    p_no = (0.90, 0.04, 0.03, 0.03)
    p_spam = (0.05, 0.05, 0.85, 0.05)

    reviews = [
        # Supported claim BATTERY#POSITIVE (2 NO-SPAM gold + pred)
        EvaluationReview(
            "r1", "pin tot", p_no,
            (InsightPair("BATTERY#POSITIVE", 0.9, 0, 7), InsightPair("PRICE#POSITIVE", 0.8, 0, 7)),
            "NO-SPAM", (InsightPair("BATTERY#POSITIVE", 1.0, 0, 7), InsightPair("PRICE#POSITIVE", 1.0, 0, 7)), "MATCH",
        ),
        EvaluationReview(
            "r2", "pin ben", p_no,
            (InsightPair("BATTERY#POSITIVE", 0.9, 0, 7), InsightPair("CAMERA#POSITIVE", 0.8, 0, 7)),
            "NO-SPAM", (InsightPair("BATTERY#POSITIVE", 1.0, 0, 7),), "MATCH",
        ),
        # Spam review routed into product bucket -> pushes PRICE#POSITIVE (gold_no_spam=1 -> m_min boundary guard!)
        EvaluationReview(
            "r3", "spam gia re", p_no,
            (InsightPair("PRICE#POSITIVE", 0.85, 0, 11), InsightPair("CAMERA#POSITIVE", 0.85, 0, 11)),
            "SPAM-2", (InsightPair("PRICE#POSITIVE", 1.0, 0, 11),), "MATCH",
        ),
        # NO-SPAM review missed by guard -> causes missed claim SCREEN#NEGATIVE
        EvaluationReview(
            "r4", "man hinh xau", p_spam,
            (InsightPair("SCREEN#NEGATIVE", 0.9, 0, 12),),
            "NO-SPAM", (InsightPair("SCREEN#NEGATIVE", 1.0, 0, 12),), "MATCH",
        ),
        EvaluationReview(
            "r5", "man hinh toi", p_no,
            (InsightPair("SCREEN#NEGATIVE", 0.9, 0, 12),),
            "NO-SPAM", (InsightPair("SCREEN#NEGATIVE", 1.0, 0, 12),), "MATCH",
        ),
    ]
    match_rows = [
        {"item_id": 1, "swap": False, "gold": "MATCH", "match": "MISMATCH", "reason": "OTHER_PRODUCT_TYPE", "target_type": "laptop", "guard_route": "product", "same_type": None},
        {"item_id": 2, "swap": True, "gold": "MISMATCH", "match": "UNCLEAR", "reason": "NO_MISMATCH_SIGNAL", "target_type": "điện thoại", "guard_route": "product", "same_type": False},
    ]

    public, private = endtoend_error_analysis({"10": reviews}, match_rows, m_min=2)
    audit = public["p1_claim_audit"]
    assert audit["unsupported_claims_count"] == 2
    by_pair = {item["pair"]: item["root_cause"] for item in audit["unsupported_claims"]}
    assert by_pair["PRICE#POSITIVE"] == "m_min_boundary_guard"
    assert by_pair["CAMERA#POSITIVE"] == "guard_and_aspect"
    assert audit["missed_reference_claims_count"] == 1
    assert audit["missed_root_causes"]["guard_overfilter"] == 1

    contam = public["p1_contamination_audit"]
    assert contam["contaminated_count"] == 2
    assert contam["by_gold_spam"]["SPAM-2"] == 2

    mg = public["matchgate_error_audit"]
    assert mg["natural_false_rejections"] == 1
    assert mg["swap_false_negatives"] == 1
    assert len(private["unsupported_claims"]) == 2
    assert_public_aggregate_safe(public, forbidden_values={"r1", "r2", "r3", "r4", "r5"})


def test_run_error_analysis_rejects_missing_or_tampered_receipt(tmp_path: Path) -> None:
    fake_event = tmp_path / "event"
    fake_event.mkdir()
    (fake_event / "event.json").write_text(json.dumps({"version": "bad"}), encoding="utf-8")
    with pytest.raises(EventError):
        run_error_analysis(tmp_path, fake_event, output_path=tmp_path / "out.json", allow_synthetic=True)


@pytest.mark.parametrize("destination", ["public", "private", "ancestor", "alias"])
def test_e06_rejects_overlapping_destinations_before_receipt_access(tmp_path, monkeypatch, destination):
    root = tmp_path / "checkout"
    event = root / "artifacts/predictions/test_event"
    output = root / "replay.json"
    private = root / "artifacts/e06/cases.json"
    if destination == "public":
        output = event / "report.json"
    elif destination == "private":
        private = event / "cases.json"
    elif destination == "ancestor":
        output = private.parent
    else:
        output = private

    def forbid_receipt(*_args, **_kwargs):
        pytest.fail("Overlapping E06 destinations reached the event receipt reader.")

    monkeypatch.setattr(error_analysis, "verify_event_receipt", forbid_receipt)
    with pytest.raises(EventError, match="separate"):
        run_error_analysis(root, event, output_path=output, private_cases_path=private, overwrite=True)


@pytest.mark.parametrize("destination", ["canonical", "published", "private", "hardlink"])
def test_e06_rejects_existing_protected_outputs_before_receipt_access(tmp_path, monkeypatch, destination):
    root = tmp_path / "checkout"
    event = root / "artifacts/predictions/test_event"
    output = root / "replay.json"
    private = None
    canonical = root / PUBLIC_OUTPUT_PATH
    protected = {
        "canonical": canonical,
        "published": canonical.with_name("prior_aggregate.json"),
        "private": root / "artifacts/e06/cases.json",
        "hardlink": canonical,
    }[destination]
    protected.parent.mkdir(parents=True)
    existing = b"synthetic preserved evidence\n"
    protected.write_bytes(existing)
    if destination == "private":
        private = protected
    elif destination == "hardlink":
        output.hardlink_to(protected)
    else:
        output = protected

    def forbid_receipt(*_args, **_kwargs):
        pytest.fail("An existing protected output reached the event receipt reader.")

    monkeypatch.setattr(error_analysis, "verify_event_receipt", forbid_receipt)
    with pytest.raises(FrozenArtifactError, match="already exists"):
        run_error_analysis(root, event, output_path=output, private_cases_path=private, overwrite=True)
    assert protected.read_bytes() == existing


@pytest.mark.parametrize(("relative", "existing"), [
    ("docs/reports/E06_ERROR_ANALYSIS_VI.md", b"# Synthetic approved report\n"),
    ("docs/reports/model_report/02-model-report.pdf", b"%PDF-1.7 synthetic\n"),
    ("unrelated.json", b'{"task":"E06","version":"e06_error_analysis_v1"}\n'),
])
def test_e06_overwrite_rejects_existing_non_replay_files(tmp_path, monkeypatch, relative, existing):
    root = tmp_path / "checkout"
    output = root / relative
    output.parent.mkdir(parents=True)
    output.write_bytes(existing)

    def forbid_receipt(*_args, **_kwargs):
        pytest.fail("An existing non-replay file reached the event receipt reader.")

    monkeypatch.setattr(error_analysis, "verify_event_receipt", forbid_receipt)
    with pytest.raises(FrozenArtifactError, match="existing E06 replay"):
        run_error_analysis(root, root / "event", output_path=output, allow_synthetic=True, overwrite=True)
    assert output.read_bytes() == existing


def _saved_replay(receipt_sha256: str) -> bytes:
    return json.dumps({
        "version": error_analysis.ERROR_ANALYSIS_VERSION,
        "task": "E06",
        "event_mode": "synthetic",
        "code_commit": None,
        "event_receipt_sha256": receipt_sha256,
        "input_files_sha256": {"guard-benchmark.M4.seed42.jsonl": "b" * 64},
        "guard": {},
        "insight": {},
        "endtoend": {},
    }).encode("utf-8")


def test_e06_overwrite_preserves_replay_for_another_event(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    output = tmp_path / "independent-replay.json"
    prior = _saved_replay("a" * 64)
    output.write_bytes(prior)
    monkeypatch.setattr(error_analysis, "verify_event_receipt", lambda *_args, **_kwargs: ({"identity": {}}, "c" * 64))

    def forbid_rows(*_args, **_kwargs):
        pytest.fail("A replay assigned to another event reached the row reader.")

    monkeypatch.setattr(error_analysis, "_read_rows", forbid_rows)
    with pytest.raises(FrozenArtifactError, match="different Test event"):
        run_error_analysis(root, root / "event", output_path=output, allow_synthetic=True, overwrite=True)
    assert output.read_bytes() == prior


def test_e06_allows_explicit_alternate_replay_destination(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    output = tmp_path / "independent-replay.json"
    prior = _saved_replay("a" * 64)
    output.write_bytes(prior)
    event = root / "artifacts/predictions/test_event"

    def verify_receipt(event_path, *, allow_synthetic):
        assert event_path == event
        assert allow_synthetic is True
        return {"identity": {}}, "a" * 64

    def stop_before_rows(*_args, **_kwargs):
        raise RuntimeError("Synthetic replay stops before data access.")

    monkeypatch.setattr(error_analysis, "verify_event_receipt", verify_receipt)
    monkeypatch.setattr(error_analysis, "_read_rows", stop_before_rows)
    with pytest.raises(RuntimeError, match="Synthetic replay stops"):
        run_error_analysis(root, event, output_path=output, allow_synthetic=True, overwrite=True)
    assert output.read_bytes() == prior


@pytest.mark.parametrize("existing_output", [False, True])
def test_e06_private_preparation_failure_preserves_outputs(tmp_path, monkeypatch, existing_output):
    root = tmp_path / "checkout"
    event = root / "event"
    event.mkdir(parents=True)
    for _, prefix in error_analysis.INSIGHT_MODELS:
        for suffix in ("uit", "viettrust_eval"):
            (event / f"{prefix}_{suffix}.jsonl").touch()
    output = root / "independent-replay.json"
    private = root / "artifacts/e06/cases.json"
    receipt_hash = "a" * 64
    prior = _saved_replay(receipt_hash)
    if existing_output:
        output.write_bytes(prior)

    monkeypatch.setattr(error_analysis, "verify_event_receipt", lambda *_args, **_kwargs: (
        {"identity": {"mode": "synthetic", "code_commit": None}}, receipt_hash,
    ))
    monkeypatch.setattr(error_analysis, "_read_rows", lambda _path: [])
    monkeypatch.setattr(error_analysis, "guard_error_analysis", lambda *_args: {})
    monkeypatch.setattr(error_analysis, "insight_error_analysis", lambda *_args: {})
    monkeypatch.setattr(error_analysis, "_load_products_and_matchgate", lambda *_args: ({}, [], {}))
    monkeypatch.setattr(error_analysis, "endtoend_error_analysis", lambda *_args: ({}, {}))
    monkeypatch.setattr(error_analysis, "fingerprint", lambda _path: "b" * 64)

    def missing_private_source(*_args):
        raise FileNotFoundError("Synthetic private source is unavailable.")

    monkeypatch.setattr(error_analysis, "_build_private_candidates", missing_private_source)
    with pytest.raises(FileNotFoundError, match="Synthetic private source"):
        run_error_analysis(
            root, event, output_path=output, private_cases_path=private, allow_synthetic=True, overwrite=True,
        )
    assert not private.exists()
    if existing_output:
        assert output.read_bytes() == prior
    else:
        assert not output.exists()


def test_e06_cli_reports_unicode_path_after_export(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts/run_error_analysis.py"
    output = tmp_path / "kết quả.json"
    bootstrap = dedent("""
        import runpy
        import sys
        from pathlib import Path
        from unittest.mock import patch

        script, output = sys.argv[1:]
        sys.path.insert(0, str(Path(script).parents[1] / "src"))
        from reviewtrust.evaluation import error_analysis

        def export_synthetic(*_args, output_path, **_kwargs):
            output_path.write_bytes(b"{}")
            return {"status": "exported", "output": str(output_path)}

        sys.stdout.reconfigure(encoding="ascii")
        sys.stderr.reconfigure(encoding="ascii")
        sys.argv = [script, "--execute", "--out", output]
        with patch.object(error_analysis, "run_error_analysis", export_synthetic):
            runpy.run_path(script, run_name="__main__")
    """)
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", bootstrap, str(script), str(output)],
        capture_output=True, encoding="utf-8", check=False,
    )
    assert output.read_bytes() == b"{}"
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"status": "exported", "output": str(output)}
