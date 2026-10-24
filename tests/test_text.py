"""project_light_v1 steps 1-3, diacritic helpers and copy containment on team-written strings."""

from __future__ import annotations

from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import (
    has_letter,
    has_vietnamese_diacritics,
    project_light_v1,
    strip_diacritics,
)


def test_nfd_becomes_nfc() -> None:
    nfd = "Pin trâu"
    out = project_light_v1(nfd)
    assert out == "Pin trâu" and len(out) == 8


def test_whitespace_and_controls() -> None:
    assert project_light_v1("  Giao hàng\t\tnhanh　\n") == "Giao hàng nhanh"
    assert project_light_v1("ok\x00\x7f\x85 tốt") == "ok tốt"  # NEL (\x85) is whitespace, NUL/DEL are removed
    # order of DATA_SPEC §9.1: control characters are removed after whitespace is collapsed
    assert project_light_v1("a \x01 b") == "a  b"
    assert project_light_v1(" \n\t ") == ""


def test_keeps_case_emoji_zwj_teencode_and_numbers() -> None:
    family = "\U0001F468‍\U0001F469‍\U0001F467"
    text = f"SP Ok lắmmm {family} ko đc 500k!!! https://x.vn"
    assert project_light_v1(text) == text


def test_has_letter() -> None:
    assert has_letter("ok") and has_letter("Đẹp") and not has_letter("😍😍 !!! 123")


def test_strip_diacritics_keeps_case() -> None:
    assert strip_diacritics("Điện Thoại đẹp quá") == "Dien Thoai dep qua"
    assert has_vietnamese_diacritics("đep") and not has_vietnamese_diacritics("pin trau qua")


def test_copy_containment() -> None:
    assert copy_containment("abcd", "abcd") == 0.0  # fewer than 5 characters
    assert copy_containment("Pin 5000mAh", "pin 5000mah sạc nhanh") == 1.0
    assert 0.0 < copy_containment("Pin 5000mAh rất tốt", "pin 5000mah") < 1.0
