"""Check the N19 term audit with authored product nouns and aspect terms."""

from unicodedata import normalize

import pytest

from reviewtrust.aggregation.resources import (
    MATCHGATE_TERM_EXCEPTION_DECISION,
    aspect_term_conflicts,
    review_aspect_term_conflicts,
)
from reviewtrust.insight.lexicon import Lexicon

MEASURED_HASHES = {
    "product_types_sha256": "c8923c8bc9556045382296429677873731807f828495b3c35ad3e8a4d40e95b0",
    "lexicon_sha256": "c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee",
    "policy_sha256": "27e59a578f2a523b6fdbea72253d8785cefdbc9c273b92ac86ad8150b919671e",
}
APPROVED = {"ram": ["PERFORMANCE"], "bàn phím": ["FEATURES"]}


def test_term_audit_matches_whole_terms_after_normalization():
    lexicon = Lexicon(aspects={
        "FEATURES": {normalize("NFD", " BÀN_phím \t cảm_ứng "), "bàn_phím cảm_ứng"},
        "PERFORMANCE": {"ram", "bàn_phím cảm_ứng"},
    })
    assert aspect_term_conflicts(
        ["ram", "bàn phím cảm ứng", "bàn phím", "bàn phím cảm ứng USB", "RAM 16 GB"], lexicon,
    ) == {"ram": ["PERFORMANCE"], "bàn phím cảm ứng": ["FEATURES", "PERFORMANCE"]}


def test_d114_accepts_only_the_two_approved_term_and_aspect_pairs():
    lexicon = Lexicon(aspects={
        "FEATURES": {normalize("NFD", "BÀN_phím")},
        "PERFORMANCE": {"RAM"},
    })
    conflicts = aspect_term_conflicts(["ram", "bàn phím"], lexicon)
    assert MATCHGATE_TERM_EXCEPTION_DECISION == "D-114"
    assert review_aspect_term_conflicts(conflicts, **MEASURED_HASHES) == (APPROVED, {})

    lexicon.aspects["DESIGN"] = {"ram", "vỏ_máy"}
    conflicts = aspect_term_conflicts(["ram", "bàn phím", "vỏ máy"], lexicon)
    assert review_aspect_term_conflicts(conflicts, **MEASURED_HASHES) == (
        APPROVED, {"ram": ["DESIGN"], "vỏ máy": ["DESIGN"]},
    )


@pytest.mark.parametrize("resource", MEASURED_HASHES)
def test_d114_expires_if_any_measured_resource_changes(resource):
    changed = {**MEASURED_HASHES, resource: "0" * 64}
    assert review_aspect_term_conflicts(APPROVED, **changed) == ({}, APPROVED)
