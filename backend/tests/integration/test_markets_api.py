"""Integration tests for the markets API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.schemas.market import OHLCVSchema, OrderBookLevel, OrderBookSchema, TickerSchema, TradingPairSchema


def _mock_ticker() -> TickerSchema:
    return TickerSchema(
        pair="BTC/USD",
        exchange="kraken",
        bid=45290.0,
        ask=45310.0,
        last=45300.0,
        volume_24h=2500.0,
        change_24h_pct=1.5,
        high_24h=46000.0,
        low_24h=44500.0,
        timestamp=datetime.now(timezone.utc),
    )


def _mock_ohlcv() -> list[OHLCVSchema]:
    return [
        OHLCVSchema(
            time=datetime.now(timezone.utc),
            open=45000.0,
            high=45500.0,
            low=44800.0,
            close=45300.0,
            volume=12.5,
        )
    ]


@pytest.mark.asyncio
async def test_get_ticker() -> None:
    """GET /api/v1/markets/ticker/{pair} returns ticker data."""
    with patch(
        "app.services.exchange.factory._get_kraken_adapter",
        return_value=AsyncMock(get_ticker=AsyncMock(return_value=_mock_ticker())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/markets/ticker/BTC/USD")

    assert response.status_code == 200
    data = response.json()
    assert data["pair"] == "BTC/USD"
    assert data["exchange"] == "kraken"
    assert data["last"] == 45300.0


@pytest.mark.asyncio
async def test_get_ohlcv_valid_timeframe() -> None:
    """GET /api/v1/markets/ohlcv/{pair} returns candles."""
    with patch(
        "app.services.exchange.factory._get_kraken_adapter",
        return_value=AsyncMock(get_ohlcv=AsyncMock(return_value=_mock_ohlcv())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/markets/ohlcv/BTC/USD?timeframe=60&limit=1")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["close"] == 45300.0


@pytest.mark.asyncio
async def test_get_ohlcv_invalid_timeframe() -> None:
    """GET /api/v1/markets/ohlcv/{pair} with invalid timeframe returns 422."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/markets/ohlcv/BTC/USD?timeframe=999")
    assert response.status_code == 422
