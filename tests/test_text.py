"""D05 regression cases use self-written text only."""

import html
import random
import unicodedata

import pytest

from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import has_letter, normalize_with_offsets, project_light_v2, tone_normalize
from reviewtrust.text.units import prepare_text, word_units
from reviewtrust.text.windows import (
    PATHOLOGICAL_WORD_TRUNCATED,
    encode_description,
    encode_review,
    pack_windows,
    select_window_indices,
    token_coverage,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Pin &amp; sạc &amp;amp;", "Pin & sạc &amp;"),
        ("&#x1f469;\u200d&#x1f4bb; &lt;b&gt;", "👩‍💻 <b>"),
        (
            "  Tốt\t\n\u00a0 RỒI\x00\x7f\x9f 😃 👩‍👩‍👧‍👦!!! kooo 12 https://x.vn",
            "Tốt RỒI 😃 👩‍👩‍👧‍👦!!! kooo 12 https://x.vn",
        ),
        ("a \x00 b", "a  b"),  # control removal occurs AFTER whitespace collapse
        ("\x00 x \x00", " x "),
        ("\x85x\u2028y", "x y"),
        ("&notit; &bogus; &ampXYZ", "¬it; &bogus; &XYZ"),
        ("&#0; &#128;", "� €"),
        ("", ""),
    ],
)
def test_light_and_offset_views(raw, expected):
    assert project_light_v2(raw) == expected
    mapped = normalize_with_offsets(raw)
    assert mapped.text == expected
    assert len(mapped.raw_spans) == len(expected)
    assert all(0 <= a < b <= len(raw) for a, b in mapped.raw_spans)


def test_nfc_provenance_random_compositions():
    rng = random.Random(42)
    pieces = [
        "a",
        "ă",
        "ấ",
        "\u0301",
        "\u0323",
        "\u0306",
        "\u031b",
        "ᄀ",
        "ᅡ",
        "ᆨ",
        "&amp;",
        "&#769;",
        "\n",
        "\x00",
        "👩‍💻",
    ]
    for _ in range(250):
        raw = "".join(rng.choices(pieces, k=12))
        assert normalize_with_offsets(raw).text == project_light_v2(raw)


def test_entity_spans_are_complete_and_not_decoded_twice():
    raw = "A &amp;amp; B &NotEqualTilde; C"
    view = normalize_with_offsets(raw)
    amp = view.text.index("&")
    assert raw[slice(*view.raw_spans[amp])] == "&amp;"
    assert view.text[amp : amp + 5] == "&amp;"
    pos = view.text.index("≂")
    assert view.raw_spans[pos] == view.raw_spans[pos + 1]
    assert raw[slice(*view.raw_spans[pos])] == "&NotEqualTilde;"


def test_clause_offsets_with_entities_nfd_whitespace_and_newlines():
    raw = "  Pin &amp; sa\u0323c   tốt,\r\n  nhưng màn hình mờ!\nGiá &lt; 5. 123 😃;"
    clauses = clauses_v1(raw)
    assert [c.text for c in clauses] == ["Pin & sạc tốt,", "nhưng màn hình mờ!", "Giá < 5."]
    light = project_light_v2(raw)
    for clause in clauses:
        assert light[clause.start : clause.end] == clause.text
        assert project_light_v2(raw[clause.raw_start : clause.raw_end]) == clause.text
    assert raw[clauses[0].raw_start : clauses[0].raw_end] == "Pin &amp; sa\u0323c   tốt,"


@pytest.mark.parametrize("separator", ["\n", "\r\n", "\u2028", "&#10;", "&NewLine;"])
def test_clause_preserves_line_breaks_without_changing_step3(separator):
    raw = "Pin tốt" + separator + "Máy đẹp"
    assert project_light_v2(raw) == "Pin tốt Máy đẹp"
    assert [c.text for c in clauses_v1(raw)] == ["Pin tốt", "Máy đẹp"]


def test_connectors_whole_words_and_no_letter_clauses():
    raw = "Máy nhỏ NHƯNG pin bền tuy   nhiên hơi nặng mà vẫn đẹp song giá cao. songbird 123! 😃;"
    assert [c.text for c in clauses_v1(raw)] == [
        "Máy nhỏ",
        "NHƯNG pin bền",
        "tuy nhiên hơi nặng",
        "mà vẫn đẹp",
        "song giá cao.",
        "songbird 123!",
    ]
    assert not clauses_v1("123 😃!?;")
    assert has_letter("đ") and not has_letter("123👩‍💻")


