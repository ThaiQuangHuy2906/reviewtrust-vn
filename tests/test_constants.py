from reviewtrust.constants import ASPECTS, CATEGORIES, LABELS, PAIRS, POLARITIES, PRODUCTION_SEED, SEEDS


def test_label_order() -> None:
    assert LABELS == ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")


def test_pairs_are_thirty_in_aspect_major_order() -> None:
    assert len(PAIRS) == 30 and len(set(PAIRS)) == 30
    assert PAIRS[0] == "SCREEN#POSITIVE" and PAIRS[2] == "SCREEN#NEGATIVE" and PAIRS[-1] == "SER&ACC#NEGATIVE"
    assert len(ASPECTS) == 10 and len(POLARITIES) == 3


def test_seeds() -> None:
    assert SEEDS == (13, 42, 2026) and PRODUCTION_SEED in SEEDS


def test_categories_match_data_facts(data_facts: dict) -> None:
    assert set(CATEGORIES) == set(data_facts["categories"]) and len(CATEGORIES) == 12
