"""Static integration and privacy boundaries; model behavior stays in B04 tests."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette import responses

from reviewtrust.serving.app import create_app

ROOT = Path(__file__).resolve().parents[1]


def test_trial_pages_available_even_when_model_not_ready(tmp_path: Path) -> None:
    with TestClient(create_app(tmp_path / "missing")) as client:
        assert client.get("/readyz").status_code == 503
        home = client.get("/", follow_redirects=False)
        assert home.status_code == 200
        assert 'id="product-form"' in home.text
        assert 'id="review-form"' in client.get("/review.html").text
        for path, content_type in (
            ("/review.html", "text/html"), ("/about.html", "text/html"),
            ("/css/app.css", "text/css"), ("/js/review.js", "javascript"),
            ("/js/contract.js", "javascript"),
        ):
            reply = client.get(path)
            assert reply.status_code == 200
            assert content_type in reply.headers["content-type"]
            assert "default-src 'self'" in reply.headers["content-security-policy"]
            assert reply.headers["x-content-type-options"] == "nosniff"
        assert client.get("/healthz").status_code == 200
        assert client.get("/docs").status_code == 200


@pytest.mark.parametrize("asset", ["product-contract.mjs", "batch-contract.mjs"])
def test_es_module_media_type_is_independent_of_platform(asset, monkeypatch):
    platform_guess = responses.guess_type

    def guess_type(path):
        if Path(path).suffix == ".mjs":
            return "text/plain", None
        return platform_guess(path)

    monkeypatch.setattr(responses, "guess_type", guess_type)
    client = TestClient(create_app())
    path = f"/js/{asset}"
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/javascript; charset=utf-8"
    assert response.headers["x-content-type-options"] == "nosniff"
    head = client.head(path)
    assert head.status_code == 200 and head.content == b""
    assert head.headers["content-type"] == response.headers["content-type"]
    cached = client.get(path, headers={"If-None-Match": response.headers["etag"]})
    assert cached.status_code == 304 and cached.content == b""


def test_static_files_do_not_expose_repository_or_symlink(tmp_path: Path) -> None:
    # Test a symlink in an isolated static root without modifying the real web tree.
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles

    web = tmp_path / "web"
    web.mkdir()
    private = tmp_path / "private.txt"
    private.write_text("private-sentinel")
    try:
        (web / "linked.txt").symlink_to(private)
    except OSError:
        pass  # Windows can require privileges; traversal checks below always run.
    app = FastAPI()
    app.mount("/", StaticFiles(directory=web, follow_symlink=False))
    with TestClient(app) as client:
        for path in ("/linked.txt", "/%2e%2e/private.txt", "/..%2fprivate.txt"):
            assert client.get(path).status_code == 404
    with TestClient(create_app(tmp_path / "missing")) as client:
        for path in ("/configs/serving/model_v1.yaml", "/.git/config", "/src/reviewtrust/serving/app.py",
                     "/%2e%2e/README.md", "/models/m1_c_none_d82/card.json", "/README.md"):
            assert client.get(path).status_code == 404


def test_frontend_has_no_unsafe_sinks_or_runtime_third_party_assets() -> None:
    for path in (ROOT / "web").rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() == ".woff2":
            # Self-hosted WOFF2 fonts: verify WOFF2 magic header rather than decoding binary as UTF-8.
            assert path.read_bytes()[:4] == b"wOF2", f"Invalid WOFF2 font header: {path}"
            continue
        text = path.read_text(encoding="utf-8")
        for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "localStorage", "sessionStorage",
                          "console.log", "eval("):
            # About page truthfully names absent storage; executable files may not use it.
            if path.suffix in {".js", ".mjs"}:
                assert forbidden not in text
        assert 'src="https://' not in text
        assert 'href="https://' not in text if path.suffix == ".css" else True
        assert 'url("https://' not in text and "url('https://" not in text if path.suffix == ".css" else True


def test_self_hosted_woff2_fonts_and_license_served_with_canonical_headers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fonts_css = (ROOT / "web/css/fonts.css").read_text(encoding="utf-8")
    font_urls = re.findall(r'url\("(/fonts/[^"]+\.woff2)"\)', fonts_css)
    assert len(font_urls) == 22

    platform_guess = responses.guess_type

    def guess_type(path: str | Path) -> tuple[str | None, str | None]:
        if Path(path).suffix.lower() == ".woff2":
            return "application/octet-stream", None
        return platform_guess(path)

    monkeypatch.setattr(responses, "guess_type", guess_type)

    with TestClient(create_app(tmp_path / "missing")) as client:
        first_etag: str | None = None
        for idx, url in enumerate(font_urls):
            reply = client.get(url)
            assert reply.status_code == 200, f"Failed to fetch font: {url}"
            assert reply.headers["content-type"] == "font/woff2"
            assert reply.headers["x-content-type-options"] == "nosniff"
            assert "default-src 'self'" in reply.headers["content-security-policy"]
            assert reply.content[:4] == b"wOF2", f"Invalid WOFF2 magic bytes for {url}"
            if idx == 0:
                first_etag = reply.headers["etag"]

        head = client.head(font_urls[0])
        assert head.status_code == 200 and head.content == b""
        assert head.headers["content-type"] == "font/woff2"
        assert first_etag is not None
        cached = client.get(font_urls[0], headers={"If-None-Match": first_etag})
        assert cached.status_code == 304 and cached.content == b""

        license_reply = client.get("/fonts/OFL-1.1.txt")
        assert license_reply.status_code == 200
        assert license_reply.headers["x-content-type-options"] == "nosniff"
        assert "SIL OPEN FONT LICENSE Version 1.1" in license_reply.text
        assert "The Inter Project Authors" in license_reply.text
        assert "The Plus Jakarta Sans Project Authors" in license_reply.text
        assert "The JetBrains Mono Project Authors" in license_reply.text
