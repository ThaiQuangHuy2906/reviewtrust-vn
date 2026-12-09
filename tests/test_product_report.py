"""Check the product endpoint through the existing FastAPI application."""

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.insight.lexicon import Lexicon
from reviewtrust.product.report import ProductReportService
from reviewtrust.serving.app import create_app


def _prediction(text):
    return {
        "probabilities": {"NO-SPAM": 0.7, "SPAM-1": 0.1, "SPAM-2": 0.1, "SPAM-3": 0.1},
        "label": "NO-SPAM", "decision_state": "NO_SPAM_TOP", "spam_probability": 1 - 0.7,
    }


@pytest.fixture
def client():
    app = create_app(bundle_mode="legacy")
    app.state.ready = True
    app.state.bundle = None
    app.state.product_reports = ProductReportService(
        _prediction, lambda text: text.replace(".", ""),
        Lexicon({"BATTERY": {"pin"}}, {"tốt": 1, "xấu": -1}),
        bundle_id="synthetic", model_id="M1", types={}, mode="display_only",
    )
    return TestClient(app)


def _post(client, rows, product=None):
    return client.post("/api/v1/product/analyze", json={"product": product or {}, "reviews": rows})


def test_product_report_endpoint(client):
    response = _post(client, [{"text": "Pin tốt."}, {"text": ""}, {"text": "Pin tốt."}, {"text": 3}])
    assert response.status_code == 200
    data = response.json()
    assert data["counts"]["submitted"] == 4 and data["counts"]["valid"] == 2
    assert [row["review_id"] for row in data["reviews"]] == ["r1", "r3"]
    assert [error["code"] for error in data["errors"]] == ["EMPTY_REVIEW", "INVALID_TYPE"]
    assert data["strengths"][0]["count"] == 2
    assert data["strengths"][0]["evidence"][0]["clause"] == "Pin tốt."
    assert data["reviews"][0]["match"]["status"] == "NOT_CHECKED"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("model_id", ["M1", "M1_experimental", "M4"])
@pytest.mark.parametrize(("product", "m1_context", "m4_warning"), [
    ({}, False, "CONTEXT_MISSING"),
    ({"description": None, "category": None}, False, "CONTEXT_MISSING"),
    ({"description": ""}, True, "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"),
    ({"description": " \t\n "}, True, "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"),
    ({"description": "&nbsp;"}, True, "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"),
    ({"description": "\x00 \x00"}, True, "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"),
    ({"description": "Điện thoại có màn hình lớn."}, True, "CONTEXT_MODEL_NOT_DEPLOYED"),
    ({"category": "Điện Thoai - Máy Tính"}, True, "CONTEXT_MISSING"),
])
def test_product_report_context_warnings(client, model_id, product, m1_context, m4_warning):
    client.app.state.product_reports.model_id = model_id
    response = _post(client, [{"text": "Pin tốt."}], product)
    assert response.status_code == 200
    data = response.json()
    assert data["versions"]["guard_model_id"] == model_id
    codes = data["warnings"]
    context_codes = {
        "M1_UNCALIBRATED_SMOKE", "CONTEXT_NOT_USED_M1", "CONTEXT_MISSING",
        "CONTEXT_UNUSABLE_AFTER_PREPROCESSING", "CONTEXT_MODEL_NOT_DEPLOYED",
    }
    if model_id == "M4":
        expected = {m4_warning}
    else:
        expected = {"M1_UNCALIBRATED_SMOKE"}
        if m1_context:
            expected.add("CONTEXT_NOT_USED_M1")
    assert set(codes) & context_codes == expected
    assert {"CONTEXT_NOT_CHECKED", "FEW_USABLE_REVIEWS"} <= set(codes)
    assert len(codes) == len(set(codes))


def test_product_request_openapi_references_resolve(client):
    spec = client.get("/openapi.json").json()
    body = spec["paths"]["/api/v1/product/analyze"]["post"]["requestBody"]
    assert body["required"] is True
    seen = set()

    def resolve(schema):
        if isinstance(schema, list):
            for item in schema:
                resolve(item)
        if not isinstance(schema, dict):
            return
        ref = schema.get("$ref")
        if ref and ref not in seen:
            assert ref.startswith("#/components/schemas/")
            seen.add(ref)
            target = spec
            for key in ref[2:].split("/"):
                target = target[key]
            resolve(target)
        for value in schema.values():
            resolve(value)

    resolve(body["content"]["application/json"]["schema"])
    assert "#/components/schemas/ProductContext" in seen
    assert "#/components/schemas/ProductReview" in seen


def test_reviewed_matchgate_reports_mismatch_without_filtering(client, tmp_path):
    root = Path(__file__).resolve().parents[1]
    relevance = shutil.copytree(root / "configs/relevance", tmp_path / "relevance")
    types, mode = load_matchgate_policy(relevance)
    client.app.state.product_reports.types = types
    client.app.state.product_reports.mode = mode
    response = _post(client, [{"text": "Đĩa CD dùng ổn."}], {"name": "Điện thoại mẫu"})
    assert response.status_code == 200
    data = response.json()
    assert data["versions"]["relevance_mode"] == "display_only"
    assert data["reviews"][0]["match"]["status"] == "MISMATCH"
    assert data["reviews"][0]["bucket"] == "product"
    type_file = relevance / "product_types_v1.yaml"
    type_file.write_bytes(type_file.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="type hash"):
        load_matchgate_policy(relevance)


@pytest.mark.parametrize(("count", "status"), [(100, 200), (101, 413)])
def test_review_count(client, count, status):
    assert _post(client, [{"text": "Pin tốt"}] * count).status_code == status


@pytest.mark.parametrize(("rows", "code"), [
    ([{"text": "x", "review_id": "a"}, {"text": "x", "review_id": "a"}], "DUPLICATE_REVIEW_ID"),
    ([{"text": "x", "review_id": "a"}, {"text": "x"}], "BAD_REVIEW_ID"),
    ([{"text": "x", "review_id": "x/y"}], "BAD_REVIEW_ID"),
    ([{"text": "x", "review_id": None}], "BAD_REVIEW_ID"),
    ([{"text": " "}], "NO_VALID_REVIEW"),
    ([{"text": "x" * 1_001}] * 100, "PAYLOAD_TOO_LARGE"),
    ([{"text": "x", "unexpected": "private"}], "UNKNOWN_FIELD"),
])
def test_request_errors(client, rows, code):
    response = _post(client, rows)
    assert response.json()["code"] == code
    assert "private" not in response.text


def test_body_size_checked_before_json(client):
    response = client.post("/api/v1/product/analyze", headers={"Content-Type": "application/json"},
                           content=b"x" * (1024 * 1024 + 1))
    assert response.status_code == 413 and response.json()["code"] == "PAYLOAD_TOO_LARGE"


def test_bad_distribution_fails_closed(client):
    client.app.state.product_reports.guard = lambda _: {**_prediction(""), "spam_probability": 0.89}
    response = _post(client, [{"text": "Pin tốt"}])
    assert response.status_code == 500 and response.json()["code"] == "INFERENCE_FAILED"


def test_product_worker_timeout_is_retryable(client, monkeypatch):
    async def timeout(*_):
        raise TimeoutError

    monkeypatch.setattr("reviewtrust.serving.app._run_worker", timeout)
    response = _post(client, [{"text": "Pin tốt"}])
    assert response.status_code == 504 and response.json()["retryable"]
