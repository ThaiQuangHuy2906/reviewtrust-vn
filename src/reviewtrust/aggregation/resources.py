"""Read and verify versioned MatchGate product types."""

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import cast

import yaml

from reviewtrust.aggregation.relevance import COMMON_ASPECTS, ProductType
from reviewtrust.aggregation.routing import MatchMode
from reviewtrust.constants import ASPECTS, PRODUCT_TYPES
from reviewtrust.data.fingerprints import verify_digest
from reviewtrust.insight.lexicon import Lexicon, canonical
from reviewtrust.text.normalize import project_light_v2

MATCHGATE_TERM_EXCEPTION_DECISION = "D-114"
_APPROVED_ASPECT_OVERLAPS = frozenset({("ram", "PERFORMANCE"), ("bàn phím", "FEATURES")})
_EXCEPTION_PRODUCT_TYPES_SHA256 = "c8923c8bc9556045382296429677873731807f828495b3c35ad3e8a4d40e95b0"
_EXCEPTION_LEXICON_SHA256 = "c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee"
_EXCEPTION_DISPLAY_ONLY_POLICY_SHA256 = "27e59a578f2a523b6fdbea72253d8785cefdbc9c273b92ac86ad8150b919671e"


def aspect_term_conflicts(product_terms: Iterable[str], lexicon: Lexicon) -> dict[str, list[str]]:
    """Map product nouns to aspect labels with the same normalized whole term."""
    def normalize(term: str) -> str:
        return " ".join(canonical(term).replace("_", " ").split())

    aspects_by_term: dict[str, set[str]] = defaultdict(set)
    for aspect, terms in lexicon.aspects.items():
        for term in terms:
            aspects_by_term[normalize(term)].add(aspect)
    conflicts = {}
    for term in product_terms:
        aspects = aspects_by_term.get(normalize(term))
        if aspects:
            conflicts[term] = sorted(aspects)
    return conflicts


def review_aspect_term_conflicts(
    conflicts: dict[str, list[str]], *, product_types_sha256: str, lexicon_sha256: str, policy_sha256: str | None,
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Return approved overlaps and remaining conflicts for the exact D-114 resources."""
    if (
        product_types_sha256 != _EXCEPTION_PRODUCT_TYPES_SHA256
        or lexicon_sha256 != _EXCEPTION_LEXICON_SHA256
        or policy_sha256 != _EXCEPTION_DISPLAY_ONLY_POLICY_SHA256
    ):
        return {}, conflicts

    approved: dict[str, list[str]] = {}
    remaining: dict[str, list[str]] = {}
    for term, aspects in conflicts.items():
        for aspect in aspects:
            result = approved if (term, aspect) in _APPROVED_ASPECT_OVERLAPS else remaining
            result.setdefault(term, []).append(aspect)
    return approved, remaining


def load_product_types(path: Path, *, allow_draft: bool = False) -> dict[str, ProductType]:
    """Validate the resource hash, canonical terms, aspects and type relations."""
    payload = path.read_bytes()
    verify_digest(payload, path.with_suffix(".yaml.sha256").read_text(encoding="ascii").strip())
    config = yaml.safe_load(payload)
    expected = {"draft", "reviewed"} if allow_draft else {"reviewed"}
    if (
        set(config) != {"version", "status", "types"} or config["version"] != "product_types_v1"
        or config["status"] not in expected or set(config["types"]) != set(PRODUCT_TYPES)
    ):
        raise ValueError("Invalid product-type resource or review status.")
    resource = {}
    used: set[str] = set()
    for name in PRODUCT_TYPES:
        row = config["types"][name]
        if set(row) != {"terms", "aspects", "may_name"} or any(
            not isinstance(values, list) or not all(isinstance(item, str) for item in values)
            or len(set(values)) != len(values) for values in row.values()
        ):
            raise ValueError("Invalid product-type entry.")
        terms = tuple(row["terms"])
        if used.intersection(terms) or any(not term or term != project_light_v2(term).lower() for term in terms):
            raise ValueError("Ambiguous or invalid product noun.")
        if not set(row["aspects"]) <= set(ASPECTS) or not set(row["may_name"]) <= set(PRODUCT_TYPES):
            raise ValueError("Unknown compatible aspect or related product type.")
        used.update(terms)
        resource[name] = ProductType(terms, frozenset(row["aspects"]) | COMMON_ASPECTS, frozenset(row["may_name"]))
    return resource


def load_matchgate_policy(directory: Path) -> tuple[dict[str, ProductType], MatchMode]:
    """Load the reviewed type list and the mode bound to its hash."""
    from reviewtrust.text.segment import sha256_file

    path = directory / "product_types_v1.yaml"
    policy = yaml.safe_load((directory / "matchgate_v1.yaml").read_bytes())
    if (
        not isinstance(policy, dict) or set(policy) != {"version", "product_types_sha256", "mode"}
        or policy["version"] != "matchgate_v1"
        or policy["mode"] not in ("active", "display_only")
        or policy["product_types_sha256"] != sha256_file(path)
    ):
        raise ValueError("MatchGate policy or type hash is invalid.")
    return load_product_types(path), cast(MatchMode, policy["mode"])
