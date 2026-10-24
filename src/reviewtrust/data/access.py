"""Access guard for web collection: pacing, budgets, bounded retries and stop classification (D-40, D-41).

Every active request goes through :class:`GuardedFetcher`, which

* checks the URL against the site's ``robots.txt`` (:class:`RobotsRules`, wildcards and ``$`` included) and
  stops the source on a disallowed URL instead of sending it;
* keeps at least ``min_interval_s`` between requests (one thread), a request budget and a runtime limit;
* retries only transient failures (network errors, HTTP 5xx), at most ``retries`` times with back-off;
* waits once for ``Retry-After`` on HTTP 429 (bounded) and stops at the next 429;
* stops the source at HTTP 401/403, a CAPTCHA or a login wall, raising :class:`AccessStopped` with the
  outcome.

The CAPTCHA and login-wall markers are the redirect paths actually observed on shopee.vn on 2026-10-24
(``/verify/captcha``, ``/verify/traffic/error?...is_logged_in=false``); they are evidence, not guesses about
an API. Nothing here tries to pass a challenge: a challenge always ends the run.
"""

from __future__ import annotations

import email.utils
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from reviewtrust.data.errors import CollectionStopped
from reviewtrust.data.storage import atomic_write, json_bytes

CAPTCHA_MARKERS: tuple[str, ...] = ("/verify/captcha",)
LOGIN_MARKERS: tuple[str, ...] = ("/verify/traffic", "/buyer/login", "is_logged_in=false")


