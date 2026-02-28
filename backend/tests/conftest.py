"""Shared test fixtures for the CryptoMate test suite."""
from __future__ import annotations

import os
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

# Force paper trading mode during tests — NEVER run tests in live mode
os.environ.setdefault("TRADING_MODE", "paper")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://cryptomate:cryptomate_dev@localhost:5432/cryptomate_test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")  # DB 1 for tests
os.environ.setdefault("JWT_SECRET_KEY", "test_secret_key_that_is_long_enough_32chars")

from app.main import app  # noqa: E402 — must come after env setup
from app.services.exchange.base import ExchangeAdapter  # noqa: E402


@pytest.fixture
def sync_client() -> TestClient:
    """Synchronous test client (for non-async tests)."""
    return TestClient(app, raise_server_exceptions=True)


@pytest.fixture
async def async_client() -> AsyncClient:
    """Async test client for async test functions."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_exchange() -> MagicMock:
    """Mock ExchangeAdapter for unit tests."""
    exchange = MagicMock(spec=ExchangeAdapter)
    exchange.exchange_id = "kraken"
    exchange.get_ticker = AsyncMock()
    exchange.get_ohlcv = AsyncMock()
    exchange.get_order_book = AsyncMock()
    exchange.get_trading_pairs = AsyncMock()
    exchange.get_portfolio = AsyncMock()
    return exchange
