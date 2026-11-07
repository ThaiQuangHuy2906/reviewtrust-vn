"""Local integration with pinned tokenizer resources and self-written text."""

from pathlib import Path

import pytest
import yaml

from reviewtrust.text.units import word_units
from reviewtrust.text.windows import encode_description, encode_review


@pytest.mark.slow
@pytest.mark.parametrize("name", ["phobert", "visobert", "bamibert"])
def test_pinned_tokenizer_whole_word_budget(name):
    directory = Path(".cache/d05-tokenizers") / name
    if not directory.is_dir():
        pytest.skip("Pinned tokenizer resources are not installed in the local D05 cache.")
    from transformers import AutoTokenizer

    config = yaml.safe_load(Path("configs/backbones.yaml").read_text(encoding="utf-8"))
    spec = config["backbones"][name]
    tokenizer = AutoTokenizer.from_pretrained(
        directory,
        use_fast=spec.get("use_fast", True),
        local_files_only=True,
        trust_remote_code=False,
    )
    if name == "phobert":
        assert type(tokenizer).__name__ == "PhobertTokenizer"
    # These fixtures are already prepared. Pipeline branching has its own test.
    sentence = (
        "Pin sạc tốt nhưng màn_hình hơi mờ . 👩‍💻 "
        if name == "phobert"
        else "Pin sạc tốt nhưng màn hình hơi mờ. 👩‍💻 "
    )
    units = word_units(sentence * 180, name)
    encode = lambda text: tokenizer.encode(text, add_special_tokens=False, truncation=False)
    review = encode_review(units, encode)
    description = encode_description(units, encode)
    assert tokenizer.num_special_tokens_to_add(pair=False) == 2
    assert review.truncated and not review.warnings
    assert tuple(encode(" ".join(review.units))) == review.input_ids
    assert len(tokenizer.encode(" ".join(review.units), add_special_tokens=True)) <= 256
    assert len(encode(" ".join(units[: len(review.units) + 1]))) > 254
    assert description.windows_total > 4 and description.windows_used == 4
    assert 0 < description.token_coverage < 1
    assert all(len(ids) + 2 <= 256 for ids in description.input_ids)
