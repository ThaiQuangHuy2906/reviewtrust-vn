"""Verify privacy and peer limits through the documented uvicorn configuration."""

import http.client
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_local_server_logs_metadata_and_ignores_forwarded_addresses(tmp_path):
    """Test the server layer that TestClient does not exercise."""
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    environment = dict(os.environ, VIETTRUST_BUNDLE=str(tmp_path / "missing"), PYTHONPATH=str(REPO / "src"))
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "--factory", "reviewtrust.serving.app:create_app",
         "--host", "127.0.0.1", "--port", str(port), "--no-access-log", "--no-proxy-headers",
         "--log-config", "configs/serving/logging_v1.yaml"],
        cwd=REPO, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )

    def request(path, *, method="GET", headers=None, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            response.read()
            return response.status
        finally:
            connection.close()

    try:
        deadline = time.monotonic() + 15
        while True:
            try:
                assert request("/healthz") == 200
                break
            except OSError:
                if process.poll() is not None or time.monotonic() >= deadline:
                    raise AssertionError("The local test server did not start.") from None
                time.sleep(0.05)
        assert request("/PRIVATE_PATH?review_text=PRIVATE_QUERY") == 404
        assert request("/healthz?review_text=PRIVATE_QUERY") == 200
        for index in range(21):
            status = request(
                "/api/v1/analyze", method="POST", body='{"review_text":"PRIVATE_BODY"}',
                headers={"Content-Type": "application/json", "X-Forwarded-For": f"198.51.100.{index}"},
            )
            assert status == (503 if index < 20 else 429)
    finally:
        process.terminate()
        try:
            stdout, stderr = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate(timeout=5)
    logs = stdout + stderr
    for private in ("PRIVATE_PATH", "PRIVATE_QUERY", "PRIVATE_BODY", "198.51.100."):
        assert private not in logs
    assert "route=/healthz status=200" in logs
    assert "route=unmatched status=404" in logs
    assert "code=RATE_LIMITED" in logs
    assert '"GET ' not in logs
    assert '"POST ' not in logs
