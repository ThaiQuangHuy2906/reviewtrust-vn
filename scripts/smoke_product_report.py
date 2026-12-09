"""Exercise the real M1 + I0 with a team-authored product and save only aggregate evidence."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient

from reviewtrust.serving.app import create_app
from reviewtrust.training.registry import code_identity


def main() -> None:
    """Check both claim polarities, evidence and web availability in process."""
    texts = [
        "Pin dùng rất tốt, dùng từ sáng tới tối vẫn còn pin.",
        "Pin tốt và dùng thoải mái cả ngày.",
        "Pin yếu, mau hết pin sau khi sạc.",
        "Pin không tốt, chỉ dùng được vài tiếng.",
        "Màn hình đẹp, màu sắc rõ ràng.",
        "Màn hình đẹp và sắc nét khi xem phim.",
        "Màn hình không đẹp, màu bị nhạt khi nhìn nghiêng.",
        "Màn hình xấu và bị nhòe khi đọc chữ.",
    ]
    with TestClient(create_app(bundle_mode="legacy")) as client:
        readiness = client.get("/readyz")
        assert readiness.status_code == 200, "The real M1 bundle and segmenter must be ready."
        page = client.get("/", follow_redirects=False)
        assert page.status_code == 200 and 'id="product-form"' in page.text
        review_page = client.get("/review.html")
        assert review_page.status_code == 200 and 'id="review-form"' in review_page.text
        response = client.post("/api/v1/product/analyze", json={
            "product": {"name": "Điện thoại Mẫu A", "category": "Điện Thoai - Máy Tính"},
            "reviews": [{"text": text} for text in texts],
        })
        assert response.status_code == 200, f"Product endpoint returned HTTP {response.status_code}."
        report = response.json()
        assert report["versions"]["relevance_mode"] == "display_only"
        guard_warnings = {"M1_UNCALIBRATED_SMOKE", "CONTEXT_NOT_USED_M1"}
        assert guard_warnings <= set(report["warnings"])
        assert "CONTEXT_MODEL_NOT_DEPLOYED" not in report["warnings"]
        assert any(
            row["match"] is not None and row["match"]["status"] != "NOT_CHECKED" for row in report["reviews"]
        ), "The reviewed product type list must recognize the sample."
        assert report["counts"]["context_mismatch"] == 0
        unknown = client.post("/api/v1/product/analyze", json={"product": {}, "reviews": [{"text": texts[0]}]})
        assert unknown.status_code == 200 and "CONTEXT_NOT_CHECKED" in unknown.json()["warnings"]
        assert "M1_UNCALIBRATED_SMOKE" in unknown.json()["warnings"]
        assert "CONTEXT_NOT_USED_M1" not in unknown.json()["warnings"]
        evidence_count = 0
        for claim in report["strengths"] + report["weaknesses"]:
            for item in claim["evidence"]:
                assert item["clause"] in texts[int(item["review_id"][1:]) - 1]
                evidence_count += 1
        print(json.dumps({
            **code_identity(), "readiness_http": readiness.status_code, "dashboard_http": page.status_code,
            "review_page_http": review_page.status_code, "warnings": report["warnings"],
            "api_http": response.status_code, "bundle_id": report["bundle_id"], "versions": report["versions"],
            "counts": report["counts"], "strengths": len(report["strengths"]),
            "weaknesses": len(report["weaknesses"]), "evidence_count": evidence_count,
            "timing_ms": report["timing_ms"],
        }))
        assert report["strengths"] and report["weaknesses"], "Demo requires both claim polarities."


if __name__ == "__main__":
    main()
