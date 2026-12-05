"""N18 robustness transforms follow ML_SPEC 11 and are reproducible per row."""

import codecs
import csv
import io
import unicodedata
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from reviewtrust.constants import LABELS
from reviewtrust.evaluation import robustness

CONFIG = Path("configs/robustness/robustness_v1.yaml")
TAB = chr(9)


def cfg() -> dict:
    return robustness.load_robustness_config(CONFIG)


def dictionary() -> dict[str, str]:
    return robustness.load_teencode(CONFIG.parent / cfg()["teencode_dictionary"])


def test_no_diacritics_removes_every_mark_and_keeps_case():
    assert robustness.remove_diacritics("Điện thoại RẤT tốt, ưng ý quá!") == "Dien thoai RAT tot, ung y qua!"
    assert robustness.remove_diacritics("ăâêôơư ĂÂÊÔƠƯ đĐ") == "aaeoou AAEOOU dD"
    decomposed = unicodedata.normalize("NFD", "Sản phẩm đẹp")
    assert robustness.remove_diacritics(decomposed) == "San pham dep"
    assert robustness.remove_diacritics("Hàng ok 👍️") == "Hang ok 👍️"  # emoji variation selector kept


def test_teencode_replaces_each_matching_word_and_keeps_case():
    words = {"không": "ko", "được": "dc", "quá": "wa"}
    assert robustness.teencode("Không được, không ổn. QUÁ tệ quá", words) == "Ko dc, ko ổn. WA tệ wa"
    assert robustness.teencode("khôngthể", words) == "khôngthể"
    assert robustness.teencode(unicodedata.normalize("NFD", "được"), words) == "dc"


def test_repeated_characters_lengthen_final_vowels_of_ten_percent_of_words():
    text = " ".join(["tốt"] * 7 + ["bền", "rẻ", "đẹp", "xxx"])
    changed = robustness.repeat_characters(text, np.random.default_rng(1), rate=.1, extra=2)
    tokens = changed.split()
    assert len(tokens) == 11 and sum(token != original for token, original in zip(tokens, text.split())) == 1
    lengthened = next(token for token, original in zip(tokens, text.split()) if token != original)
    assert lengthened in ("tốốốt", "bềềền", "rẻẻẻ", "đẹẹẹp")
    assert robustness.repeat_characters("xxx 123", np.random.default_rng(1), rate=.1, extra=2) == "xxx 123"
    assert robustness.repeat_characters("ok", np.random.default_rng(1), rate=.1, extra=2) == "oook"


def test_spacing_punctuation_removes_spaces_and_doubles_marks():
    rng = np.random.default_rng(3)
    changed = robustness.spacing_punctuation("Tốt. Giao nhanh, đóng gói kỹ!\nSẽ mua lại.", rng, rate=.1)
    assert changed.replace("..", ".").replace(",,", ",").replace("!!", "!") == "Tốt.Giao nhanh,đóng gói kỹ!\nSẽ mua lại."
    assert len(changed) == len("Tốt.Giao nhanh,đóng gói kỹ!\nSẽ mua lại.") + 1
    assert robustness.spacing_punctuation("không dấu câu", rng, rate=.1) == "không dấu câu"


def test_row_generator_depends_only_on_seed_and_row():
    first = robustness.row_generator(2031, "train:5").integers(0, 1 << 30, size=4)
    again = robustness.row_generator(2031, "train:5").integers(0, 1 << 30, size=4)
    other = robustness.row_generator(2031, "train:6").integers(0, 1 << 30, size=4)
    assert first.tolist() == again.tolist() != other.tolist()


def test_frozen_dictionary_and_config_are_registered():
    current = cfg()
    assert current["word_rate"] == .1 and current["punctuation_rate"] == .1 and current["repeat_extra"] == 2
    words = dictionary()
    assert {"không": "ko", "được": "dc", "quá": "wa"}.items() <= words.items()
    assert all(key == key.lower() for key in words)


@pytest.mark.parametrize("change", [
    {"status": "draft"}, {"seed": "2031"}, {"word_rate": 0}, {"teencode_dictionary_sha256": "0" * 64},
    {"spot_check_size": 50.0},
])
def test_config_rejects_changes(tmp_path, change):
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document.update(change)
    path = tmp_path / "robustness_v1.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    (tmp_path / document["teencode_dictionary"]).write_bytes((CONFIG.parent / "teencode_v1.yaml").read_bytes())
    with pytest.raises(ValueError):
        robustness.load_robustness_config(path)


