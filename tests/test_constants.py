"""Check the label orders that define stored annotation schemas."""

from reviewtrust.constants import ASPECTS, CATEGORIES, LABELS, PAIRS, POLARITIES, PRODUCTION_SEED, SEEDS
from reviewtrust.paths import data_root


def test_label_contract() -> None:
    assert LABELS == ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")
    assert POLARITIES == ("POSITIVE", "NEUTRAL", "NEGATIVE")
    assert len(ASPECTS) == 10
    assert len(PAIRS) == len(set(PAIRS)) == 30
    assert PAIRS[:3] == ("SCREEN#POSITIVE", "SCREEN#NEUTRAL", "SCREEN#NEGATIVE")
    assert PAIRS[-1] == "SER&ACC#NEGATIVE"
    assert len(CATEGORIES) == len(set(CATEGORIES)) == 12
    assert SEEDS == (13, 42, 2026)
    assert PRODUCTION_SEED == 42


def test_environment_data_path(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("VIETTRUST_DATA", str(tmp_path))
    assert data_root() == tmp_path.resolve()
