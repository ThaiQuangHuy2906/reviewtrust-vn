"""Exercise E07 persistence and replay with invented comments only."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from reviewtrust.constants import PAIRS
from reviewtrust.data.visd4sa import AspectComment, Span
from reviewtrust.evaluation import test_event_insight as event
from reviewtrust.insight.lexicon import Lexicon


def _review(row_id: str, cluster: int, gold_no: bool) -> event.InsightReview:
    return event.InsightReview(
        row_id,
        AspectComment(
            "Pin tốt. Pin bền",
            frozenset({"BATTERY#POSITIVE"}),
            [Span(0, 7, "BATTERY#POSITIVE", True), Span(50, 56, "BATTERY#POSITIVE", False)],
            1,
        ),
        cluster,
        gold_no,
    )


def test_registered_evidence_and_metrics_replay_from_private_record() -> None:
    first = _review("train:synthetic", 0, True)
    second = replace(_review("train:other", 1, False), comment=AspectComment(
        "Máy trống", frozenset(), [], 0,
    ))
    battery = PAIRS.index("BATTERY#POSITIVE")
    probabilities = np.zeros((2, len(PAIRS)), dtype=np.float64)
    probabilities[:, battery] = 0.5

    def tied_scores(clauses: list[str]) -> np.ndarray:
        return np.zeros((len(clauses), len(PAIRS)))

    rows = event.learned_insight_records((first, second), probabilities, 0.5, tied_scores)
    persisted = event.encode_insight_records(rows)
    assert first.comment.text.encode() not in persisted
    replay = [json.loads(line) for line in persisted.splitlines()]
    assert replay[0]["row_id"] == "train:synthetic"
    evidence = replay[0]["predictions"][0]
    assert evidence == {
        "pair": "BATTERY#POSITIVE", "score": 0.5, "raw_start": 0, "raw_end": 8,
    }
    report = event.insight_saved_metrics(replay, dataset="viettrust_eval")
    assert report["gold_no_spam"]["pair_micro_f1"] == 1
    assert report["all"]["pair_micro_f1"] == pytest.approx(2 / 3)
    assert report["all"]["evidence_hit"]["2-3"]["hits"] == 1
    ci = report["gold_no_spam"]["bootstrap_intervals"]
    assert ci["resampling_unit"] == "product"
    assert ci["pair_micro_f1"] == [1, 1]


def test_rule_outputs_keep_unscored_probabilities_and_full_ib_span() -> None:
    row = _review("uit:test:0", 0, True)
    lexicon = Lexicon({"BATTERY": {"pin"}}, {"tốt": 1, "bền": 1}, reviewed=True)
    baseline = event.rule_insight_records((row,), lexicon, segment_clause=lambda clause: clause.lower().rstrip("."))
    assert baseline["IB"][0]["probabilities"] is None
    assert baseline["IB"][0]["predictions"][0]["raw_end"] == len(row.comment.text)
    assert baseline["I0"][0]["predictions"][0]["pair"] == "BATTERY#POSITIVE"
    assert baseline["I0"][0]["predictions"][0]["raw_end"] == 8


def test_e07_closes_before_any_local_paths_are_needed(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="both verified freeze gates"):
        event.run_insight_classical(tmp_path, has_gate=lambda tag: False)
    with pytest.raises(ValueError, match="both verified freeze gates"):
        event.run_insight_neural(tmp_path, device="cpu", has_gate=lambda tag: tag == "design-freeze")


def test_replay_rejects_misaligned_prediction_rows() -> None:
    review = _review("uit:test:0", 0, True)
    with pytest.raises(ValueError, match="invalid row count"):
        event.learned_insight_records(
            (review,), np.zeros((2, len(PAIRS))), 0.5, lambda _: np.empty((0, len(PAIRS))),
        )


class _Segmented:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def segment(self, text: str) -> str:
        return text.lower().rstrip(".")

    def normalize_tone(self, text: str) -> str:
        return text


def _test_rows() -> dict[str, tuple[event.InsightReview, ...]]:
    return {"uit": (_review("uit:test:0", 0, True),), "viettrust_eval": (_review("train:0", 0, True),)}


def test_classical_phase_completes_train_only_fit_before_heldout_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fitted = False
    battery = PAIRS.index("BATTERY#POSITIVE")

    class Model:
        def predict_proba(self, features: np.ndarray) -> np.ndarray:
            assert fitted
            values = np.zeros((len(features), len(PAIRS)))
            values[:, battery] = 0.3
            return values

        def decision_function(self, features: np.ndarray) -> np.ndarray:
            return np.zeros((len(features), len(PAIRS)))

    def fit(model: Model, features: np.ndarray, gold: np.ndarray) -> None:
        nonlocal fitted
        assert len(features) == len(gold) == 7785
        assert all(pair[0].startswith("uit:train:") for pair in features)
        assert not fitted
        fitted = True

    def heldout(root: Path, has_gate) -> dict[str, tuple[event.InsightReview, ...]]:
        assert fitted
        return _test_rows()

    def load_train(root: Path, split: str) -> list[AspectComment]:
        assert split == "train"
        return [_review("uit:train:0", 0, True).comment] * 7785

    monkeypatch.setattr(event, "_json", lambda _: {
        "selection": {"C": 2, "threshold": 0.3}, "cache_sha256": "x", "lexicon_sha256": "x",
    })
    monkeypatch.setattr(event, "sha256_file", lambda _: "x")
    monkeypatch.setattr(event, "CachedSegmenter", _Segmented)
    monkeypatch.setattr(event, "Segmenter", _Segmented)
    monkeypatch.setattr(event, "load_reviewed_lexicon", lambda _: Lexicon({"BATTERY": {"pin"}}, {"tốt": 1}))
    monkeypatch.setattr(event, "load_visd4sa", load_train)
    monkeypatch.setattr(event, "make_i1", lambda rate: Model())
    monkeypatch.setattr(event, "fit_i1", fit)
    monkeypatch.setattr(event, "_reviews", heldout)
    outputs = event.run_insight_classical(tmp_path, has_gate={"design-freeze", "insight-freeze"}.__contains__)
    assert outputs.keys() == event.INSIGHT_CLASSICAL_FILES
    row = json.loads(outputs["insight_I1_uit.jsonl"])
    assert row["predictions"][0]["pair"] == "BATTERY#POSITIVE"
    assert row["probabilities"][battery] == 0.3


def test_neural_phase_exercises_fp32_inference_for_all_three_seeds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    battery = PAIRS.index("BATTERY#POSITIVE")
    uses = {42: [], 13: [], 2026: []}

    class ToyI2(torch.nn.Module):
        def __init__(self, seed: int) -> None:
            super().__init__()
            self.seed = seed

        def forward(self, input_ids: torch.Tensor, **kwargs) -> torch.Tensor:
            assert not self.training
            assert not torch.is_autocast_enabled("cpu")
            uses[self.seed].append(len(input_ids))
            scores = torch.full((len(input_ids), len(PAIRS)), -2.0, dtype=torch.float32)
            scores[:, battery] = 2
            return scores

    class Adapter:
        pad_token_id = 0

        def __init__(self, tokenizer, name: str) -> None:
            assert name == "phobert"

        def encode_prepared(self, text: str) -> SimpleNamespace:
            return SimpleNamespace(input_ids=(1, 4, 2), special_tokens_mask=(1, 0, 1))

    monkeypatch.setattr(event, "_json", lambda _: {"cache_sha256": "x"})
    monkeypatch.setattr(event, "CachedSegmenter", _Segmented)
    monkeypatch.setattr(event, "Segmenter", _Segmented)
    monkeypatch.setattr(event, "_i2_checkpoints", lambda root: (
        SimpleNamespace(name="phobert"), {seed: (tmp_path / str(seed), "x") for seed in uses},
    ))
    monkeypatch.setattr(event, "_file_issue", lambda path, digest, label: None)
    monkeypatch.setattr(event, "load_tokenizer", lambda *args, **kwargs: None)
    monkeypatch.setattr(event, "TokenizerAdapter", Adapter)
    monkeypatch.setattr(event, "_reviews", lambda root, has_gate: _test_rows())
    monkeypatch.setattr(event, "load_i2_checkpoint", lambda spec, path, device: ToyI2(int(path.name)))
    outputs = event.run_insight_neural(
        tmp_path, device="cpu", has_gate={"design-freeze", "insight-freeze"}.__contains__,
    )
    assert outputs.keys() == event.INSIGHT_NEURAL_FILES
    assert uses == {42: [1, 2, 1, 2], 13: [1, 2, 1, 2], 2026: [1, 2, 1, 2]}
    row = json.loads(outputs["insight_I2_42_viettrust_eval.jsonl"])
    assert row["row_id"] == "train:0"
    assert row["predictions"][0]["raw_end"] == 8