@pytest.mark.parametrize("entries", [
    [{"standard": "Không", "teencode": "ko"}], [{"standard": "không", "teencode": "không"}],
    [{"standard": "không", "teencode": "ko"}, {"standard": "không", "teencode": "k"}],
    [{"standard": "hai từ", "teencode": "x"}], [{"standard": "không", "teencode": "ko", "note": "x"}], [],
])
def test_dictionary_rejects_malformed_entries(tmp_path, entries):
    path = tmp_path / "teencode.yaml"
    path.write_text(yaml.safe_dump({"version": "teencode_v1", "entries": entries}, allow_unicode=True),
                    encoding="utf-8")
    with pytest.raises(ValueError):
        robustness.load_teencode(path)


def train_frame() -> pd.DataFrame:
    texts = ["Hàng tốt, giao nhanh. Rất hài lòng", "không được như mô tả", "ok", "đẹp quá. sẽ mua lại!"]
    return pd.DataFrame({"row_id": [f"train:{index}" for index in range(80)],
                         "label": [index % 4 for index in range(80)],
                         "review_text": [texts[index % 4] + f" {index}" for index in range(80)]})


def test_spot_check_sample_is_reproducible_and_only_shows_changed_rows():
    current = {**cfg(), "spot_check_size": 5}
    items = robustness.spot_check_sample(train_frame(), current, dictionary())
    assert items == robustness.spot_check_sample(train_frame(), current, dictionary())
    assert [item["transform"] for item in items] == [name for name in robustness.TRANSFORMS for _ in range(5)]
    assert all(item["original"] != item["transformed"] for item in items)
    assert all(item["gold_label"] == 0 for item in items if item["transform"] == "repeated_characters")
    for name in robustness.TRANSFORMS:
        rows = [int(item["row_id"].split(":")[1]) for item in items if item["transform"] == name]
        assert rows == sorted(rows)


def test_sheet_round_trip_and_summary_rejects_a_transform_with_any_yes():
    risky = robustness.spot_check_sheet([{
        "transform": "teencode", "item": 1, "row_id": "train:0", "gold_label": 3, "original": "=SUM(A1)",
        "transformed": "-1+1", "label_can_change": "", "note": "@x",
    }], LABELS)
    assert risky.startswith(codecs.BOM_UTF8 + b"transform")
    assert next(csv.reader(io.StringIO(risky.decode("utf-8-sig").splitlines()[1]), delimiter=TAB)) == [
        "teencode", "1", "train:0", "SPAM-3", "'=SUM(A1)", "'-1+1", "", "'@x"]
    current = {**cfg(), "spot_check_size": 3}
    items = robustness.spot_check_sample(train_frame(), current, dictionary())
    sheet = robustness.spot_check_sheet(items, LABELS)
    with pytest.raises(ValueError, match="yes or no"):
        robustness.summarize_spot_check(sheet, items, 3)
    lines = sheet.decode("utf-8-sig").splitlines()
    header = lines[0].split("\t")
    column = header.index("label_can_change")
    filled = [lines[0]]
    for number, line in enumerate(lines[1:]):
        cells = line.split("\t")
        cells[column] = "yes" if number == 0 else "no"
        filled.append("\t".join(cells))
    result = robustness.summarize_spot_check(("\n".join(filled) + "\n").encode("utf-8-sig"), items, 3)
    assert result[robustness.TRANSFORMS[0]] == {"checked": 3, "label_can_change": 1, "decision": "rejected"}
    assert all(result[name]["decision"] == "accepted" for name in robustness.TRANSFORMS[1:])
    with pytest.raises(ValueError, match="registered sample"):
        robustness.summarize_spot_check(("\n".join(filled) + "\n").encode("utf-8-sig"), items[::-1], 3)


def test_dictionary_hash_is_recorded_in_the_config():
    digest = sha256((CONFIG.parent / "teencode_v1.yaml").read_bytes()).hexdigest()
    assert cfg()["teencode_dictionary_sha256"] == digest
