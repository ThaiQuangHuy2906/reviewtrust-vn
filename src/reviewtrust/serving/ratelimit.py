"""Small instance-local rate and bounded-concurrency controls."""

import asyncio
import heapq
import logging
import math
import time
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from reviewtrust.serving.errors import ApiError, ReviewInputError

logger = logging.getLogger("reviewtrust.serving")


class RateLimiter:
    """Enforce a fixed rolling request count without storing IPs in logs."""

    def __init__(self, limit: int = 20, window_seconds: float = 60.0) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = {}
        self._expirations: list[tuple[float, str, float]] = []
        self._lock = asyncio.Lock()

    def _prune_expired_keys(self, now: float) -> None:
        """Remove inactive peer keys without scanning the complete mapping."""
        while self._expirations and self._expirations[0][0] <= now:
            _, key, last_request = heapq.heappop(self._expirations)
            recent = self._requests.get(key)
            if recent is None or not recent or recent[-1] != last_request:
                continue
            while recent and now - recent[0] >= self.window_seconds:
                recent.popleft()
            if not recent:
                del self._requests[key]

    async def check(self, key: str) -> None:
        """Record an allowed request or raise RATE_LIMITED with Retry-After."""
        now = time.monotonic()
        async with self._lock:
            self._prune_expired_keys(now)
            recent = self._requests.setdefault(key, deque())
            while recent and now - recent[0] >= self.window_seconds:
                recent.popleft()
            if len(recent) >= self.limit:
                retry_after = max(1, math.ceil(self.window_seconds - (now - recent[0])))
                raise ApiError("RATE_LIMITED", retryable=True, retry_after=retry_after)
            recent.append(now)
            heapq.heappush(
                self._expirations,
                (now + self.window_seconds, key, now),
            )


class InferenceGate:
    """Allow one inference and a finite number of waiting requests."""

    def __init__(self, *, concurrency: int = 1, max_waiters: int = 2, wait_seconds: float = 2.0) -> None:
        self._semaphore = asyncio.Semaphore(concurrency)
        self._max_waiters = max_waiters
        self._wait_seconds = wait_seconds
        self._waiting = 0
        self._lock = asyncio.Lock()
        self._workers: set[asyncio.Task[object]] = set()

    def track(self, task: asyncio.Task[object]) -> None:
        """Own a worker until completion and consume safe late failures."""
        self._workers.add(task)
        task.add_done_callback(self._worker_done)

    def _worker_done(self, task: asyncio.Task[object]) -> None:
        self._workers.discard(task)
        if task.cancelled():
            return
        error = task.exception()
        # The request handler records validation errors and inference timeouts.
        if error is not None and not isinstance(error, (ReviewInputError, ApiError, TimeoutError)):
            logger.error(
                "request_id=background route=inference status=500 duration_ms=0 "
                "bundle_id=none code=INFERENCE_FAILED"
            )

    async def drain(self) -> None:
        """Wait for native workers before closing resources they can still use."""
        while self._workers:
            await asyncio.gather(
                *(asyncio.shield(task) for task in tuple(self._workers)), return_exceptions=True
            )

    @asynccontextmanager
    async def slot(self) -> AsyncIterator["InferenceLease"]:
        """Acquire a bounded inference slot or raise a retryable rate error."""
        async with self._lock:
            if self._waiting >= self._max_waiters:
                raise ApiError("RATE_LIMITED", retryable=True, retry_after=1)
            self._waiting += 1
        try:
            try:
                async with asyncio.timeout(self._wait_seconds):
                    await self._semaphore.acquire()
            except TimeoutError:
                raise ApiError("RATE_LIMITED", retryable=True, retry_after=1) from None
        finally:
            async with self._lock:
                self._waiting -= 1
        lease = InferenceLease(self._semaphore)
        try:
            yield lease
        finally:
            if not lease.deferred:
                self._semaphore.release()


class InferenceLease:
    """Keep capacity occupied while a timed-out worker thread finishes."""

    def __init__(self, semaphore: asyncio.Semaphore) -> None:
        self._semaphore = semaphore
        self.deferred = False

    def release_when_done(self, task: asyncio.Task[object]) -> None:
        """Release this lease only after its background task terminates."""
        if self.deferred:
            raise RuntimeError("Inference lease release is already deferred.")
        self.deferred = True
        task.add_done_callback(lambda _: self._semaphore.release())
