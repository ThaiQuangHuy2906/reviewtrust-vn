import json
from pathlib import Path
from typing import Any

import pytest

from reviewtrust.evaluation import test_event_guard_metrics as guard_metrics
from reviewtrust.evaluation.test_event_guard import GUARD_CLASSICAL_FILES, GUARD_NEURAL_FILES
from reviewtrust.evaluation.test_event_guard_metrics import guard_saved_report


def _write(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8")


def _synthetic_files(directory: Path) -> None:
    for name in GUARD_CLASSICAL_FILES + GUARD_NEURAL_FILES:
        records = []
        for gold in (range(8) if name.startswith("guard-live.") else range(4)):
            predicted = gold % 4
            probabilities = [0.1] * 4
            probabilities[predicted] = 0.7
            record = {
                "row_id": f"review:{gold}",
                "gold": predicted,
                "predicted": predicted,
                "probabilities": probabilities if ".M2." not in name and ".M2w." not in name else None,
                "cluster": gold,
                "platform": "tiki",
                "product_category": "Equipment",
                "length_words": 10,
                "train_unseen": gold == 3,
                "live_version": "v1" if gold < 4 else "v3",
                "same_name_overlap": gold in {1, 5},
                "corpus_gold": predicted,
                "sample_weight": gold + 1,
                "sv1": predicted,
                "sv2": predicted,
            }
            if ".M4.seed42." in name or ".M5.seed42." in name:
                record["calibrated_probabilities"] = [0.2 if index != predicted else 0.4 for index in range(4)]
            if "repeated_characters" not in name or predicted == 0:
                records.append(record)
        _write(directory / name, records)


def test_saved_guard_report_uses_fixed_supports_and_excludes_private_records(tmp_path: Path) -> None:
    _synthetic_files(tmp_path)
    report = guard_saved_report(tmp_path)
    m4 = report["registry"]["guard-benchmark.M4.seed42.jsonl"]
    m2 = report["registry"]["guard-benchmark.M2.seed42.jsonl"]
    assert m4["calibrated"]["probability_metrics"]["multiclass_nll"] > m4["raw"]["probability_metrics"]["multiclass_nll"]
    assert m2["raw"]["macro_f1"] == 1.0 and m2["raw"]["probability_metrics"] is None
    assert m4["slices"]["train_unseen"]["true"]["rows"] == 1
    assert report["robustness"]["guard-robustness-repeated_characters.M4.seed42.jsonl"]["delta"] == 0
    rq3c = report["rq3c"]
    assert rq3c["b_anchor_corpus"]["macro_f1"] == 1.0
    assert rq3c["c_anchor_team"]["bootstrap"]["replicates"] == 2000
    assert rq3c["anchor_team_vs_corpus"]["weighted_macro_f1"] == 1.0
    assert rq3c["d_live"]["primary_v1"]["rows"] == 4
    assert rq3c["d_live"]["secondary_v1_v3"]["rows"] == 8
    assert rq3c["d_live"]["secondary_v1_v3_no_name_overlap"]["rows"] == 6
    assert rq3c["annotation_kappa"]["live_primary_v1"]["kappa"] == 1.0
    assert "review:0" not in json.dumps(report)


def test_saved_guard_report_rejects_missing_perturbation_rows(tmp_path: Path) -> None:
    _synthetic_files(tmp_path)
    altered = tmp_path / "guard-robustness-teencode.M4.seed42.jsonl"
    records = [json.loads(line) for line in altered.read_text(encoding="utf-8").splitlines()]
    _write(altered, records[:-1])
    with pytest.raises(ValueError, match="Robustness rows do not match"):
        guard_saved_report(tmp_path)


def test_saved_reliability_matches_registered_ece_and_exports_only_bins(tmp_path: Path) -> None:
    _synthetic_files(tmp_path)
    name = "guard-benchmark.M4.seed42.jsonl"
    registered = guard_saved_report(tmp_path)["registry"][name]

    result = guard_metrics.guard_saved_reliability(tmp_path / name, registered)

    expected_bins = {
        "raw": {
            "top_class": [(10, 4, 0.7, 1.0)],
            "any_spam_q": [(4, 1, 0.3, 0.0), (13, 3, 0.9, 1.0)],
        },
        "calibrated": {
            "top_class": [(6, 4, 0.4, 1.0)],
            "any_spam_q": [(9, 1, 0.6, 0.0), (12, 3, 0.8, 1.0)],
        },
    }
    for branch, top_ece, spam_ece in (("raw", 0.3, 0.15), ("calibrated", 0.6, 0.3)):
        series = result[branch]
        assert series["scored_rows"] == 4
        assert series["ece15_top"] == pytest.approx(top_ece)
        assert series["ece15_q"] == pytest.approx(spam_ece)
        for field in ("top_class", "any_spam_q"):
            bins = series[field]
            assert len(bins) == 15
            assert sum(item["count"] for item in bins) == 4
            occupied = [item for item in bins if item["count"] > 0]
            for item, (index, count, confidence, observed) in zip(occupied, expected_bins[branch][field], strict=True):
                assert (item["bin_index"], item["count"]) == (index, count)
                assert item["mean_confidence"] == pytest.approx(confidence)
                assert item["mean_observed"] == pytest.approx(observed)
    assert "review:0" not in json.dumps(result)

    registered["raw"]["probability_metrics"]["ece15_top"] = 0.0
    with pytest.raises(ValueError, match="registered ECE"):
        guard_metrics.guard_saved_reliability(tmp_path / name, registered)
