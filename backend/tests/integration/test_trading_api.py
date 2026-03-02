"""Integration tests for trading API endpoints.

These tests use FastAPI dependency_overrides to avoid real DB/Redis connections.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.schemas.order import OrderSchema
from app.schemas.position import PositionListResponse


def _make_order_schema() -> OrderSchema:
    return OrderSchema(
        id=uuid.uuid4(),
        exchange="kraken",
        symbol="BTC/USD",
        side="buy",
        order_type="limit",
        status="filled",
        trading_mode="paper",
        quantity=Decimal("0.001"),
        price=Decimal("50000.00"),
        stop_price=None,
        filled_quantity=Decimal("0.001"),
        average_fill_price=Decimal("50000.00"),
        fee=Decimal("0.20"),
        exchange_order_id=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:
    """Ensure dependency overrides are cleaned up after each test."""
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
class TestTradingStatus:
    async def test_trading_status_returns_paper(self) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/trading/status")
        assert response.status_code == 200
        data = response.json()
        assert data["trading_mode"] == "paper"
        assert data["is_live"] == "False"


@pytest.mark.asyncio
class TestOrdersAPI:
    async def test_list_orders_returns_200(self) -> None:
        from app.core.dependencies import get_order_manager

        mock_om = MagicMock()
        mock_om.list_orders = AsyncMock(return_value=[_make_order_schema()])
        app.dependency_overrides[get_order_manager] = lambda: mock_om

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/orders")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["orders"][0]["symbol"] == "BTC/USD"

    async def test_cancel_nonexistent_order_returns_400(self) -> None:
        from app.core.dependencies import get_order_manager

        mock_om = MagicMock()
        mock_om.cancel_order = AsyncMock(side_effect=ValueError("Order not found"))
        app.dependency_overrides[get_order_manager] = lambda: mock_om

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.delete(
                "/api/v1/orders/00000000-0000-0000-0000-000000000000"
            )
        assert response.status_code == 400

    async def test_place_order_risk_violation_returns_422(self) -> None:
        from app.core.dependencies import get_exchange_adapter, get_order_manager
        from app.utils.exceptions import RiskViolationError

        mock_exchange = MagicMock()
        mock_exchange.exchange_id = "kraken"
        mock_exchange.get_ticker = AsyncMock()
        mock_exchange.get_portfolio = AsyncMock()

        mock_om = MagicMock()
        mock_om.place_order = AsyncMock(
            side_effect=RiskViolationError(["Insufficient balance"])
        )
        app.dependency_overrides[get_order_manager] = lambda: mock_om
        app.dependency_overrides[get_exchange_adapter] = lambda: mock_exchange

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/orders",
                json={
                    "symbol": "BTC/USD",
                    "side": "buy",
                    "type": "limit",
                    "quantity": "0.001",
                    "price": "50000.00",
                },
            )
        assert response.status_code == 422
        assert "violations" in response.json()["detail"]


@pytest.mark.asyncio
class TestPositionsAPI:
    async def test_list_positions_returns_200(self) -> None:
        from app.core.dependencies import get_position_manager

        mock_pm = MagicMock()
        mock_pm.list_positions = AsyncMock(
            return_value=PositionListResponse(
                positions=[],
                total_unrealized_pnl=Decimal("0"),
                total_realized_pnl=Decimal("0"),
            )
        )
        app.dependency_overrides[get_position_manager] = lambda: mock_pm

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/positions")

        assert response.status_code == 200
        data = response.json()
        assert data["positions"] == []


@pytest.mark.asyncio
class TestKillSwitch:
    async def test_kill_switch_cancels_orders(self) -> None:
        from app.core.dependencies import get_order_manager

        mock_om = MagicMock()
        mock_om.kill_switch = AsyncMock(return_value={"cancelled_orders": 3})
        app.dependency_overrides[get_order_manager] = lambda: mock_om

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/v1/trading/kill-switch")

        assert response.status_code == 200
        assert response.json()["cancelled_orders"] == 3
