"""Guard the I2 threshold and backbone protocol."""

from dataclasses import asdict

import pytest
import torch

from reviewtrust.insight.i2 import BACKBONE_ORDER, RATES, THRESHOLDS, I2Trial, i2_logits, select_i2
from reviewtrust.insight.i2_artifact import i2_run_id, validate_i2_report
from reviewtrust.training.neural import NeuralExample


def test_i2_logits_run_fp32_even_inside_autocast():
    class Head(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.head = torch.nn.Linear(3, 30)

        def forward(self, input_ids, attention_mask, special_tokens_mask):
            value = self.head(input_ids.float())
            assert value.dtype == torch.float32
            return value

    example = NeuralExample("synthetic", (0, 4, 2), (1, 0, 1), None)
    with torch.autocast("cpu", dtype=torch.bfloat16):
        result = i2_logits(Head(), [example], pad_id=1, device=torch.device("cpu"))
    assert result.shape == (1, 30)
    assert result.dtype.name == "float32"


def test_backbone_margin_and_rate_order():
    peak = I2Trial("bamibert", 2e-5, 0.5, 0.702)
    outside = I2Trial("phobert", 2e-5, 0.5, 0.699999)
    boundary = I2Trial("visobert", 2e-5, 0.3, 0.700)
    inside = I2Trial("visobert", 3e-5, 0.5, 0.701)
    assert select_i2([peak, outside, boundary, inside]) == boundary
    assert select_i2([peak, outside]) == peak


def test_threshold_preference_and_unresolved_tie():
    third = I2Trial("phobert", 2e-5, 0.3, 0.70)
    fourth = I2Trial("phobert", 2e-5, 0.4, 0.70)
    half = I2Trial("phobert", 2e-5, 0.5, 0.699)
    assert select_i2([third, fourth, half]) == half
    with pytest.raises(ValueError, match="unresolved threshold"):
        select_i2([third, fourth])


@pytest.fixture
def screen_report():
    def fit(backbone, rate, seed):
        return {"record": {
            "run_id": i2_run_id(backbone, rate, seed), "seed": seed,
            "config": {"backbone": backbone, "learning_rate": rate},
            "metrics": {str(t): {"pair_micro_f1": 0.7} for t in (THRESHOLDS if seed == 42 else (0.5,))},
        }}

    return {
        "selected": asdict(I2Trial("phobert", RATES[0], 0.5, 0.7)),
        "runs": [fit(b, r, 42) for b in BACKBONE_ORDER for r in RATES]
        + [fit("phobert", RATES[0], seed) for seed in (13, 2026)],
    }


def test_screen_requires_distinct_registered_seeds(screen_report):
    assert validate_i2_report(screen_report).threshold == 0.5
    screen_report["runs"][-1] = screen_report["runs"][-2]
    with pytest.raises(ValueError, match="duplicate"):
        validate_i2_report(screen_report)


@pytest.mark.parametrize("index", [0, 9])
def test_screen_rejects_wrong_thresholds(screen_report, index):
    screen_report["runs"][index]["record"]["metrics"]["0.5x"] = {"pair_micro_f1": 0.7}
    with pytest.raises(ValueError, match="thresholds"):
        validate_i2_report(screen_report)


def test_screen_rejects_replication_for_a_different_rate(screen_report):
    record = screen_report["runs"][-1]["record"]
    record["config"]["learning_rate"] = RATES[1]
    record["run_id"] = i2_run_id("phobert", RATES[1], 2026)
    with pytest.raises(ValueError, match="Invalid"):
        validate_i2_report(screen_report)
