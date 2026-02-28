"""Token-bucket rate limiter for Kraken API compliance.

Kraken REST rate limits:
  - Starter tier: 15 calls/min for trading, 20 for data
  - Counter increments and decays over time by tier
We implement a conservative token-bucket per endpoint category.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TokenBucket:
    """Thread-safe token bucket for rate limiting."""

    capacity: float
    refill_rate: float  # tokens per second
    _tokens: float = field(init=False)
    _last_refill: float = field(init=False)
    _lock: asyncio.Lock = field(init=False, default_factory=asyncio.Lock)

    def __post_init__(self) -> None:
        self._tokens = self.capacity
        self._last_refill = time.monotonic()

    async def acquire(self, tokens: float = 1.0) -> None:
        """Wait until the requested tokens are available."""
        async with self._lock:
            while True:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return
                # Calculate wait time until enough tokens available
                deficit = tokens - self._tokens
                wait = deficit / self.refill_rate
                logger.debug(
                    "Rate limit: waiting",
                    wait_seconds=round(wait, 2),
                    tokens_available=round(self._tokens, 2),
                )
                await asyncio.sleep(wait)

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_rate)
        self._last_refill = now


class KrakenRateLimiter:
    """Rate limiters for each Kraken endpoint category."""

    def __init__(self) -> None:
        # Public data: 20 calls/min = 0.33 calls/sec (conservative: 15/min)
        self.public = TokenBucket(capacity=10.0, refill_rate=0.25)
        # Private trading: 15 calls/min = 0.25 calls/sec (conservative: 12/min)
        self.private = TokenBucket(capacity=5.0, refill_rate=0.20)

    async def throttle_public(self) -> None:
        await self.public.acquire()

    async def throttle_private(self) -> None:
        await self.private.acquire()
