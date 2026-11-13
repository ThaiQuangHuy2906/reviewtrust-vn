"""Protect statistical denominators and the report's private-input boundary."""

from pathlib import Path

import numpy as np
import pytest

from reviewtrust.data.report_stats import build_report_statistics, cramers_v, describe, text_quality


def test_population_variance_and_interpolated_quartiles() -> None:
    result = describe([0, 1, 2, 3])
    assert result["variance"] == 1.25
    assert (result["q1"], result["median"], result["q3"], result["iqr"]) == (0.75, 1.5, 2.25, 1.5)
    assert describe([0, 0, 0, 0, 10])["outside_tukey_fences"] == 1
    for invalid in ([], [np.nan], [np.inf], [[1, 2]]):
        with pytest.raises(ValueError):
            describe(invalid)


def test_nominal_association_has_no_numeric_label_order() -> None:
    assert cramers_v([[10, 0], [0, 10]]) == 1
    assert cramers_v([[5, 5], [5, 5]]) == 0
    table = np.array([[10, 2, 5], [1, 8, 3]])
    assert cramers_v(table) == pytest.approx(cramers_v(table[:, [2, 0, 1]]))
    assert cramers_v([[10, 0, 0], [0, 10, 0], [0, 0, 0]]) == 1


def test_quality_distinguishes_duplicate_members_and_excess() -> None:
    result = text_quality(["á!", "a\u0301!", "á!", "pin &amp; sạc"])
    assert result["duplicate_groups"] == 1
    assert result["duplicate_member_rows"] == 3
    assert result["duplicate_excess_rows"] == 2
    assert result["counts"]["not_nfc"] == 1
    assert result["counts"]["html_entity_decoded"] == 1
    assert result["special_codepoints"] == 5
    assert "pin" not in str(result)


def test_existing_evidence_is_rejected_before_corpus_access(tmp_path: Path) -> None:
    evidence = tmp_path / "existing.json"
    evidence.write_text("unchanged", encoding="utf-8")
    with pytest.raises(FileExistsError):
        build_report_statistics(tmp_path / "missing-data", evidence, tmp_path / "missing-config")
    assert evidence.read_text(encoding="utf-8") == "unchanged"
