"""Architecture and tokenization contracts, with no downloaded model resources."""

from pathlib import Path

import numpy as np
import pytest


class FakeTokenizer:
    """Two characters per token makes whole-word truncation observable."""

    pad_token_id = 1

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def encode(self, text, add_special_tokens=False, truncation=False):
        ids = [4 + ord(char) % 20 for word in text.split() for char in word]
        return [0, *ids, 2] if add_special_tokens else ids

    def build_inputs_with_special_tokens(self, ids):
        return [0, *ids, 2]

    def get_special_tokens_mask(self, ids, already_has_special_tokens=False):
        return [1, *([0] * len(ids)), 1]

    def __call__(self, text, *, max_length, **kwargs):
        content = self.encode(text)[:max_length - 2]
        return {
            "input_ids": [0, *content, 2],
            "special_tokens_mask": [1, *([0] * len(content)), 1],
        }


def test_adapter_keeps_whole_units_and_word_ids():
    from reviewtrust.models.backbones import BACKBONES, TokenizerAdapter, load_backbone_specs

    specs = load_backbone_specs(Path("configs/backbones.yaml"))
    assert specs["phobert"].revision == "01daacda68afe13d83023d16ec647239e344a1e6"
    assert specs["phobert"].use_fast is False
    assert set(BACKBONES) == {"phobert", "visobert", "bamibert"}
    assert BACKBONES["phobert"] == specs["phobert"]
    adapter = TokenizerAdapter(FakeTokenizer(), "visobert")
    encoded = adapter.encode_units(["ab", "cde", "f" * 250])
    assert encoded.input_ids == (0, 21, 22, 23, 4, 5, 2)
    assert encoded.word_ids == (None, 0, 0, 1, 1, 1, None)
    assert encoded.special_tokens_mask == (1, 0, 0, 0, 0, 0, 1)
    assert encoded.attention_mask == (1,) * 7
    assert encoded.truncated
    pathological = adapter.encode_units(["x" * 255])
    assert len(pathological.input_ids) == 256
    assert pathological.warnings == ("PATHOLOGICAL_WORD_TRUNCATED",)
    description, windows = adapter.encode_description_prepared(" ".join(["x" * 200] * 6))
    assert len(description) == 4 and windows.indices == (0, 2, 3, 5)
    assert all(len(item.input_ids) <= 256 for item in description)
    with pytest.raises(ValueError, match="content"):
        adapter.encode_raw("   ")


@pytest.mark.parametrize("backbone", ["visobert", "bamibert"])
def test_adapter_supports_rust_tokenizer_without_legacy_special_token_builder(backbone):
    transformers = pytest.importorskip("transformers")
    tokenizers = pytest.importorskip("tokenizers")
    from reviewtrust.models.backbones import TokenizerAdapter

    backend = tokenizers.Tokenizer(tokenizers.models.WordLevel(
        {"<s>": 0, "<pad>": 1, "</s>": 2, "<unk>": 3, "pin": 4, "rất": 5, "tốt": 6},
        unk_token="<unk>",
    ))
    backend.pre_tokenizer = tokenizers.pre_tokenizers.WhitespaceSplit()
    backend.post_processor = tokenizers.processors.TemplateProcessing(
        single="<s> $A </s>", special_tokens=[("<s>", 0), ("</s>", 2)],
    )
    tokenizer = transformers.PreTrainedTokenizerFast(
        tokenizer_object=backend, bos_token="<s>", eos_token="</s>",
        pad_token="<pad>", unk_token="<unk>",
    )
    assert not hasattr(tokenizer, "build_inputs_with_special_tokens")
    encoded = TokenizerAdapter(tokenizer, backbone).encode_units(["pin"] * 253 + ["rất", "tốt"])
    assert encoded.input_ids == (0, *([4] * 253), 5, 2)
    assert encoded.word_ids == (None, *range(254), None)
    assert encoded.special_tokens_mask == (1, *([0] * 254), 1)
    assert encoded.attention_mask == (1,) * 256
    assert encoded.truncated


def test_backbone_loader_forwards_only_pinned_revision(monkeypatch):
    pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    from reviewtrust.models.backbones import load_backbone, load_backbone_specs, load_tokenizer

    calls = []
    monkeypatch.setattr(transformers.AutoModel, "from_pretrained", lambda *a, **kw: calls.append((a, kw)))
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", lambda *a, **kw: calls.append((a, kw)))
    spec = load_backbone_specs()["phobert"]
    load_backbone(spec, local_files_only=True)
    load_tokenizer(spec, local_files_only=True)
    assert all(call[1]["revision"] == spec.revision for call in calls)
    assert all(call[1]["trust_remote_code"] is False for call in calls)
    assert calls[-1][1]["use_fast"] is False


def tiny_encoder():
    from transformers import RobertaConfig, RobertaModel

    return RobertaModel(RobertaConfig(
        vocab_size=32, hidden_size=768, num_hidden_layers=1, num_attention_heads=12,
        intermediate_size=24, max_position_embeddings=260, hidden_dropout_prob=0.0,
        attention_probs_dropout_prob=0.0, pad_token_id=1,
    ), add_pooling_layer=False)


def test_masked_mean_excludes_padding_and_special_tokens():
    torch = pytest.importorskip("torch")
    from reviewtrust.models.neural import masked_mean

    hidden = torch.tensor([[[100.0, 100.0], [2.0, 4.0], [4.0, 8.0], [99.0, 99.0]]])
    attention = torch.tensor([[1, 1, 1, 0]])
    specials = torch.tensor([[1, 0, 0, 1]])
    result = masked_mean(hidden, attention.bool() & ~specials.bool())
    assert torch.equal(result, torch.tensor([[3.0, 6.0]]))
    assert torch.equal(masked_mean(hidden, torch.zeros_like(attention)), torch.zeros(1, 2))


