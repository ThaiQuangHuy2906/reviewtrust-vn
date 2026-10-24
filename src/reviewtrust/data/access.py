"""Access guard for web collection: pacing, budgets, bounded retries and stop classification (decision D-40).

Every active request goes through :class:`GuardedFetcher`, which

* keeps at least ``min_interval_s`` between requests (one thread), a request budget and a runtime limit;
* retries only transient failures (network errors, HTTP 5xx), at most ``retries`` times with back-off;
* waits once for ``Retry-After`` on HTTP 429 (bounded) and stops at the next 429;
* stops the source at HTTP 401/403, a CAPTCHA or a login wall, raising :class:`AccessStopped` with the outcome.

The CAPTCHA and login-wall markers are the redirect paths actually observed on shopee.vn on 2026-10-24
(``/verify/captcha``, ``/verify/traffic/error?...is_logged_in=false``); they are evidence, not guesses about an API.
Nothing here tries to pass a challenge: a challenge always ends the run.
"""

from __future__ import annotations

import email.utils
import time
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

from reviewtrust.data.errors import CollectionStopped

CAPTCHA_MARKERS: tuple[str, ...] = ("/verify/captcha",)
LOGIN_MARKERS: tuple[str, ...] = ("/verify/traffic", "/buyer/login", "is_logged_in=false")


class Outcome(str, Enum):
    """Classification of one response."""

    OK = "ok"
    TRANSIENT = "transient"
    RATE_LIMITED = "rate_limited"
    FORBIDDEN = "forbidden"
    CAPTCHA = "captcha"
    LOGIN_WALL = "login_wall"
    NOT_FOUND = "not_found"
    UNEXPECTED = "unexpected"


STOP_OUTCOMES = frozenset({Outcome.FORBIDDEN, Outcome.CAPTCHA, Outcome.LOGIN_WALL})


def classify(status: int, final_url: str = "") -> Outcome:
    """Classify a response by its status and the URL it finally landed on (redirects reveal challenges)."""
    url = final_url.lower()
    if any(m in url for m in CAPTCHA_MARKERS):
        return Outcome.CAPTCHA
    if any(m in url for m in LOGIN_MARKERS):
        return Outcome.LOGIN_WALL
    if status == 200:
        return Outcome.OK
    if status == 429:
        return Outcome.RATE_LIMITED
    if status in (401, 403):
        return Outcome.FORBIDDEN
    if status == 404:
        return Outcome.NOT_FOUND
    if status == -1 or 500 <= status < 600:
        return Outcome.TRANSIENT
    return Outcome.UNEXPECTED


class AccessStopped(CollectionStopped):
    """The source refused or challenged us, or a budget ran out; ``outcome`` says which."""

    def __init__(self, outcome: str, message: str) -> None:
        super().__init__(f"{outcome}: {message}")
        self.outcome = outcome


@dataclass(frozen=True)
class Response:
    """What a fetch returned; ``status`` is -1 for a network error or timeout."""

    status: int
    final_url: str
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes = b""


class Fetch(Protocol):
    """GET ``url`` once (no retries) and report what happened."""

    def __call__(self, url: str, timeout: float) -> Response: ...


@dataclass(frozen=True)
class AccessPolicy:
    """Limits of one collection run (``configs/data/shopee_extra_v1.yaml``)."""

    min_interval_s: float = 3.0
    max_requests: int = 2000
    max_runtime_s: float = 240 * 60
    retries: int = 2
    timeout_s: float = 20.0
    max_retry_after_s: float = 300.0
    default_retry_after_s: float = 60.0


def retry_after_seconds(value: str | None, now: float | None = None) -> float | None:
    """Seconds from a ``Retry-After`` header (delta seconds or an HTTP date); None if absent or unreadable."""
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - (time.time() if now is None else now))


class GuardedFetcher:
    """Single-threaded polite fetcher that enforces an :class:`AccessPolicy`; counts outcomes, never bodies."""

    def __init__(
        self,
        policy: AccessPolicy,
        fetch: Fetch,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.policy, self.fetch, self.sleep, self.clock = policy, fetch, sleep, clock
        self.sent = 0
        self.outcomes: Counter[str] = Counter()
        self._start = clock()
        self._last: float | None = None
        self._rate_limited = False

    def _pace(self) -> None:
        if self.sent >= self.policy.max_requests:
            raise AccessStopped("budget", f"request budget of {self.policy.max_requests} reached")
        if self.clock() - self._start > self.policy.max_runtime_s:
            raise AccessStopped("runtime", f"runtime limit of {self.policy.max_runtime_s:.0f} s reached")
        if self._last is not None:
            wait = self._last + self.policy.min_interval_s - self.clock()
            if wait > 0:
                self.sleep(wait)

    def get(self, url: str) -> Response:
        """Fetch ``url`` under the policy; return an OK response or raise :class:`AccessStopped`."""
        transient = 0
        while True:
            self._pace()
            try:
                resp = self.fetch(url, self.policy.timeout_s)
            except (OSError, TimeoutError):
                resp = Response(-1, url)
            self._last = self.clock()
            self.sent += 1
            outcome = classify(resp.status, resp.final_url)
            self.outcomes[outcome.value] += 1
            path = url.split("?")[0]
            if outcome is Outcome.OK:
                return resp
            if outcome in STOP_OUTCOMES:
                raise AccessStopped(outcome.value, f"HTTP {resp.status} on {path}; the source is stopped")
            if outcome is Outcome.RATE_LIMITED:
                if self._rate_limited:
                    raise AccessStopped(outcome.value, f"second HTTP 429 on {path}; the source is stopped")
                self._rate_limited = True
                wait = retry_after_seconds(resp.headers.get("Retry-After"))
                wait = self.policy.default_retry_after_s if wait is None else wait
                if wait > self.policy.max_retry_after_s:
                    raise AccessStopped(outcome.value, f"Retry-After {wait:.0f} s exceeds the policy limit")
                self.sleep(wait)
                continue
            if outcome is Outcome.TRANSIENT and transient < self.policy.retries:
                transient += 1
                self.sleep(2.0 * transient * self.policy.min_interval_s)
                continue
            raise AccessStopped(outcome.value, f"HTTP {resp.status} on {path}")
