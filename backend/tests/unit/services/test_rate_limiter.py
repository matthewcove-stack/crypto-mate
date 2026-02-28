"""Unit tests for the Kraken rate limiter."""
from __future__ import annotations

import asyncio
import time

import pytest

from app.services.exchange.kraken.rate_limiter import TokenBucket


class TestTokenBucket:
    def test_initial_tokens_at_capacity(self) -> None:
        bucket = TokenBucket(capacity=10.0, refill_rate=1.0)
        assert bucket._tokens == 10.0

    @pytest.mark.asyncio
    async def test_acquire_decrements_tokens(self) -> None:
        bucket = TokenBucket(capacity=10.0, refill_rate=1.0)
        await bucket.acquire(3.0)
        assert bucket._tokens == pytest.approx(7.0, abs=0.1)

    @pytest.mark.asyncio
    async def test_multiple_acquires(self) -> None:
        bucket = TokenBucket(capacity=5.0, refill_rate=100.0)  # Fast refill for test
        for _ in range(5):
            await bucket.acquire(1.0)
        # Should complete without hanging (tokens refill quickly)

    @pytest.mark.asyncio
    async def test_tokens_refill_over_time(self) -> None:
        bucket = TokenBucket(capacity=5.0, refill_rate=10.0)
        await bucket.acquire(5.0)  # Drain completely
        assert bucket._tokens == pytest.approx(0.0, abs=0.1)
        # Manually advance time by calling _refill (simulate 0.5s passing)
        bucket._last_refill -= 0.5
        bucket._refill()
        assert bucket._tokens == pytest.approx(5.0, abs=0.1)  # 10 tokens/sec * 0.5s = 5
