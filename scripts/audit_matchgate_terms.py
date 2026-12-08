"""Audit MatchGate nouns against eligible Train names and the I0 aspect lexicon."""

import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.aggregation.resources import (
    MATCHGATE_TERM_EXCEPTION_DECISION,
    aspect_term_conflicts,
    load_product_types,
    review_aspect_term_conflicts,
)
from reviewtrust.data.eval_sets import load_eval_manifest
from reviewtrust.data.fingerprints import FILES, SAMPLE_HASHES, verify_corpora
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.paths import data_root
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import sha256_file

RESOURCE = Path("configs/relevance/product_types_v1.yaml")
POLICY = RESOURCE.with_name("matchgate_v1.yaml")
LEXICON = Path("configs/insight/lexicon_v1.yaml")
SOURCE = "full_meta_data/preprocessed/train.csv"


def main() -> int:
    """Use frozen test IDs only to exclude all rows of those products."""
    terms = tuple(term for entry in load_product_types(RESOURCE, allow_draft=True).values() for term in entry.terms)
    lexicon = load_reviewed_lexicon(LEXICON)
    if lexicon is None:
        raise ValueError("The term audit requires a reviewed aspect lexicon.")
    product_types_sha256 = sha256_file(RESOURCE)
    lexicon_sha256 = sha256_file(LEXICON)
    policy_sha256 = sha256_file(POLICY) if POLICY.is_file() else None
    approved, conflicts = review_aspect_term_conflicts(
        aspect_term_conflicts(terms, lexicon),
        product_types_sha256=product_types_sha256, lexicon_sha256=lexicon_sha256, policy_sha256=policy_sha256,
    )

    data = data_root()
    verify_corpora(data)
    hidden = {int(row["row_id"].split(":")[1]) for row in load_eval_manifest(data) if row["subset"] == "test"}
    patterns = {term: re.compile(rf"(?<!\w){re.escape(term)}(?!\w)") for term in terms}
    source = data / "raw/vispamdetection/dataset/full_meta_data.zip"
    with ZipFile(source) as archive:
        with io.TextIOWrapper(archive.open(SOURCE), encoding="utf-8-sig", newline="") as stream:
            records = csv.DictReader(stream)
            private_links = {
                row["link"].split("?")[0].strip() for i, row in enumerate(records) if i in hidden
            }
        counts: Counter[str] = Counter()
        eligible = excluded = 0
        with io.TextIOWrapper(archive.open(SOURCE), encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["link"].split("?")[0].strip() in private_links:
                    excluded += 1
                    continue
                eligible += 1
                name = project_light_v2(row["product_name"]).lower()
                counts.update(term for term, pattern in patterns.items() if pattern.search(name))
    missing = [term for term in terms if not counts[term]]
    print(json.dumps({
        "version": "product_type_term_audit_v1",
        "resource_sha256": product_types_sha256,
        "train_sources": {
            "status": "failed" if missing else "passed",
            "train_sha256": FILES[f"full_meta_data.zip:{SOURCE}"],
            "eval_manifest_sha256": SAMPLE_HASHES["eval"],
            "eligible_train_rows": eligible,
            "excluded_test_product_rows": excluded,
            "excluded_test_products": len(private_links),
            "terms_with_train_occurrences": len(counts),
            "terms_without_train_occurrences": missing,
        },
        "aspect_lexicon": {
            "status": "failed" if conflicts else "passed",
            "lexicon_sha256": lexicon_sha256,
            "policy_sha256": policy_sha256,
            "exception_decision": MATCHGATE_TERM_EXCEPTION_DECISION if approved else None,
            "approved_conflicts": approved,
            "conflicts": conflicts,
        },
    }, ensure_ascii=False))
    return int(bool(missing or conflicts))


if __name__ == "__main__":
    sys.exit(main())
