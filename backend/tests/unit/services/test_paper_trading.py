"""Unit tests for PaperTradingEngine."""
from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.order import PlaceOrderRequest
from app.services.trading.paper_engine import PaperTradingEngine


def _make_request(
    symbol: str = "BTC/USD",
    side: str = "buy",
    quantity: float = 0.1,
    order_type: str = "market",
    price: float | None = None,
) -> PlaceOrderRequest:
    data: dict = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": Decimal(str(quantity)),
    }
    if price is not None:
        data["price"] = Decimal(str(price))
    return PlaceOrderRequest(**data)


@pytest.mark.asyncio
class TestPaperTradingEngine:
    async def test_limit_order_fills_at_limit_price(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(order_type="limit", price=45_000.0)
        order = await engine.fill(request, exchange="kraken")

        assert order.status == "filled"
        assert order.trading_mode == "paper"
        assert order.average_fill_price == Decimal("45000.0")
        assert order.filled_quantity == request.quantity
        assert order.exchange_order_id is None

    async def test_fee_is_taker_rate(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(order_type="limit", price=50_000.0, quantity=1.0)
        order = await engine.fill(request, exchange="kraken")

        # fee = 50000 * 1.0 * 0.004 = 200
        assert order.fee == Decimal("200")

    async def test_market_order_uses_redis_price(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(order_type="market")

        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value="60000.0")

        with patch("app.services.trading.paper_engine.get_redis", return_value=mock_redis):
            order = await engine.fill(request)

        assert order.average_fill_price == Decimal("60000.0")

    async def test_market_order_no_cached_price_raises(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(order_type="market")

        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)

        with patch("app.services.trading.paper_engine.get_redis", return_value=mock_redis):
            with pytest.raises(ValueError, match="no cached price"):
                await engine.fill(request)

    async def test_order_has_correct_symbol_and_side(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(symbol="ETH/USD", side="sell", order_type="limit", price=3000.0)
        order = await engine.fill(request, exchange="kraken")

        assert order.symbol == "ETH/USD"
        assert order.side == "sell"
        assert order.exchange == "kraken"

    async def test_market_order_redis_failure_raises(self) -> None:
        engine = PaperTradingEngine()
        request = _make_request(order_type="market")

        with patch("app.services.trading.paper_engine.get_redis", side_effect=Exception("connection refused")):
            with pytest.raises(ValueError, match="no cached price"):
                await engine.fill(request)
