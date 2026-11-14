"""D07 counts official multiplicities and uses the registered token policies."""

import pytest

from reviewtrust.data.context_audit import measure_context, run_context_audit


class Words:
    all_special_ids = (0, 2, 3)
    unk_token_id = 3

    def encode(self, text, **kwargs):
        assert kwargs == {"add_special_tokens": False, "truncation": False}
        return [{"<special>": 0, "<unk>": 3}.get(word, 4) for word in text.split()]

    def __call__(self, text, **kwargs):
        ids = self.encode(text, add_special_tokens=False, truncation=False)
        return {"input_ids": ids, "special_tokens_mask": [int(token == 0) for token in ids]}


def test_row_weighting_and_coverage_use_all_windows():
    long = " ".join(["word"] * 1300)
    result = measure_context(["good"] * 3, [long, long, "short"], Words())
    assert result["eligible_rows"] == 3 and not result["m4_e_required_if_selected"]
    assert result["description_rows"]["token_coverage"]["count"] == 3
    assert result["unique_prepared_descriptions"]["token_coverage"]["count"] == 2
    assert result["description_rows"]["more_than_four_windows"] == 2
    # J=6/K=4 selects 0,2,3,5: 254+254+254+30 content tokens.
    assert result["description_rows"]["token_coverage"]["mean"] == pytest.approx((2 * 792 / 1300 + 1) / 3)


def test_missing_special_only_and_usable_descriptions():
    result = measure_context(["good"] * 4, ["", "<special>", "good", "<special> good"], Words())
    assert result["eligible_rows"] == 2 and result["ineligible_rows"] == 2
    assert result["m4_e_required_if_selected"]


def test_unknown_tokens_are_content_positions_not_empty_input():
    result = measure_context(["<unk>", "known"], ["<unk>", "known"], Words())
    assert result["eligible_rows"] == result["usable_review_rows"] == 2
    assert result["unknown_only_review_rows"] == 1


def test_review_truncation_threshold_is_strict():
    reviews = [" ".join(["long"] * 255)] + ["short"] * 99
    result = measure_context(reviews, ["description"] * 100, Words())
    assert result["truncated_reviews"] == 1
    assert not result["head_tail_ablation_required"]
    assert measure_context(reviews[:-1], ["description"] * 99, Words())["head_tail_ablation_required"]


def test_audit_refuses_existing_output_before_corpus_access(tmp_path, monkeypatch):
    from reviewtrust.data import context_audit

    output = tmp_path / "existing.json"
    output.write_bytes(b"frozen")
    monkeypatch.setattr(context_audit, "verify_corpora", lambda *a: pytest.fail("Must stop before data"))
    with pytest.raises(FileExistsError):
        run_context_audit(tmp_path / "absent", output)
    assert output.read_bytes() == b"frozen"


@pytest.mark.parametrize("reviews,descriptions", [([], []), (["x"], []), (["x"], [None])])
def test_bad_populations_are_rejected(reviews, descriptions):
    with pytest.raises((TypeError, ValueError)):
        measure_context(reviews, descriptions, Words())
