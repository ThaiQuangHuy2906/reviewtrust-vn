"""Experimental case policy is explicit at the raw and serialization boundaries."""

import json
import unicodedata
from pathlib import Path

import numpy as np
import pytest

from reviewtrust.models.m1_experimental import (
    RawM1Adapter,
    export_experimental,
    load_experimental,
    make_experimental,
)
from reviewtrust.text.segment import load_segmenter_config


class SyntheticSegmenter:
    """Replace Java only; preserve visible case-dependent word boundaries."""

    config = load_segmenter_config()

    def normalize_tone(self, text):
        return text.replace("hòa", "hoà")

    def segment(self, text):
        return text.replace("hoà hợp", "hoà_hợp")


def test_raw_policy_distinguishes_B_and_C_and_preserves_display():
    raw = ["  HÒA HỢP &amp; PIN 😍 ", unicodedata.normalize("NFD", "hòa hợp")]
    b = RawM1Adapter("B", SyntheticSegmenter()).prepare(raw)
    c = RawM1Adapter("C", SyntheticSegmenter()).prepare(raw)
    assert c.display_text.tolist() == raw
    assert c.light_text.tolist() == b.light_text.tolist()
    assert b.segmented_text.iloc[0] == "HÒA HỢP & PIN 😍"
    assert c.segmented_text.iloc[0] == "hoà_hợp & pin 😍"
    assert c.segmented_text.iloc[1] == "hoà_hợp"


def test_raw_entity_case_is_not_assumed_invariant():
    adapter = RawM1Adapter("C", SyntheticSegmenter())
    frame = adapter.prepare(["pin &eacute;", "PIN &EACUTE;"])
    assert frame.light_text.iloc[0] == "pin é"
    assert frame.light_text.iloc[1] == "PIN &EACUTE;"
    assert frame.segmented_text.iloc[0] != frame.segmented_text.iloc[1]


@pytest.mark.parametrize("policy,balanced", [("A", False), ("B", False), ("C", False), ("C", True)])
def test_experimental_raw_roundtrip(tmp_path, policy, balanced):
    raw = ["Pin tốt 😍", "hòa hợp &amp; PIN", "giao hàng NHANH", "máy tệ"] * 4
    segmenter = SyntheticSegmenter()
    adapter = RawM1Adapter(policy, segmenter)
    model = make_experimental(policy, balanced=balanced).fit(adapter.prepare(raw), [0, 1, 2, 3] * 4)
    export_experimental(model, tmp_path / "model", policy=policy, balanced=balanced)
    loaded = load_experimental(tmp_path / "model")
    np.testing.assert_allclose(loaded.predict_raw(raw, segmenter=segmenter),
                               model.predict_proba(adapter.prepare(raw)), rtol=0, atol=1e-12)
    from reviewtrust.models.classical_bundle import load_m1
    with pytest.raises(ValueError, match="legacy"):
        load_m1(tmp_path / "model")


@pytest.mark.parametrize("policy,balanced", [("M1c", False), ("c", False), ("C", "balanced"), ("C", 1)])
def test_unsupported_factory_policy_is_rejected(policy, balanced):
    with pytest.raises(ValueError):
        make_experimental(policy, balanced=balanced)


@pytest.mark.parametrize("defect", ["version", "label_order", "nan", "shape", "hash", "policy", "unknown_key"])
def test_experimental_bundle_rejects_corruption(tmp_path, defect):
    import hashlib

    from reviewtrust.data.storage import json_bytes

    raw = ["pin tốt", "vỏ đẹp", "giao nhanh", "máy tệ"] * 4
    model = make_experimental("C").fit(RawM1Adapter("C", SyntheticSegmenter()).prepare(raw), [0, 1, 2, 3] * 4)
    directory = tmp_path / "bundle"
    export_experimental(model, directory, policy="C")
    card_path = directory / "card.json"
    card = json.loads(card_path.read_text(encoding="utf-8"))
    if defect == "version":
        card["schema_version"] = "future_v99"
    elif defect == "label_order":
        card["labels"].reverse()
    elif defect == "policy":
        card["case_position"] = "after_segment"
    elif defect == "unknown_key":
        card["unregistered"] = True
    card_path.write_bytes(json_bytes(card))
    if defect in ("nan", "shape", "hash"):
        np.save(directory / "intercepts.npy", np.array([np.nan] * 4 if defect == "nan" else [0.0]), allow_pickle=False)
    if defect != "hash":
        hashes = {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in directory.rglob("*") if p.is_file() and p.name != "manifest.json"}
        (directory / "manifest.json").write_bytes(json_bytes(hashes))
    with pytest.raises(ValueError):
        load_experimental(directory)


def test_delivered_A_still_loads_without_modifying_bytes():
    from reviewtrust.models.classical_bundle import load_m1

    directory = Path("models/baseline_m1_week6")
    if not directory.is_dir():
        pytest.skip("Private legacy bundle is not installed.")
    before = (directory / "manifest.json").read_bytes()
    result = load_m1(directory)
    assert result.word.lowercase is False and result.char.lowercase is False
    assert (directory / "manifest.json").read_bytes() == before
