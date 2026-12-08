"""Read and verify versioned MatchGate product types."""

from pathlib import Path

import yaml

from reviewtrust.aggregation.relevance import COMMON_ASPECTS, ProductType
from reviewtrust.constants import ASPECTS, PRODUCT_TYPES
from reviewtrust.data.fingerprints import verify_digest
from reviewtrust.text.normalize import project_light_v2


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
