"""Integration test: health endpoint."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_returns_ok() -> None:
    """Health endpoint returns 200 with correct structure."""
    with patch("app.api.v1.endpoints.health.ping_redis", new_callable=AsyncMock, return_value=True):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["trading_mode"] == "paper"
    assert "version" in data
    assert "services" in data


@pytest.mark.asyncio
async def test_health_degraded_when_redis_down() -> None:
    """Health returns degraded status when Redis is unreachable."""
    with patch("app.api.v1.endpoints.health.ping_redis", new_callable=AsyncMock, return_value=False):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health")
    assert response.status_code == 200  # Always 200 — use status field
    data = response.json()
    assert data["services"]["redis"] == "error"