def test_models_shapes_context_mask_and_unknown_category():
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.models.neural import InsightModel, M4Model, M5Model

    torch.set_num_threads(1)
    inputs = {
        "input_ids": torch.tensor([[0, 4, 5, 2, 1], [0, 6, 7, 8, 2]]),
        "attention_mask": torch.tensor([[1, 1, 1, 1, 0], [1, 1, 1, 1, 1]]),
        "special_tokens_mask": torch.tensor([[1, 0, 0, 1, 1], [1, 0, 0, 0, 1]]),
    }
    assert M4Model(tiny_encoder())(**inputs).shape == (2, 4)
    assert InsightModel(tiny_encoder())(**inputs).shape == (2, 30)
    model = M5Model(tiny_encoder(), category_count=2).eval()
    context = {
        "description_embeddings": torch.randn(2, 3, 768),
        "description_mask": torch.tensor([[1, 1, 0], [1, 0, 0]]),
        "category_ids": torch.tensor([0, 1]),
        "copy_containment": torch.tensor([0.2, 0.5]),
    }
    first = model(**inputs, **context)
    context["description_embeddings"] = context["description_embeddings"].clone()
    context["description_embeddings"][~context["description_mask"].bool()] = 12345.0
    assert torch.equal(first, model(**inputs, **context))
    assert first.shape == (2, 4)
    assert torch.equal(model.category_embedding.weight[0], torch.zeros(32))
    first.sum().backward()
    assert torch.equal(model.category_embedding.weight.grad[0], torch.zeros(32))
    assert model.fusion[0].in_features == 1057
    with pytest.raises(ValueError, match="window"):
        model(**inputs, **{**context, "description_mask": torch.zeros(2, 3)})
    with pytest.raises(ValueError, match="containment"):
        model(**inputs, **{**context, "copy_containment": torch.tensor([-0.1, 0.5])})


def test_m5_context_modes_isolate_ablation_branches():
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.models.neural import M5Model

    torch.set_num_threads(1)
    inputs = {
        "input_ids": torch.tensor([[0, 4, 5, 2, 1], [0, 6, 7, 8, 2]]),
        "attention_mask": torch.tensor([[1, 1, 1, 1, 0], [1, 1, 1, 1, 1]]),
        "special_tokens_mask": torch.tensor([[1, 0, 0, 1, 1], [1, 0, 0, 0, 1]]),
    }
    base_context = {
        "description_embeddings": torch.randn(2, 2, 768),
        "description_mask": torch.tensor([[1, 1], [1, 0]]),
        "category_ids": torch.tensor([1, 2]),
        "copy_containment": torch.tensor([0.2, 0.8]),
    }

    cat_only = M5Model(tiny_encoder(), category_count=2, context_mode="category_only").eval()
    out_a = cat_only(**inputs, **base_context)
    out_b = cat_only(
        **inputs,
        **{
            **base_context,
            "description_embeddings": torch.randn(2, 2, 768) * 5.0,
            "copy_containment": torch.tensor([0.9, 0.0]),
        },
    )
    assert torch.equal(out_a, out_b)

    desc_only = M5Model(tiny_encoder(), category_count=2, context_mode="description_only").eval()
    assert torch.equal(
        desc_only(**inputs, **base_context),
        desc_only(**inputs, **{**base_context, "category_ids": torch.tensor([0, 0])}),
    )

    no_copy = M5Model(tiny_encoder(), category_count=2, context_mode="no_copy_signal").eval()
    assert torch.equal(
        no_copy(**inputs, **base_context),
        no_copy(**inputs, **{**base_context, "copy_containment": torch.tensor([0.0, 0.0])}),
    )

    with pytest.raises(ValueError, match="context mode"):
        M5Model(tiny_encoder(), category_count=2, context_mode="invalid")  # type: ignore[arg-type]


def test_losses_are_fitting_local_and_logit_adjustment_is_loss_only():
    torch = pytest.importorskip("torch")
    from reviewtrust.models.losses import make_loss

    counts = [8, 4, 2, 1]
    logits = torch.tensor([[0.1, 0.3, -0.2, 0.7], [0.4, -0.3, 0.1, 0.2]], requires_grad=True)
    targets = torch.tensor([0, 3])
    original = logits.detach().clone()
    balanced = make_loss("L1", counts)
    expected = torch.tensor([15 / 32, 15 / 16, 15 / 8, 15 / 4])
    assert torch.allclose(balanced.weights, expected)
    adjusted = make_loss("L2", counts)
    expected_loss = torch.nn.functional.cross_entropy(logits + torch.log(torch.tensor([8, 4, 2, 1]) / 15), targets)
    assert torch.allclose(adjusted(logits, targets), expected_loss)
    assert torch.equal(original, logits.detach())
    assert make_loss("L0", counts)(logits, targets).isfinite()
    with pytest.raises(ValueError, match="class"):
        make_loss("L2", [8, 4, 2, 0])
    with pytest.raises(ValueError):
        make_loss("L1", [8, 4, 2, -1])


def test_frozen_description_encoder_has_no_gradients():
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from reviewtrust.models.neural import encode_description_windows

    encoder = tiny_encoder().train()
    batch = {
        "input_ids": torch.tensor([[0, 4, 5, 2]]),
        "attention_mask": torch.ones(1, 4, dtype=torch.long),
        "special_tokens_mask": torch.tensor([[1, 0, 0, 1]]),
    }
    embeddings = encode_description_windows(encoder, batch)
    assert embeddings.shape == (1, 768) and not embeddings.requires_grad
    assert not encoder.training
    assert not any(parameter.requires_grad for parameter in encoder.parameters())
    assert np.isfinite(embeddings.numpy()).all()
