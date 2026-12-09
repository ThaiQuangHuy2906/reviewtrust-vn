"""Exercise A05/A06 agreement without opening corpus annotations."""

import pytest

from reviewtrust.constants import PRODUCT_TYPES
from reviewtrust.data.annotation_io import AnnotationItem
from reviewtrust.data.annotations import GUIDELINE_VERSION
from reviewtrust.data.errors import SchemaError
from reviewtrust.evaluation.annotation_agreement import annotation_agreement


def _records(annotator, *rows):
    return [dict(row, annotator=annotator, guideline_version=GUIDELINE_VERSION, note="") for row in rows]


def test_aspect_agreement_aligns_ids_and_compares_evidence_separately():
    items = [AnnotationItem("Pin tốt.", identity={"row_id": "synthetic:1"}),
             AnnotationItem("...", identity={"row_id": "synthetic:2"})]
    a = {"row_id": "synthetic:1", "pairs": [{"pair": "BATTERY#POSITIVE", "spans": [[0, 7]]}]}
    b = {"row_id": "synthetic:1", "pairs": [{"pair": "BATTERY#POSITIVE", "spans": [[0, 8]]}]}
    empty = {"row_id": "synthetic:2", "pairs": []}
    left, right = _records("SV1", a, empty), _records("SV2", empty, b)
    report = annotation_agreement("aspect", items, left, right)
    assert report["exact_pair_set"] == 1
    assert report["exact_pair_set_and_spans"] == 0.5
    assert report["aspect_presence"]["BATTERY"]["kappa"] == 1
    assert report["aspect_presence"]["SCREEN"]["kappa"] is None
    for invalid in (right[:1], [right[0], right[0]], left):
        with pytest.raises(SchemaError):
            annotation_agreement("aspect", items, left, invalid)


def test_match_agreement_checks_identity_and_reports_natural_and_swap():
    identity = {"row_id": "synthetic:1", "pairing": "own"}
    swap = {**identity, "pairing": "swap"}
    items = [AnnotationItem("Ví dụ", identity=identity), AnnotationItem("Ví dụ", identity=swap)]
    first = dict(identity, item_id=1, match="MATCH")
    second = dict(swap, item_id=2, match="MISMATCH")
    left = _records("SV1", first, second)
    right = _records("SV2", dict(second, match="MATCH"), first)
    report = annotation_agreement("match", items, left, right)
    assert report["natural"]["support"] == report["swap"]["support"] == 1
    assert report["overall"]["confusion"] == [[1, 0, 0], [1, 0, 0], [0, 0, 0]]
    assert report["natural"]["kappa"] is None
    assert report["overall"]["kappa"] == 0
    with pytest.raises(SchemaError, match="original task"):
        annotation_agreement("match", items, left, _records("SV2", first, dict(second, pairing="own")))


def test_spam_agreement_separates_live_and_anchor_after_alignment():
    items = [
        AnnotationItem("a", identity={"source": "LIVE_FACTS.json"}),
        AnnotationItem("b", identity={"row_id": "synthetic:1"}),
        AnnotationItem("c", identity={"source": "LIVE_V3_FACTS.json"}),
    ]
    left = _records("SV1", {"item_id": 1, "spam_label": 0}, {"item_id": 2, "spam_label": 1},
                    {"item_id": 3, "spam_label": 3})
    right = _records("SV2", *left[::-1])
    report = annotation_agreement("spam", items, left, right)
    assert report["live"]["support"] == 2 and report["live"]["kappa"] == 1
    assert report["anchor"]["support"] == 1 and report["anchor"]["kappa"] is None
    assert report["live"]["sv1_support"] == [1, 0, 0, 1]


def test_type_agreement_aligns_product_indexes():
    items = [AnnotationItem("", identity={"product_index": i}) for i in (10, 11)]
    rows = [{"product_index": i, "type": label} for i, label in zip((10, 11), PRODUCT_TYPES[:2], strict=True)]
    report = annotation_agreement("type", items, _records("SV1", *rows), _records("SV2", *rows[::-1]))
    assert report["support"] == 2
    assert report["observed_agreement"] == report["kappa"] == 1