class Outcome(StrEnum):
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
    """Send one request (GET, or POST when ``data`` is given), no retries, and report what happened."""

    def __call__(
        self,
        url: str,
        timeout: float,
        data: bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Response: ...


def urllib_fetch(base_headers: Mapping[str, str]) -> Fetch:
    """A cookie-less urllib fetch that sends ``base_headers`` (plus per-request headers) on every request."""

    def fetch(
        url: str,
        timeout: float,
        data: bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Response:
        req = urllib.request.Request(
            url,
            data=data,
            headers={**base_headers, **(headers or {})},
            method="GET" if data is None else "POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return Response(
                    int(resp.status), resp.geturl(), dict(resp.headers.items()), bytes(resp.read())
                )
        except urllib.error.HTTPError as err:
            hdrs = dict(err.headers.items()) if err.headers is not None else {}
            return Response(int(err.code), err.geturl() or url, hdrs, b"")

    return fetch


# ----------------------------------------------------------------------------------------------- robots.txt
def _robots_regex(pattern: str) -> re.Pattern[str]:
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    return re.compile("".join(".*" if c == "*" else re.escape(c) for c in body) + ("$" if anchored else ""))


@dataclass(frozen=True)
class RobotsRules:
    """The ``robots.txt`` group that applies to one user-agent token (RFC 9309).

    Groups whose ``User-agent`` matches the token (case-insensitive substring of the product token) are
    merged; if none matches, the ``*`` groups are used. A URL path (with its query) is checked against every
    rule; the longest matching pattern wins and ``Allow`` wins a tie. ``*`` matches any sequence and a final
    ``$`` anchors the end. Paths are checked both as sent and percent-decoded; a disallow on either form
    disallows the URL.
    """

    rules: tuple[tuple[bool, str], ...]
    crawl_delay: float | None
    sha256: str

    @classmethod
    def parse(cls, text: str, agent_token: str) -> RobotsRules:
        groups: list[tuple[list[str], list[tuple[str, str]]]] = []
        agents: list[str] = []
        lines: list[tuple[str, str]] = []
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if lines:  # a user-agent line after rules starts a new group
                    groups.append((agents, lines))
                    agents, lines = [], []
                agents.append(value.lower())
            elif key in ("allow", "disallow", "crawl-delay") and agents:
                lines.append((key, value))
        if agents:
            groups.append((agents, lines))
        token = agent_token.lower()
        specific = [g for g in groups if any(a != "*" and a in token for a in g[0])]
        chosen = specific or [g for g in groups if "*" in g[0]]
        rules: list[tuple[bool, str]] = []
        delays: list[float] = []
        for _, group_lines in chosen:
            for key, value in group_lines:
                if key == "crawl-delay":
                    try:
                        delays.append(float(value))
                    except ValueError:
                        continue
                elif value:  # an empty Disallow allows everything and adds no rule
                    rules.append((key == "allow", value))
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return cls(tuple(rules), max(delays) if delays else None, digest)

    def _allowed(self, path: str) -> bool:
        best: tuple[int, bool] | None = None
        for allow, pattern in self.rules:
            if _robots_regex(pattern).match(path):
                key = (len(pattern), allow)
                if best is None or key > best:
                    best = key
        return True if best is None else best[1]

    def allows(self, url: str) -> bool:
        """Whether the rules allow fetching ``url`` (``/robots.txt`` itself is always allowed)."""
        parts = urllib.parse.urlsplit(url)
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        if parts.path == "/robots.txt":
            return True
        return self._allowed(path) and self._allowed(urllib.parse.unquote(path))


ALLOW_ALL = RobotsRules((), None, "")
"""Rules for a host whose ``robots.txt`` answered 4xx (RFC 9309: everything is allowed)."""


# ----------------------------------------------------------------------------------------------- disk cache
class DiskCache:
    """JSON responses (already reduced and sanitized by the adapter) cached under ``root``; a rerun reads
    them."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.hits = 0

    def json(self, name: str, fetch: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        path = self.root / name
        if path.exists():
            self.hits += 1
            loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            return loaded
        doc = fetch()
        atomic_write(path, json_bytes(doc))
        return doc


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

    @classmethod
    def from_config(cls, doc: Mapping[str, Any], crawl_delay: float | None = None) -> AccessPolicy:
        """Policy from a pool rule file (``budget`` and ``access`` sections); a larger Crawl-delay wins."""
        budget, access = doc["budget"], doc["access"]
        interval = float(budget["min_seconds_between_requests"])
        cap = budget["cap"]["data_requests"]  # null: no request cap (D-43); the runtime limit still applies
        return cls(
            min_interval_s=max(interval, crawl_delay or 0.0),
            max_requests=10**9 if cap is None else int(cap),
            max_runtime_s=60.0 * float(budget["max_runtime_minutes"]),
            retries=int(access["transient_retries"]),
            timeout_s=float(access["timeout_seconds"]),
        )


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
    """Single-threaded polite fetcher that enforces an :class:`AccessPolicy`; counts outcomes, never
    bodies."""

    def __init__(
        self,
        policy: AccessPolicy,
        fetch: Fetch,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        robots: Mapping[str, RobotsRules] | None = None,
    ) -> None:
        self.policy, self.fetch, self.sleep, self.clock = policy, fetch, sleep, clock
        self.robots: dict[str, RobotsRules] = dict(robots or {})
        self.sent = 0
        self.outcomes: Counter[str] = Counter()
        self._start = clock()
        self._last: float | None = None
        self._rate_limited = False

    def _check_robots(self, url: str) -> None:
        """Stop before sending if robots.txt of the URL's host is unknown or disallows the URL."""
        if not self.robots:
            return  # no robots policy configured (tests of pacing and classification only)
        parts = urllib.parse.urlsplit(url)
        host = f"{parts.scheme}://{parts.netloc}"
        rules = self.robots.get(host)
        if rules is None:
            raise AccessStopped("robots", f"robots.txt of {host} was not read before this request")
        if not rules.allows(url):
            raise AccessStopped("robots", f"robots.txt of {host} disallows {parts.path}")

    def read_robots(self, host: str, agent_token: str) -> tuple[RobotsRules, bytes]:
        """Fetch ``<host>/robots.txt`` (one paced request) and register its rules for ``host``.

        HTTP 404 or 410 means no robots.txt, hence no restrictions (RFC 9309), and registers
        :data:`ALLOW_ALL`; HTTP 401/403 stops the source like any other refusal (stricter than RFC 9309, as
        D-41 requires). Returns the rules and the raw bytes (empty when there is no file) for the run record.
        """
        resp = self._send(f"{host}/robots.txt", None, None, ok_statuses=(200, 404, 410))
        if resp.status != 200:
            self.robots[host] = ALLOW_ALL
            return ALLOW_ALL, b""
        rules = RobotsRules.parse(resp.body.decode("utf-8", errors="replace"), agent_token)
        self.robots[host] = rules
        return rules, resp.body

    def _pace(self) -> None:
        if self.sent >= self.policy.max_requests:
            raise AccessStopped("budget", f"request budget of {self.policy.max_requests} reached")
        if self.clock() - self._start > self.policy.max_runtime_s:
            raise AccessStopped("runtime", f"runtime limit of {self.policy.max_runtime_s:.0f} s reached")
        if self._last is not None:
            wait = self._last + self.policy.min_interval_s - self.clock()
            if wait > 0:
                self.sleep(wait)

    def get(self, url: str, headers: Mapping[str, str] | None = None) -> Response:
        """GET ``url`` under the policy; return an OK response or raise :class:`AccessStopped`."""
        self._check_robots(url)
        return self._send(url, None, headers)

    def post(self, url: str, data: bytes, headers: Mapping[str, str] | None = None) -> Response:
        """POST ``data`` to ``url`` under the same policy as :meth:`get`."""
        self._check_robots(url)
        return self._send(url, data, headers)

    def _send(
        self,
        url: str,
        data: bytes | None,
        headers: Mapping[str, str] | None,
        ok_statuses: tuple[int, ...] = (200,),
    ) -> Response:
        transient = 0
        while True:
            self._pace()
            try:
                if data is None and headers is None:
                    resp = self.fetch(url, self.policy.timeout_s)
                else:
                    resp = self.fetch(url, self.policy.timeout_s, data, headers)
            except (OSError, TimeoutError):
                resp = Response(-1, url)
            self._last = self.clock()
            self.sent += 1
            outcome = classify(resp.status, resp.final_url)
            self.outcomes[outcome.value] += 1
            path = url.split("?")[0]
            if outcome is Outcome.OK or (
                resp.status in ok_statuses and outcome in (Outcome.NOT_FOUND, Outcome.UNEXPECTED)
            ):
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