def test_pipeline_paths_and_tone_table():
    class FakeSegmenter:
        def __init__(self):
            self.inputs = []

        def segment(self, text):
            self.inputs.append(text)
            return text.replace("hòa bình", "hoà_bình")

    segmenter = FakeSegmenter()
    raw = "  hòa bình &amp;amp; Ủy ban "
    expected = "hoà bình &amp; Uỷ ban"
    assert prepare_text(raw, "phobert", segmenter) == expected
    assert segmenter.inputs == [expected]
    for name in ("visobert", "bamibert", "uitnlp/visobert", "Qualcomm-AI-Research/BamiBERT"):
        assert prepare_text(raw, name, segmenter) == "hòa bình &amp; Ủy ban"
    assert len(segmenter.inputs) == 1
    assert word_units("pin_sạc tốt .", "phobert") == ["pin_sạc", "tốt", "."]
    assert word_units("pin sạc tốt.", "bamibert") == ["pin", "sạc", "tốt."]
    assert tone_normalize("hòa HÒA Ủy") == "hoà HÒA Uỷ"
    with pytest.raises(ValueError):
        prepare_text(raw, "phobert")
    with pytest.raises(ValueError):
        word_units("x", "unknown")


@pytest.mark.parametrize(
    ("review", "description", "expected"),
    [
        ("", "abcdef", 0),
        ("1234", "1234", 0),
        ("ABCDE", "xxabcdeyy", 1),
        ("abcdef", "abcde", 0.5),
        ("aaaaaaa", "aaaaa", 1),
        ("abcde", "", 0),
        (" A   B C ", "a b c", 1),
        ("&amp;", "&", 0),
    ],
)
def test_copy_containment_set_semantics(review, description, expected):
    assert copy_containment(review, description) == expected


def test_joint_tokenization_word_boundaries_and_coverage():
    # Boundary tokens cost extra; summing per-word counts would be wrong.
    count = lambda text: len(text) + text.count(" ")
    windows = pack_windows(["ab", "cd", "ef", "gh"], count, L=5)
    assert windows == [["ab"], ["cd"], ["ef"], ["gh"]]
    assert token_coverage(windows, [0, 3], count, L=5) == 0.5
    assert token_coverage([], [], count) == 0


@pytest.mark.parametrize(
    ("J", "K", "expected"),
    [
        (6, 3, [0, 3, 5]),
        (6, 4, [0, 2, 3, 5]),
        (6, 1, [0]),
        (0, 4, []),
        (3, 4, [0, 1, 2]),
        (4, 4, [0, 1, 2, 3]),
    ],
)
def test_half_up(J, K, expected):
    assert select_window_indices(J, K) == expected


def test_pathological_word_truncates_ids_and_reports_lost_coverage():
    encode = lambda text: list(text.encode("utf-8"))
    packed = pack_windows(["ab", "ééé", "cd"], lambda x: len(encode(x)), L=4)
    assert packed == [["ab"], ["ééé"], ["cd"]]
    result = encode_description(["ab", "ééé", "cd"], encode, L=4)
    assert result.input_ids == (tuple(encode("ab")), tuple(encode("ééé")[:4]), tuple(encode("cd")))
    assert result.token_coverage == 0.8
    assert result.warnings == (PATHOLOGICAL_WORD_TRUNCATED,)
    review = encode_review(["ééé", "ab"], encode, L=4)
    assert review.input_ids == tuple(encode("ééé")[:4])
    assert review.truncated and review.warnings == (PATHOLOGICAL_WORD_TRUNCATED,)
    review = encode_review(["ab", "cd", "ef"], encode, L=5)
    assert review.units == ("ab", "cd") and review.input_ids == tuple(encode("ab cd"))
    assert review.truncated and not review.warnings
    assert encode_review([], encode).input_ids == ()
    result = encode_description(["a"] * 10, encode, L=1, K=4)
    assert result.windows_total == 10 and result.windows_used == 4
    assert result.token_coverage == 0.4


def test_bad_window_parameters_fail():
    for J, K in ((-1, 4), (2, 0), (2.5, 2)):
        with pytest.raises(ValueError):
            select_window_indices(J, K)
    with pytest.raises(ValueError):
        pack_windows(["two words"], len)
    with pytest.raises(ValueError):
        pack_windows(["a"], len, L=255)
    with pytest.raises(ValueError):
        token_coverage([["a"]], [0, 0], len)


def test_independent_reference_normalization():
    raw = "  &amp;amp;\x00 \tma\u0300n\n👩‍💻  "
    expected = unicodedata.normalize("NFC", html.unescape(raw))
    expected = " ".join(expected.split())
    expected = "".join(c for c in expected if not (ord(c) < 32 or 127 <= ord(c) <= 159))
    assert project_light_v2(raw) == expected
