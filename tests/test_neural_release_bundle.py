"""Exercise candidate publishing, validation and real tiny-model CPU serving."""

import hashlib
import importlib.util
import socket
from pathlib import Path

import numpy as np
import pytest
import torch
import yaml
from fastapi.testclient import TestClient
from safetensors.torch import save_file
from transformers import AutoModel, BertConfig, BertTokenizer

import reviewtrust.serving.app as app_module
from reviewtrust.aggregation.aggregate import VALIDATED_CATEGORY
from reviewtrust.constants import CATEGORIES, LABELS, PAIRS
from reviewtrust.models.neural import InsightModel, M4Model
from reviewtrust.serving import release_bundle as bundle
from reviewtrust.serving.neural import load_fp32_weights
from reviewtrust.text.segment import sha256_file
from reviewtrust.training.calibration_run import _softmax_f64, predict_logits_fp32
from reviewtrust.training.neural import NeuralExample

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def candidate_inputs(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("build_bundle", ROOT / "scripts/build_bundle.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    resources = tmp_path / "sources"
    resources.mkdir()
    files = {}
    for name in bundle.FROZEN_RESOURCES:
        if name.startswith("lexicon"):
            files[name] = ROOT / "configs/insight" / name
        elif name.startswith(("product_types", "matchgate")):
            files[name] = ROOT / "configs/relevance" / name
        else:
            files[name] = ROOT / name
    config = yaml.safe_load(files[bundle.SEGMENTER_CONFIG].read_bytes())
    for i, name in enumerate(config["files"]):
        file = resources / f"wseg-{i}"
        file.write_bytes(f"Synthetic segmenter file {i}".encode())
        files[f"segmenter/{name}"] = file
        config["files"][name] = sha256_file(file)
    segmenter_config = resources / "segmenter.yaml"
    segmenter_config.write_text(yaml.safe_dump(config), encoding="utf-8")
    files[bundle.SEGMENTER_CONFIG] = segmenter_config
    monkeypatch.setitem(bundle.FROZEN_RESOURCES, bundle.SEGMENTER_CONFIG, sha256_file(segmenter_config))

    tokens = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "pin", "tốt", "màn", "hình", ",", "."]
    vocab = resources / "vocab.txt"
    vocab.write_text("\n".join(tokens) + "\n", encoding="utf-8")
    tokenizer = BertTokenizer(vocab=str(vocab), do_lower_case=False)
    tokenizer.save_pretrained(resources)
    backbone = BertConfig(
        vocab_size=len(tokens), hidden_size=768, num_hidden_layers=0,
        num_attention_heads=12, intermediate_size=32, max_position_embeddings=256,
    )
    backbone.save_pretrained(resources)
    token_files = ("config.json", "tokenizer.json", "tokenizer_config.json")
    for name in token_files:
        files[f"tokenizer/{name}"] = resources / name
    monkeypatch.setattr(bundle, "TOKENIZER_FILES", {name: sha256_file(resources / name) for name in token_files})
    for name in bundle.LICENSE_FILES:
        path = resources / name
        path.write_text("Synthetic license fixture.")
        files[f"licenses/{name}"] = path
        monkeypatch.setitem(bundle.LICENSE_FILES, name, sha256_file(path))
    guard = M4Model(AutoModel.from_config(backbone)).eval()
    insight = InsightModel(AutoModel.from_config(backbone)).eval()
    with torch.no_grad():
        guard.classifier.bias.copy_(torch.tensor([5.0, 0.0, -1.0, -2.0]))
        insight.classifier.weight.zero_()
        insight.classifier.bias.fill_(-1)
        insight.classifier.bias[:2].fill_(0.5)
    for name, model in ((bundle.M4_WEIGHTS, guard), (bundle.I2_WEIGHTS, insight)):
        path = resources / Path(name).parent.name
        save_file(model.state_dict(), str(path))
        files[name] = path
        monkeypatch.setitem(bundle.WEIGHT_HASHES, name, sha256_file(path))
    card = {
        "stage": bundle.CANDIDATE_STAGE, "test_status": "pending_g4", "test_metrics": None,
        "backbone": bundle.BACKBONE, "models": {"M4": bundle.GUARD_HEAD, "I2": bundle.INSIGHT_HEAD},
        "calibration": bundle.CALIBRATION,
    }
    monkeypatch.setattr(builder, "_inputs", lambda *_: (files, card))
    return builder, tmp_path, files, guard


@pytest.fixture
def candidate(candidate_inputs):
    builder, root, _, _ = candidate_inputs
    target = root / "models/bundles/test"
    builder.publish_bundle(root, root, target, candidate=True)
    return target


def test_deterministic_publish_and_no_overwrite(candidate_inputs):
    builder, root, _, _ = candidate_inputs
    first, second = (root / "models/bundles" / name for name in ("one", "two"))
    identity = builder.publish_bundle(root, root, first, candidate=True)
    assert identity == builder.publish_bundle(root, root, second, candidate=True)
    assert (first / "manifest.json").read_bytes() == (second / "manifest.json").read_bytes()
    assert identity == hashlib.sha256((first / "manifest.json").read_bytes()).hexdigest()[:12]
    with pytest.raises(FileExistsError):
        builder.publish_bundle(root, root, first, candidate=True)
    with pytest.raises(ValueError, match="accepted release"):
        bundle.verify_neural_bundle(first)


def test_failed_build_cleans_its_stage(candidate_inputs):
    builder, root, files, _ = candidate_inputs
    files[bundle.M4_WEIGHTS] = root / "missing"
    target = root / "models/bundles/failed"
    with pytest.raises(FileNotFoundError):
        builder.publish_bundle(root, root, target, candidate=True)
    assert list(target.parent.iterdir()) == []


def test_default_release_startup_refuses_candidate(candidate, monkeypatch):
    monkeypatch.delenv("VIETTRUST_BUNDLE_MODE", raising=False)
    with TestClient(app_module.create_app(candidate)) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 503
        assert client.get("/api/v1/model").status_code == 503


def test_release_build_rejects_mismatched_g4_receipt(candidate_inputs, monkeypatch):
    builder, root, _, _ = candidate_inputs
    receipt = root / builder.EVENT_PATH / builder.SUMMARY_FILE
    receipt.parent.mkdir(parents=True)
    receipt.write_bytes(b"Different receipt.")
    monkeypatch.setattr(builder, "_git", lambda *_: b"{}")
    monkeypatch.setattr(builder, "g4_summary", lambda _: ({"event_receipt_sha256": "f" * 64}, {}))
    target = root / "models/bundles/invalid-release"
    with pytest.raises(ValueError, match="private receipt does not match"):
        builder.publish_bundle(root, root, target, candidate=False)
    assert list(target.parent.iterdir()) == []


def test_release_bundle_build_and_default_startup(candidate_inputs, monkeypatch):
    builder, root, _, _ = candidate_inputs
    manifest_src = ROOT / "reproducibility/metrics" / bundle.G4_MANIFEST
    manifest_data = bundle.read_json(manifest_src)
    receipt = root / builder.EVENT_PATH / builder.SUMMARY_FILE
    receipt.parent.mkdir(parents=True)
    receipt_payload = {
        "status": "recorded",
        "started_utc": manifest_data["started_utc"],
        "completed_utc": manifest_data["completed_utc"],
        "identity": {
            "version": builder.VERSION,
            "mode": "test",
            "code_commit": manifest_data["code_commit"],
            "freeze_tags": manifest_data["freeze_tags"],
            "input_receipts_sha256": manifest_data["input_receipts_sha256"],
        },
        "phases": manifest_data["phase_files_sha256"],
    }
    receipt_bytes = bundle.json_bytes(receipt_payload)
    receipt.write_bytes(receipt_bytes)
    receipt_hash = hashlib.sha256(receipt_bytes).hexdigest()

    def fake_git(_root, *args):
        if args[:2] == ("merge-base", "--is-ancestor"):
            return b""
        if args[0] == "show":
            filename = args[1].split("/")[-1]
            return (ROOT / "reproducibility/metrics" / filename).read_bytes()
        raise AssertionError(f"Unexpected git command: {args}")

    monkeypatch.setattr(builder, "_git", fake_git)
    monkeypatch.setattr(
        builder, "g4_summary",
        lambda _: ({**manifest_data, "event_receipt_sha256": receipt_hash}, {"reviewguard": {"model": "M4"}}),
    )
    monkeypatch.setattr(
        bundle, "g4_summary",
        lambda _: ({**manifest_data, "event_receipt_sha256": receipt_hash}, {"reviewguard": {"model": "M4"}}),
    )
    monkeypatch.setattr(
        builder, "sha256_file",
        lambda p: (
            manifest_data["input_receipts_sha256"][p.relative_to(root).as_posix()]
            if p.is_relative_to(root) and p.relative_to(root).as_posix() in manifest_data["input_receipts_sha256"]
            else sha256_file(p)
        ),
    )
    target = root / "models/bundles/release-test"
    bundle_id = builder.publish_bundle(root, root, target, candidate=False)
    verified = bundle.verify_neural_bundle(target, allow_candidate=False)
    assert verified.bundle_id == bundle_id
    assert verified.card["stage"] == bundle.RELEASE_STAGE
    assert verified.card["test_status"] == "evaluated"

    class Segmenter:
        def __init__(self, _path, *, resource_dir):
            self.config = {"version": "segmenter_v2"}

        def segment(self, text):
            return text

        def normalize_tone(self, text):
            return text

    monkeypatch.delenv("VIETTRUST_BUNDLE_MODE", raising=False)
    monkeypatch.setattr(app_module, "Segmenter", Segmenter)
    with TestClient(app_module.create_app(target)) as client:
        assert client.get("/readyz").json() == {"status": "ready", "bundle_id": bundle_id}
        meta = client.get("/api/v1/model").json()
        assert meta["stage"] == bundle.RELEASE_STAGE
        assert meta["test_evaluated"] is True
        assert meta["test_status"] == "evaluated"
        assert meta["warnings"] == []
        assert meta["test_metrics"] == {"reviewguard": {"model": "M4"}}
        assert meta["backbone"] == bundle.BACKBONE
        assert meta["window_policy"] == {"L": 254, "K": 4, "index_rounding": "half_up"}
        assert meta["insight_threshold"] == 0.5


@pytest.mark.parametrize("change", ["tamper", "missing", "extra", "traversal", "duplicate", "nonfinite"])
def test_validate_bundle_file_inventory(candidate, change):
    manifest = candidate / "manifest.json"
    if change == "tamper":
        (candidate / "labels.json").write_text("{}")
    elif change == "missing":
        (candidate / "labels.json").unlink()
    elif change == "extra":
        (candidate / "extra.txt").write_text("extra")
    elif change == "traversal":
        payload = bundle.read_json(manifest)
        payload["../outside"] = payload.pop("labels.json")
        manifest.write_bytes(bundle.json_bytes(payload))
    elif change == "duplicate":
        manifest.write_bytes(b'{"labels.json": 1, ' + manifest.read_bytes()[1:])
    else:
        manifest.write_bytes(b'{"invalid": 1e10000}')
    with pytest.raises(ValueError):
        bundle.verify_neural_bundle(candidate, allow_candidate=True)


@pytest.mark.parametrize(("name", "key"), [
    ("labels.json", "labels"), ("calibration.json", "M4"), ("insight/insight.json", "threshold"),
    ("preprocess.json", "backbone"), ("review_only/head.json", "checkpoint_sha256"),
])
def test_rehashed_wrong_identity_is_rejected(candidate, name, key):
    payload = candidate / name
    data = bundle.read_json(payload)
    data[key] = None
    payload.write_bytes(bundle.json_bytes(data))
    manifest = bundle.read_json(candidate / "manifest.json")
    manifest[name] = sha256_file(payload)
    (candidate / "manifest.json").write_bytes(bundle.json_bytes(manifest))
    with pytest.raises(ValueError, match="runtime metadata"):
        bundle.verify_neural_bundle(candidate, allow_candidate=True)


def test_bundle_rejects_linked_parent(candidate, tmp_path):
    link = tmp_path / "linked"
    try:
        link.symlink_to(candidate.parent, target_is_directory=True)
    except OSError:
        pytest.skip("Symlinks require privileges on this Windows installation.")
    with pytest.raises(ValueError, match="linked parents"):
        bundle.verify_neural_bundle(link / candidate.name, allow_candidate=True)


def test_strict_weights_reject_nonfinite_and_wrong_shape(tmp_path):
    path = tmp_path / "weights.safetensors"
    module = torch.nn.Linear(1, 1, bias=False)
    for tensor in (torch.tensor([[torch.inf]]), torch.zeros(2, 1), torch.zeros(1, 1, dtype=torch.float16)):
        save_file({"weight": tensor}, str(path))
        with pytest.raises(ValueError, match="tensor shape, dtype or value"):
            load_fp32_weights(module, path)


def test_local_candidate_inference_through_api(candidate, candidate_inputs, monkeypatch):
    _, _, _, reference_guard = candidate_inputs

    class Segmenter:
        calls = 0

        def __init__(self, path, *, resource_dir):
            self.config = {"version": "segmenter_v2"}
            assert path == candidate / bundle.SEGMENTER_CONFIG
            assert resource_dir == candidate / bundle.SEGMENTER_DIR
            type(self).calls += 1

        def segment(self, text):
            return text.replace(",", " , ").replace(".", " . ")

        def normalize_tone(self, text):
            return text

    connect = socket.socket.connect

    def reject_network(sock, address):
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return connect(sock, address)  # asyncio's wakeup socket on Windows
        raise AssertionError("A synthetic runtime attempted a network connection.")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    monkeypatch.setattr(app_module, "Segmenter", Segmenter)
    monkeypatch.setattr(app_module, "_ROOT", candidate)
    torch_threads = torch.get_num_threads()
    try:
        # TestClient exercises the complete lifespan and the API without opening a socket.
        app = app_module.create_app(candidate, bundle_mode="candidate")
        with TestClient(app) as client:
            ready = client.get("/readyz").json()
            meta = client.get("/api/v1/model").json()
            assert ready["status"] == "ready" and ready["bundle_id"] == meta["bundle_id"]
            assert meta["model_id"] == "M4" and meta["insight_model_id"] == "I2"
            assert meta["backbone"] == bundle.BACKBONE
            assert meta["window_policy"] == {"L": 254, "K": 4, "index_rounding": "half_up"}
            assert meta["insight_threshold"] == 0.5
            assert meta["calibration"] == {"applied": True, "temperature": bundle.CALIBRATION["M4"]["T"]}
            assert meta["test_status"] == "pending_g4" and not meta["test_evaluated"]
            aggregation = bundle.read_json(candidate / "aggregation.json")
            assert aggregation["supported_categories"] == [VALIDATED_CATEGORY]
            assert aggregation["known_categories"] == list(CATEGORIES)
            review = "Pin tốt, nhưng màn hình tối."
            response = client.post("/api/v1/analyze", json={"review_text": review, "product_description": "&#32;"})
            assert response.status_code == 200, response.text
            data = response.json()
            assert data["warnings"] == ["CONTEXT_UNUSABLE_AFTER_PREPROCESSING"]
            inference = app.state.inference
            assert inference.threshold == bundle.read_json(candidate / "insight/insight.json")["threshold"]
            assert inference.context_warning(None) == "CONTEXT_MISSING"
            assert inference.context_warning("") == "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"
            seen_chunks: list[int] = []
            original_segment = inference.segmenter.segment

            def recording_segment(value: str) -> str:
                seen_chunks.append(len(value.split()))
                if value == "NO_TOKEN_MARKER":
                    return "   "
                return original_segment(value)

            monkeypatch.setattr(inference.segmenter, "segment", recording_segment)
            assert inference.context_warning("Pin tốt " * 2000) == "CONTEXT_MODEL_NOT_DEPLOYED"
            assert seen_chunks == [64]
            empty_token = client.post("/api/v1/analyze", json={"review_text": "NO_TOKEN_MARKER"})
            assert empty_token.status_code == 422 and empty_token.json()["code"] == "EMPTY_REVIEW"
            monkeypatch.setattr(inference.segmenter, "segment", original_segment)
            original_encode = inference.adapter.encode_units

            def zero_content(_units):
                raise ValueError("A review must contain at least one usable content token.")

            monkeypatch.setattr(inference.adapter, "encode_units", zero_content)
            empty_encoded = client.post("/api/v1/analyze", json={"review_text": "Pin tốt"})
            assert empty_encoded.status_code == 422 and empty_encoded.json()["code"] == "EMPTY_REVIEW"
            monkeypatch.setattr(inference.adapter, "encode_units", original_encode)
            baked = inference.adapter.encode_raw(review, inference.segmenter)
            reference = inference.adapter.encode_prepared("Pin tốt ,  nhưng màn hình tối . ")
            assert baked == reference
            example = NeuralExample("fixture", reference.input_ids, reference.special_tokens_mask, None)
            logits = predict_logits_fp32(
                reference_guard, [example], batch_size=32, pad_token_id=inference.adapter.pad_token_id,
                device=torch.device("cpu"),
            )
            expected = _softmax_f64(logits.astype(np.float64), data["calibration"]["temperature"])[0]
            np.testing.assert_allclose([data["prediction"]["probabilities"][key] for key in LABELS], expected, atol=1e-4, rtol=0)
            assert data["prediction"]["label"] == LABELS[expected.argmax()]
            assert data["diagnostics"]["review_tokens"] == len(reference.input_ids)
            pairs = inference.evidence(review)
            assert {pair.pair for pair in pairs} == set(PAIRS[:2])
            assert all(review[pair.raw_start:pair.raw_end] == "Pin tốt," for pair in pairs)
            monkeypatch.setattr(inference.segmenter, "segment", recording_segment)
            report = client.post("/api/v1/product/analyze", json={
                "product": {"name": "Điện thoại mẫu"},
                "reviews": [{"text": review}, {"text": 4}, {"text": "NO_TOKEN_MARKER"}],
            })
            assert report.status_code == 200 and report.json()["bundle_id"] == ready["bundle_id"]
            assert report.json()["counts"]["valid"] == 1
            assert report.json()["errors"] == [
                {"review_id": "r2", "code": "INVALID_TYPE"},
                {"review_id": "r3", "code": "EMPTY_REVIEW"},
            ]
            assert Segmenter.calls == 1
    finally:
        torch.set_num_threads(torch_threads)
