"""Unit and API tests for R02 word-mask occlusion (/api/v1/explain) and /api/v1/model card."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient
from transformers import AutoModel, BertConfig, BertTokenizer

import reviewtrust.serving.app as app_module
from reviewtrust.constants import LABELS
from reviewtrust.explain.occlusion import (
    EXPLANATION_METHOD,
    MAX_EVALUATED_WORDS,
    build_masked_examples,
    build_prepared_review,
    explain_word_occlusion,
    explanation_target,
)
from reviewtrust.models.backbones import EncodedInput, TokenizerAdapter
from reviewtrust.models.neural import M4Model
from reviewtrust.serving import release_bundle as bundle_mod
from reviewtrust.serving.model_card import LIMITATIONS_VI, build_neural_model_card
from reviewtrust.training.calibration_run import predict_logits_fp32
from reviewtrust.training.neural import NeuralExample

ROOT = Path(__file__).resolve().parents[1]


class _FakeLegacySegmenter:
    def __init__(self) -> None:
        self.config = {"version": "segmenter_v2"}

    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        return text


def _make_encoded(
    word_subwords: list[tuple[int, tuple[int, ...]]],
    *,
    truncated: bool = False,
) -> EncodedInput:
    input_ids: list[int] = [2]  # [CLS]
    word_ids: list[int | None] = [None]
    special: list[int] = [1]
    for wid, toks in word_subwords:
        for tok in toks:
            input_ids.append(tok)
            word_ids.append(wid)
            special.append(0)
    input_ids.append(3)  # [SEP]
    word_ids.append(None)
    special.append(1)
    return EncodedInput(
        input_ids=tuple(input_ids),
        attention_mask=tuple(1 for _ in input_ids),
        word_ids=tuple(word_ids),
        special_tokens_mask=tuple(special),
        truncated=truncated,
        warnings=("REVIEW_TRUNCATED",) if truncated else (),
    )


def test_whole_word_masking_multi_subword_noncontiguous_and_truncated() -> None:
    units = ("giao_hàng", "@@", "rất", "nhanh", "bị_cắt")
    # Word 0 has 2 subwords, word 1 dropped, word 2 has 1 subword, word 3 has 3 subwords; word 4 truncated.
    encoded = _make_encoded([(0, (10, 11)), (2, (12,)), (3, (13, 14, 15))], truncated=True)
    prepared = build_prepared_review(units, encoded)
    assert prepared.eligible_word_indices == (0, 2, 3)
    assert prepared.display_units == ("giao_hàng", "@@", "rất", "nhanh")
    assert prepared.display_text == "giao_hàng @@ rất nhanh"
    assert prepared.display_text.split() == list(prepared.display_units)

    with pytest.raises(ValueError, match="non-empty whitespace-free"):
        build_prepared_review(("giao_hàng", "", "rất", "nhanh"), encoded)

    masked = build_masked_examples(encoded, [0, 3], mask_token_id=4)
    assert masked[0].input_ids == (2, 4, 4, 12, 13, 14, 15, 3)
    assert masked[0].special_tokens_mask == encoded.special_tokens_mask
    assert masked[1].input_ids == (2, 10, 11, 12, 4, 4, 4, 3)
    assert masked[1].special_tokens_mask == encoded.special_tokens_mask


@pytest.mark.parametrize(
    ("probs", "label", "state", "expected_target", "expected_prob"),
    [
        (np.array([0.70, 0.10, 0.10, 0.10]), "NO-SPAM", "NO_SPAM_TOP", "NO-SPAM", 0.70),
        (np.array([0.15, 0.05, 0.72, 0.08]), "SPAM-2", "SPAM_TOP", "SPAM-2", 0.72),
        (np.array([0.40, 0.25, 0.20, 0.15]), "NO-SPAM", "MIXED_EVIDENCE", "ANY-SPAM", 0.60),
    ],
)
def test_explanation_target_matches_all_three_decision_states(
    probs: np.ndarray,
    label: str,
    state: str,
    expected_target: str,
    expected_prob: float,
) -> None:
    target, baseline_prob = explanation_target(probs, label, state)
    assert target == expected_target
    assert baseline_prob == pytest.approx(expected_prob, abs=1e-12)


def test_occlusion_delta_signs_fixed_target_top5_zero_drop_and_tiebreak() -> None:
    units = tuple(f"w{i}" for i in range(8))
    encoded = _make_encoded([(i, (10 + i,)) for i in range(8)])
    prepared = build_prepared_review(units, encoded)
    # MIXED_EVIDENCE: target is ANY-SPAM = 1 - p_NO = 0.60
    baseline_probs = np.array([0.40, 0.25, 0.20, 0.15], dtype=np.float64)

    # Map masked word index -> logits whose softmax(T=1) yields known p_NO (even when argmax flips!).
    p_no_by_word = {
        0: 0.90,  # ANY-SPAM = 0.10 -> delta = +0.50 (argmax flips to NO-SPAM; target stays ANY-SPAM)
        1: 0.80,  # ANY-SPAM = 0.20 -> delta = +0.40 (tie with w2 -> w1 first)
        2: 0.80,  # ANY-SPAM = 0.20 -> delta = +0.40
        3: 0.40,  # ANY-SPAM = 0.60 -> delta = 0.00 (dropped!)
        4: 0.10,  # ANY-SPAM = 0.90 -> delta = -0.30 (tie with w5 -> w4 first)
        5: 0.10,  # ANY-SPAM = 0.90 -> delta = -0.30
        6: 0.70,  # ANY-SPAM = 0.30 -> delta = +0.30
        7: 0.60,  # ANY-SPAM = 0.40 -> delta = +0.20
    }

    def score_batch(examples: list[NeuralExample]) -> np.ndarray:
        rows = []
        for ex in examples:
            wid = int(ex.row_id.split(":")[1])
            p_no = p_no_by_word[wid]
            p_rest = (1.0 - p_no) / 3.0
            rows.append(np.log([p_no, p_rest, p_rest, p_rest]))
        return np.array(rows, dtype=np.float32)

    exp = explain_word_occlusion(
        prepared,
        baseline_probs,
        "NO-SPAM",
        "MIXED_EVIDENCE",
        mask_token_id=4,
        score_batch=score_batch,
        temperature=1.0,
        batch_size=3,
    )
    assert exp["status"] == "complete"
    assert exp["method"] == EXPLANATION_METHOD
    assert exp["target"] == "ANY-SPAM"
    assert exp["evaluated_words"] == 8 and exp["eligible_words"] == 8
    pos_indices = [item["word_index"] for item in exp["top_positive"]]
    neg_indices = [item["word_index"] for item in exp["top_negative"]]
    assert pos_indices == [0, 1, 2, 6, 7]
    assert neg_indices == [4, 5]
    assert all(item["word_index"] != 3 for item in exp["top_positive"] + exp["top_negative"])
    assert exp["top_positive"][0]["delta"] == pytest.approx(0.50, abs=1e-5)
    assert exp["top_negative"][0]["delta"] == pytest.approx(-0.30, abs=1e-5)


@pytest.mark.parametrize(("count", "expected_status", "expected_eval"), [(128, "complete", 128), (129, "partial", 128)])
def test_occlusion_128_word_boundary(count: int, expected_status: str, expected_eval: int) -> None:
    units = tuple(f"t{i}" for i in range(count))
    encoded = _make_encoded([(i, (10 + (i % 50),)) for i in range(count)])
    prepared = build_prepared_review(units, encoded)
    baseline_probs = np.array([0.70, 0.10, 0.10, 0.10], dtype=np.float64)

    def score_batch(examples: list[NeuralExample]) -> np.ndarray:
        return np.tile(np.array([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32), (len(examples), 1))

    exp = explain_word_occlusion(
        prepared,
        baseline_probs,
        "NO-SPAM",
        "NO_SPAM_TOP",
        mask_token_id=4,
        score_batch=score_batch,
        temperature=1.0,
        batch_size=16,
    )
    assert exp["status"] == expected_status
    assert exp["evaluated_words"] == expected_eval
    assert exp["eligible_words"] == count


def test_occlusion_deadline_returns_unavailable() -> None:
    units = ("pin", "tốt", "màn", "hình")
    encoded = _make_encoded([(i, (10 + i,)) for i in range(4)])
    prepared = build_prepared_review(units, encoded)
    baseline_probs = np.array([0.70, 0.10, 0.10, 0.10], dtype=np.float64)
    calls = 0

    def score_batch(examples: list[NeuralExample]) -> np.ndarray:
        nonlocal calls
        calls += 1
        return np.zeros((len(examples), 4), dtype=np.float32)

    exp = explain_word_occlusion(
        prepared,
        baseline_probs,
        "NO-SPAM",
        "NO_SPAM_TOP",
        mask_token_id=4,
        score_batch=score_batch,
        temperature=1.0,
        deadline=time.monotonic() - 0.1,
    )
    assert calls == 0
    assert exp["status"] == "unavailable"
    assert exp["reason"] == "TIMEOUT"
    assert exp["evaluated_words"] == 0 and exp["eligible_words"] == 4


def test_scalar_vs_batch_occlusion_logits_parity(tmp_path: Path) -> None:
    tokens = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "pin", "tốt", "màn", "hình", "đẹp"]
    vocab = tmp_path / "vocab.txt"
    vocab.write_text("\n".join(tokens) + "\n", encoding="utf-8")
    tokenizer = BertTokenizer(vocab=str(vocab), do_lower_case=False)
    config = BertConfig(
        vocab_size=len(tokens), hidden_size=768, num_hidden_layers=1,
        num_attention_heads=12, intermediate_size=64, max_position_embeddings=64,
    )
    torch.manual_seed(42)
    model = M4Model(AutoModel.from_config(config)).eval()
    adapter = TokenizerAdapter(tokenizer, "phobert")
    encoded = adapter.encode_units(["pin", "tốt", "màn", "hình", "đẹp"])
    examples = build_masked_examples(encoded, [0, 1, 2, 3, 4], mask_token_id=tokenizer.mask_token_id)

    batched = predict_logits_fp32(model, examples, batch_size=16, pad_token_id=adapter.pad_token_id, device=torch.device("cpu"))
    scalar = np.vstack([
        predict_logits_fp32(model, [ex], batch_size=1, pad_token_id=adapter.pad_token_id, device=torch.device("cpu"))
        for ex in examples
    ])
    np.testing.assert_allclose(batched, scalar, atol=1e-5, rtol=0)


class _StubSegmenter:
    def __init__(self, _path: Path, *, resource_dir: Path) -> None:
        self.config = {"version": "segmenter_v2"}

    def segment(self, text: str) -> str:
        return text.replace(",", " , ").replace(".", " . ")

    def normalize_tone(self, text: str) -> str:
        return text


def test_explain_api_parity_partial_timeout_ratelimit_and_safe_logs(
    candidate: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(app_module, "Segmenter", _StubSegmenter)
    monkeypatch.setattr(app_module, "_ROOT", candidate)
    app = app_module.create_app(candidate, bundle_mode="candidate")

    with TestClient(app) as client:
        # 1. Baseline parity between /analyze and /explain
        secret_review = "Pin tốt, màn hình rất đẹp SECRET_PHRASE_42"
        with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
            analyze_res = client.post("/api/v1/analyze", json={"review_text": secret_review})
            explain_res = client.post("/api/v1/explain", json={"review_text": secret_review})
        assert analyze_res.status_code == 200 and explain_res.status_code == 200
        a_data = analyze_res.json()
        e_data = explain_res.json()
        assert e_data["prediction"] == a_data["prediction"]
        assert e_data["diagnostics"] == a_data["diagnostics"]
        assert e_data["warnings"] == a_data["warnings"]
        assert e_data["explanation"]["status"] == "complete"
        assert e_data["explanation"]["method"] == EXPLANATION_METHOD
        assert e_data["explanation"]["evaluated_words"] == e_data["explanation"]["eligible_words"]
        assert "SECRET_PHRASE_42" not in caplog.text

        # 2. Partial status when > 128 eligible words
        long_review = " ".join(["pin", "tốt"] * 70)  # 140 words <= 254 tokens
        partial_res = client.post("/api/v1/explain", json={"review_text": long_review})
        assert partial_res.status_code == 200
        p_exp = partial_res.json()["explanation"]
        assert p_exp["status"] == "partial"
        assert p_exp["evaluated_words"] == MAX_EVALUATED_WORDS
        assert p_exp["eligible_words"] == 140

        # 3. Timeout AFTER baseline preserves valid prediction and defers InferenceGate release
        original_score = app.state.inference._score_guard_examples
        block_occlusion = threading.Event()
        occlusion_started = threading.Event()
        call_count = 0

        def slow_occlusion(examples, *, batch_size=16):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                occlusion_started.set()
                block_occlusion.wait(timeout=3.0)
            return original_score(examples, batch_size=batch_size)

        monkeypatch.setattr(app.state.inference, "_score_guard_examples", slow_occlusion)
        monkeypatch.setattr(app_module, "EXPLAIN_TIMEOUT_SECONDS", 0.25)
        timeout_res = client.post("/api/v1/explain", json={"review_text": "Pin tốt màn hình"})
        assert timeout_res.status_code == 200
        t_data = timeout_res.json()
        assert t_data["prediction"]["label"] in LABELS
        assert t_data["explanation"]["status"] == "unavailable"
        assert t_data["explanation"]["reason"] == "TIMEOUT"
        assert occlusion_started.is_set()
        block_occlusion.set()
        monkeypatch.setattr(app.state.inference, "_score_guard_examples", original_score)

        # 4. Rate limit: 4 req/min already used (complete + partial + timeout = 3; 4th passes; 5th -> 429)
        monkeypatch.setattr(app_module, "EXPLAIN_TIMEOUT_SECONDS", 30.0)
        fourth = client.post("/api/v1/explain", json={"review_text": "Pin tốt"})
        fifth = client.post("/api/v1/explain", json={"review_text": "Pin tốt"})
        assert fourth.status_code == 200
        assert fifth.status_code == 429
        assert fifth.json()["code"] == "RATE_LIMITED"
        assert "Retry-After" in fifth.headers


def test_explain_timeout_before_baseline_returns_504(candidate: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_module, "Segmenter", _StubSegmenter)
    monkeypatch.setattr(app_module, "_ROOT", candidate)
    app = app_module.create_app(candidate, bundle_mode="candidate")

    with TestClient(app) as client:
        release = threading.Event()

        def hang_prepare(_text: str):
            release.wait(timeout=2.0)
            raise RuntimeError("cancelled")

        monkeypatch.setattr(app.state.inference, "prepare_review", hang_prepare)
        monkeypatch.setattr(app_module, "EXPLAIN_TIMEOUT_SECONDS", 0.05)
        res = client.post("/api/v1/explain", json={"review_text": "Pin tốt"})
        release.set()
        assert res.status_code == 504
        assert res.json()["code"] == "TIMEOUT"


def test_explain_not_ready_returns_503(candidate: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VIETTRUST_BUNDLE_MODE", raising=False)
    with TestClient(app_module.create_app(candidate)) as client:
        res = client.post("/api/v1/explain", json={"review_text": "Pin tốt"})
        assert res.status_code == 503
        assert res.json()["code"] == "NOT_READY"


def test_legacy_m1_explain_returns_unsupported_model(
    legacy_bundle: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(app_module, "Segmenter", _FakeLegacySegmenter)
    with TestClient(app_module.create_app(legacy_bundle, bundle_mode="legacy")) as client:
        res = client.post("/api/v1/explain", json={"review_text": "Pin tốt màn hình rõ"})
        assert res.status_code == 200
        data = res.json()
        assert data["prediction"]["label"] in LABELS
        assert data["explanation"]["status"] == "unavailable"
        assert data["explanation"]["reason"] == "UNSUPPORTED_MODEL"
        meta = client.get("/api/v1/model").json()
        assert meta["capabilities"]["explain"] is False


def test_model_card_extracts_verified_g4_metrics(tmp_path: Path) -> None:
    g4_dir = tmp_path / "g4"
    g4_dir.mkdir()
    metrics_dir = ROOT / "reproducibility/metrics"
    for name in (
        "e03_guard_test.json",
        "e04_guard_stats.json",
        "e07_insight_test.json",
        "e08_endtoend_test.json",
        "e09_matchgate_test.json",
        "test_event_manifest.json",
    ):
        (g4_dir / name).write_bytes((metrics_dir / name).read_bytes())
    synthetic_bundle = bundle_mod.NeuralBundle(
        root=tmp_path,
        bundle_id="testg4bundle",
        card={"stage": bundle_mod.RELEASE_STAGE, "calibration": bundle_mod.CALIBRATION},
        manifest_sha256="0" * 64,
    )
    card = build_neural_model_card(synthetic_bundle)
    assert card["status"] == "evaluated"
    assert card["datasets"]["viettrust_eval"]["splits"] == {
        "dev": 84, "dev_products": 10, "test": 302, "test_products": 30,
    }
    guard = card["reviewguard"]
    assert guard["rows"] == 3963
    assert len(guard["confusion_matrix"]["matrix"]) == 4
    assert sum(sum(row) for row in guard["confusion_matrix"]["matrix"]) == 3963
    assert guard["macro_f1"] == pytest.approx(0.771801, abs=1e-4)
    assert set(guard["primary_comparisons"]) == {"C1", "C2"}
    assert len(guard["robustness"]) == 4
    assert len(card["reviewinsight"]["uit_visd4sa"]) == 3
    assert len(card["reviewinsight"]["viettrust_eval"]) == 3
    primary = {entry["model"]: entry for entry in card["reviewinsight"]["viettrust_eval_gold_no_spam"]}
    assert set(primary) == {"I0", "I1", "I2"}
    assert {entry["comments"] for entry in primary.values()} == {214}
    assert primary["I2"]["pair_micro_f1"] == pytest.approx(0.657769304099142)
    assert len(card["end_to_end"]["policies"]) == 4
    assert set(card["end_to_end"]["paired_comparisons"]) == {"P1-P0", "P1-P_rand"}
    assert card["end_to_end"]["paired_comparisons"]["P1-P0"]["contamination"]["estimate"] == pytest.approx(
        -0.091522, abs=1e-4,
    )
    assert card["matchgate"]["runtime_mode"] == "display_only"


def test_model_limitation_attributes_promotion_to_train_cv() -> None:
    explanation = next(item for item in LIMITATIONS_VI if "M5" in item)
    assert "D-116" in explanation and "Train" in explanation and "trước G2" in explanation
    assert "C2" not in explanation
