"""Static integration and privacy boundaries; model behavior stays in B04 tests."""

from pathlib import Path

from fastapi.testclient import TestClient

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
        text = path.read_text(encoding="utf-8")
        for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "localStorage", "sessionStorage",
                          "console.log", "eval("):
            # About page truthfully names absent storage; executable files may not use it.
            if path.suffix == ".js":
                assert forbidden not in text
        assert 'src="https://' not in text
        assert 'href="https://' not in text if path.suffix == ".css" else True
