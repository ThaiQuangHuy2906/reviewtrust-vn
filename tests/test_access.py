"""Access guard with a fake fetch and a fake clock (no network)."""

from __future__ import annotations

import pytest

from reviewtrust.data.access import (
    AccessPolicy,
    AccessStopped,
    GuardedFetcher,
    Outcome,
    Response,
    classify,
    retry_after_seconds,
)


class Clock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.now += s

    def __call__(self) -> float:
        return self.now


class Script:
    """Returns queued responses in order and records the URLs it was asked for."""

    def __init__(self, *responses: Response | Exception) -> None:
        self.queue = list(responses)
        self.urls: list[str] = []

    def __call__(self, url: str, timeout: float) -> Response:
        self.urls.append(url)
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def ok(url: str = "https://x.test/a") -> Response:
    return Response(200, url)


def guard(script: Script, **kw: float) -> tuple[GuardedFetcher, Clock]:
    clock = Clock()
    return GuardedFetcher(AccessPolicy(**kw), script, clock.sleep, clock), clock  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("status", "url", "expected"),
    [
        (200, "https://shopee.vn/verify/captcha?anti_bot_tracking_id=x&scene=crawler_item", Outcome.CAPTCHA),
        (200, "https://shopee.vn/verify/traffic/error?is_logged_in=false&type=4", Outcome.LOGIN_WALL),
        (200, "https://shopee.vn/buyer/login?next=x", Outcome.LOGIN_WALL),
        (200, "https://x.test/ok", Outcome.OK),
        (403, "", Outcome.FORBIDDEN),
        (401, "", Outcome.FORBIDDEN),
        (429, "", Outcome.RATE_LIMITED),
        (503, "", Outcome.TRANSIENT),
        (-1, "", Outcome.TRANSIENT),
        (404, "", Outcome.NOT_FOUND),
        (302, "", Outcome.UNEXPECTED),
    ],
)
def test_classify(status: int, url: str, expected: Outcome) -> None:
    assert classify(status, url) is expected


def test_pacing_between_requests() -> None:
    fetcher, clock = guard(Script(ok(), ok(), ok()), min_interval_s=3.0)
    for _ in range(3):
        fetcher.get("https://x.test/a")
    assert clock.sleeps == [3.0, 3.0] and fetcher.sent == 3


@pytest.mark.parametrize(
    "landing", ["https://shopee.vn/verify/captcha?x=1", "https://shopee.vn/verify/traffic/error?y"]
)
def test_challenge_stops_without_retry(landing: str) -> None:
    script = Script(Response(200, landing), ok())
    fetcher, _ = guard(script)
    with pytest.raises(AccessStopped) as err:
        fetcher.get("https://shopee.vn/")
    assert err.value.outcome in ("captcha", "login_wall") and len(script.urls) == 1


def test_forbidden_stops() -> None:
    script = Script(Response(403, "https://x.test/a"), ok())
    with pytest.raises(AccessStopped, match="forbidden"):
        guard(script)[0].get("https://x.test/a")
    assert len(script.urls) == 1


def test_429_waits_retry_after_once_then_stops() -> None:
    script = Script(Response(429, "u", {"Retry-After": "7"}), ok(), Response(429, "u", {}))
    fetcher, clock = guard(script, min_interval_s=0.0)
    assert fetcher.get("https://x.test/a").status == 200 and 7.0 in clock.sleeps
    with pytest.raises(AccessStopped, match="second HTTP 429"):
        fetcher.get("https://x.test/b")


def test_429_with_long_retry_after_stops() -> None:
    with pytest.raises(AccessStopped, match="exceeds"):
        guard(Script(Response(429, "u", {"Retry-After": "9999"})))[0].get("https://x.test/a")


def test_transient_retries_are_bounded() -> None:
    fetcher, _ = guard(Script(Response(503, "u"), TimeoutError(), ok()), retries=2)
    assert fetcher.get("https://x.test/a").status == 200 and fetcher.outcomes["transient"] == 2
    with pytest.raises(AccessStopped, match="transient"):
        guard(Script(Response(500, "u"), Response(502, "u"), Response(504, "u")), retries=2)[0].get(
            "https://x.test/a"
        )


def test_budget_and_runtime_limits() -> None:
    fetcher, _ = guard(Script(ok(), ok()), max_requests=1)
    fetcher.get("https://x.test/a")
    with pytest.raises(AccessStopped, match="budget"):
        fetcher.get("https://x.test/b")
    slow, clock = guard(Script(ok(), ok()), max_runtime_s=5.0, min_interval_s=3.0)
    slow.get("https://x.test/a")
    clock.now = 10.0
    with pytest.raises(AccessStopped, match="runtime"):
        slow.get("https://x.test/b")


def test_retry_after_parsing() -> None:
    assert retry_after_seconds("12") == 12.0
    assert retry_after_seconds(None) is None and retry_after_seconds("soon") is None
    assert retry_after_seconds("Sat, 24 Oct 2026 08:00:30 GMT", now=1792828800.0) == pytest.approx(30.0)
