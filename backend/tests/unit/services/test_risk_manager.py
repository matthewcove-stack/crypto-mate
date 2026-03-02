"""Unit tests for RiskManager."""
from __future__ import annotations

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.schemas.order import PlaceOrderRequest
from app.schemas.portfolio import BalanceSchema, PortfolioSchema
from app.services.risk.risk_manager import RiskManager
from app.utils.exceptions import RiskViolationError


def _make_portfolio(
    usd_free: float = 10_000.0,
    btc_free: float = 1.0,
) -> PortfolioSchema:
    return PortfolioSchema(
        exchange="kraken",
        trading_mode="paper",
        balances=[
            BalanceSchema(asset="USD", free=usd_free, locked=0.0, total=usd_free),
            BalanceSchema(asset="BTC", free=btc_free, locked=0.0, total=btc_free),
        ],
        total_usd_value=usd_free + btc_free * 50_000,
    )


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


def _make_mock_db(
    open_position_count: int = 0,
    daily_loss: float = 0.0,
    duplicate_order_count: int = 0,
) -> MagicMock:
    """Return a mock AsyncSession that returns configured values."""
    db = MagicMock()

    # We need to mock execute().scalar_one() for different queries
    results = [
        _scalar_result(open_position_count),   # _check_max_open_positions
        _scalar_result(daily_loss or None),     # _check_daily_loss
        _scalar_result(duplicate_order_count),  # _check_duplicate_order
    ]
    call_count = [0]

    async def execute(_stmt: object) -> MagicMock:
        r = results[min(call_count[0], len(results) - 1)]
        call_count[0] += 1
        return r

    db.execute = execute
    return db


def _scalar_result(value: object) -> MagicMock:
    result = MagicMock()
    result.scalar_one.return_value = value
    result.scalar_one_or_none.return_value = value
    return result


@pytest.mark.asyncio
class TestRiskManagerBalanceCheck:
    async def test_buy_with_sufficient_balance_passes(self) -> None:
        db = _make_mock_db()
        rm = RiskManager(db)
        portfolio = _make_portfolio(usd_free=10_000.0)
        request = _make_request(side="buy", quantity=0.1)
        # 0.1 BTC at $50,000 = $5,000 — well within $10,000 USD balance
        await rm.check(request, portfolio, current_price=50_000.0)

    async def test_buy_with_insufficient_balance_raises(self) -> None:
        db = _make_mock_db()
        rm = RiskManager(db)
        portfolio = _make_portfolio(usd_free=100.0)  # only $100
        request = _make_request(side="buy", quantity=1.0)
        # 1 BTC at $50,000 = $50,000 — way over $100
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        assert any("USD" in v for v in exc_info.value.violations)

    async def test_sell_with_sufficient_base_passes(self) -> None:
        db = _make_mock_db()
        rm = RiskManager(db)
        portfolio = _make_portfolio(btc_free=1.0)
        # 0.1 BTC at $50,000 = $5,000 — within $10,000 max position size
        request = _make_request(side="sell", quantity=0.1, order_type="limit", price=50_000.0)
        await rm.check(request, portfolio, current_price=50_000.0)

    async def test_sell_with_insufficient_base_raises(self) -> None:
        db = _make_mock_db()
        rm = RiskManager(db)
        portfolio = _make_portfolio(btc_free=0.01)  # only 0.01 BTC
        request = _make_request(side="sell", quantity=1.0, order_type="limit", price=50_000.0)
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        assert any("BTC" in v for v in exc_info.value.violations)


@pytest.mark.asyncio
class TestRiskManagerPositionSizeCheck:
    async def test_order_exceeding_max_size_raises(self) -> None:
        db = _make_mock_db()
        rm = RiskManager(db)
        portfolio = _make_portfolio(usd_free=50_000.0)
        request = _make_request(side="buy", quantity=1.0)
        # 1 BTC at $50,000 = $50,000 — exceeds default max $10,000
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        assert any("max position size" in v.lower() for v in exc_info.value.violations)


@pytest.mark.asyncio
class TestRiskManagerDailyLoss:
    async def test_daily_loss_at_limit_raises(self) -> None:
        # Default RISK_MAX_DAILY_LOSS_USD = 500
        db = _make_mock_db(daily_loss=-600.0)  # already lost $600
        rm = RiskManager(db)
        portfolio = _make_portfolio()
        request = _make_request(side="buy", quantity=0.001)
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        assert any("daily loss" in v.lower() for v in exc_info.value.violations)


@pytest.mark.asyncio
class TestRiskManagerDuplicateOrder:
    async def test_duplicate_order_raises(self) -> None:
        db = _make_mock_db(duplicate_order_count=1)
        rm = RiskManager(db)
        portfolio = _make_portfolio()
        request = _make_request(side="buy", quantity=0.001)
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        assert any("pending" in v.lower() or "open" in v.lower() for v in exc_info.value.violations)


@pytest.mark.asyncio
class TestRiskManagerCollectsAllViolations:
    async def test_multiple_violations_returned_together(self) -> None:
        """All violations should be collected, not just the first."""
        db = _make_mock_db(duplicate_order_count=2)
        rm = RiskManager(db)
        portfolio = _make_portfolio(usd_free=10.0)  # insufficient balance
        request = _make_request(side="buy", quantity=1.0)  # huge order — both balance + size fail
        with pytest.raises(RiskViolationError) as exc_info:
            await rm.check(request, portfolio, current_price=50_000.0)
        # Should have at least 2 violations (balance + position size)
        assert len(exc_info.value.violations) >= 2
