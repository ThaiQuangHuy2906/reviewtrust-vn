"""Cross-language parity regression tests between Python preprocessing and JS simulation math (VT-05)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v2

_ROOT = Path(__file__).resolve().parents[1]
_NODE = shutil.which("node")

_NORM_CASES = [
    "",
    "  A &amp;lt; B\t\nC\x07  ",
    "&eacute;",
    "&Eacute;&nbsp;&copy;&mdash;&trade;",
    "&eacute",
    "&notanentity; &amp;eacute;",
    "&#1114112;",
    "&#x110000;",
    "&#0;",
    "&#13;",
    "&#128; &#147; &#151; &#159;",
    "&#55296; &#57343;",
    "&#7; &#31; &#127; &#65534;",
    "&#65; &#x1F600;",
    "e\u0301 a\u0300 o\u031b\u0301",
    "a\x1cb\x1dc\x1ed\x1fe\x85f\u2003g\u3000h",
    "a \x00 b",
    "Hàng   đẹp & chắc chắn!!! Giao \"nhanh\" 👍  ",
]

_COPY_CASES = [
    ("😀😀😀", "😀😀😀"),
    ("😀😀😀😀", "😀😀😀😀"),
    ("😀😀😀😀😀", "😀😀😀😀😀"),
    ("Pin trâu dùng tốt", "Pin trâu dùng tốt cả ngày"),
    ("e\u0301e\u0301e\u0301e\u0301", "éééé"),
    ("e\u0301e\u0301e\u0301e\u0301e\u0301", "ééééé"),
    ("A \x00 B C D", "a b c d"),
    ("&#1114112;&#1114112;&#1114112;", "&#1114112;&#1114112;&#1114112;"),
    ("&eacute;&eacute;&eacute;&eacute;&eacute;", "ÉÉÉÉÉ"),
    ("Hàng đẹp &amp; bền lắm 👍", "hàng đẹp & bền lắm 👍👍👍"),
]


@pytest.mark.skipif(_NODE is None, reason="Node.js runtime required for JS/Python parity check.")
def test_js_sim_math_matches_python_normalize_and_copy_containment() -> None:
    """Shared web/js/sim-math.mjs matches Python project_light_v2 and copy_containment on edge cases."""
    script = (
        "import { projectLightV2, copyContainment5Gram } from './web/js/sim-math.mjs';"
        "const input = JSON.parse(process.argv[1]);"
        "const norm = input.norm.map((s) => projectLightV2(s));"
        "const copy = input.copy.map(([r, d]) => copyContainment5Gram(r, d));"
        "process.stdout.write(JSON.stringify({ norm, copy }));"
    )
    payload = json.dumps({"norm": _NORM_CASES, "copy": _COPY_CASES}, ensure_ascii=False)
    proc = subprocess.run(
        [_NODE or "node", "--input-type=module", "-e", script, payload],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    js_out = json.loads(proc.stdout)

    for idx, raw in enumerate(_NORM_CASES):
        expected = project_light_v2(raw)
        assert js_out["norm"][idx] == expected, f"Mismatch on norm case {idx}: {raw!r}"

    for idx, (rev, desc) in enumerate(_COPY_CASES):
        expected_copy = copy_containment(project_light_v2(rev), project_light_v2(desc))
        assert js_out["copy"][idx] == pytest.approx(expected_copy, abs=1e-12), (
            f"Mismatch on copy case {idx}: ({rev!r}, {desc!r})"
        )
