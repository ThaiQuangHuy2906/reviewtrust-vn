"""Resource-bound checks for the instance-local serving controls."""

import asyncio
import gc

import pytest

import reviewtrust.serving.ratelimit as ratelimit_module
from reviewtrust.serving.errors import ApiError
from reviewtrust.serving.ratelimit import InferenceGate, RateLimiter


def test_rate_limiter_removes_inactive_peer_keys(monkeypatch) -> None:
    """Expired peer identities must not accumulate for the process lifetime."""
    now = 0.0
    monkeypatch.setattr(ratelimit_module.time, "monotonic", lambda: now)
    limiter = RateLimiter(limit=20, window_seconds=60.0)

    async def exercise() -> None:
        nonlocal now
        await limiter.check("peer-one")
        assert set(limiter._requests) == {"peer-one"}
        now = 61.0
        await limiter.check("peer-two")
        assert set(limiter._requests) == {"peer-two"}

    asyncio.run(exercise())


def test_deferred_failure_is_retrieved_and_drain_waits_without_leaking(caplog):
    async def exercise():
        gate = InferenceGate(wait_seconds=0.01)
        loop = asyncio.get_running_loop()
        unhandled = []
        loop.set_exception_handler(lambda _, context: unhandled.append(context))
        finish = asyncio.Event()

        async def fail_late():
            await finish.wait()
            raise RuntimeError("PRIVATE_LATE_EXCEPTION")

        async with gate.slot() as lease:
            task = asyncio.create_task(fail_late())
            gate.track(task)
            lease.release_when_done(task)
        drain = asyncio.create_task(gate.drain())
        await asyncio.sleep(0)
        assert not drain.done()
        with pytest.raises(ApiError, match="RATE_LIMITED"):
            async with gate.slot():
                pytest.fail("Deferred worker capacity was released before completion.")
        finish.set()
        await drain
        del task
        gc.collect()
        await asyncio.sleep(0)
        assert unhandled == []
        async with gate.slot():
            pass

    asyncio.run(exercise())
    assert "code=INFERENCE_FAILED" in caplog.text
    assert "PRIVATE_LATE_EXCEPTION" not in caplog.text


def test_gate_rejects_excess_waiters_and_recovers_after_cancellation():
    async def exercise():
        gate = InferenceGate(max_waiters=1)
        waiting = asyncio.Event()

        async def wait_for_slot():
            waiting.set()
            async with gate.slot():
                pytest.fail("Busy worker must hold the only slot.")

        async with gate.slot():
            task = asyncio.create_task(wait_for_slot())
            await waiting.wait()
            with pytest.raises(ApiError, match="RATE_LIMITED"):
                async with gate.slot():
                    pytest.fail("An excess waiter was admitted.")
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        async with gate.slot():
            pass

    asyncio.run(exercise())


def test_gate_preserves_cancellation_when_a_slot_becomes_available():
    async def exercise():
        queued = asyncio.Event()

        class ProbedSemaphore(asyncio.Semaphore):
            async def acquire(self):
                if self.locked():
                    queued.set()
                return await super().acquire()

        gate = InferenceGate()
        gate._semaphore = ProbedSemaphore(1)

        async def wait_for_slot():
            async with gate.slot():
                pytest.fail("The cancelled waiter entered the inference slot.")

        async with gate.slot():
            task = asyncio.create_task(wait_for_slot())
            await queued.wait()
            asyncio.get_running_loop().call_soon(task.cancel)
        with pytest.raises(asyncio.CancelledError):
            await task
        async with gate.slot():
            pass

    asyncio.run(exercise())
