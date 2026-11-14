"""Check a local container or public B11 URL without saving review predictions."""

import argparse
import json
import math
from pathlib import Path
from urllib.parse import urlparse

import httpx


def main() -> None:
    """Check static assets, readiness and real inference with one authored sentence."""
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--expected-bundle", required=True)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    parsed = urlparse(args.url)
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password:
        raise ValueError("Use a public or loopback HTTP URL without credentials.")
    with httpx.Client(base_url=args.url.rstrip("/"), timeout=45, follow_redirects=True) as client:
        paths = ("/healthz", "/readyz", "/api/v1/model", "/", "/review.html", "/about.html",
                 "/css/app.css", "/js/review.js", "/js/contract.js")
        replies = {path: client.get(path) for path in paths}
        if any(reply.status_code != 200 for reply in replies.values()):
            raise RuntimeError("Trial endpoint failed.")
        for reply in replies.values():
            if reply.headers.get("x-content-type-options") != "nosniff":
                raise RuntimeError("Security headers missing.")
        model = replies["/api/v1/model"].json()
        if (
            model["bundle_id"] != args.expected_bundle
            or replies["/readyz"].json()["bundle_id"] != args.expected_bundle
            or model["calibration"]["applied"] is not False
            or model["context_used"] is not False
        ):
            raise RuntimeError("Unexpected serving identity.")
        reply = client.post("/api/v1/analyze", json={
            "review_text": "Tai nghe dùng để học, âm thanh rõ nhưng đeo lâu hơi nóng tai.",
            "product_description": "Tai nghe học trực tuyến do nhóm tự viết.",
        })
        if reply.status_code != 200:
            raise RuntimeError("Trial inference failed.")
        value = reply.json()
        probabilities = value["prediction"]["probabilities"]
        if (
            value["bundle_id"] != args.expected_bundle
            or set(probabilities) != {"NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"}
            or any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities.values())
            or abs(sum(probabilities.values()) - 1) > 1e-6
            or "CONTEXT_NOT_USED_M1" not in value["warnings"]
        ):
            raise RuntimeError("Trial inference contract failed.")
        evidence = {
            "version": "b11_http_smoke_v1", "bundle_id": model["bundle_id"],
            "model_id": model["model_id"], "calibrated": False,
            "endpoints": {path: response.status_code for path, response in replies.items()},
            "analyze_status": reply.status_code, "context_warning": True,
            "probability_invariants": True, "prediction_values_saved": False,
            "browser_layout_verified": False,
        }
    output = json.dumps(evidence, indent=2) + "\n"
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(output, encoding="utf-8")
    print(output, end="")


if __name__ == "__main__":
    main()
