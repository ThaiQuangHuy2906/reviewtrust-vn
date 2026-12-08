"""Guard the I2 threshold and backbone protocol."""

import pytest

from reviewtrust.insight.i2 import I2Trial, select_i2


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
