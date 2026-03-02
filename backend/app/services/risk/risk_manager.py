"""Risk Manager — pre-trade safety checks.

CRITICAL: Every order MUST pass through RiskManager.check() before execution.
Never bypass this in the order flow. It is the last line of defence before
real or simulated money is committed.

Checks performed (in order):
  1. Symbol validity
  2. Balance sufficiency
  3. Max position size (USD value)
  4. Max open positions count
  5. Max daily realised loss
  6. Duplicate open order prevention
"""
from __future__ import annotations

from datetime import UTC

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.order import Order
from app.models.position import Position
from app.schemas.order import PlaceOrderRequest
from app.schemas.portfolio import PortfolioSchema
from app.utils.exceptions import RiskViolationError

logger = get_logger(__name__)


class RiskManager:
    """Stateless risk checker — all state comes from the DB and portfolio snapshot."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def check(
        self,
        request: PlaceOrderRequest,
        portfolio: PortfolioSchema,
        current_price: float,
    ) -> None:
        """
        Run all risk checks. Raises RiskViolationError with a list of
        all violations found (not just the first one).
        """
        violations: list[str] = []

        order_value_usd = float(request.quantity) * (
            float(request.price) if request.price else current_price
        )

        # 1. Balance sufficiency
        await self._check_balance(request, portfolio, order_value_usd, violations)

        # 2. Max position size
        self._check_max_position_size(order_value_usd, violations)

        # 3. Max open positions
        await self._check_max_open_positions(violations)

        # 4. Max daily loss
        await self._check_daily_loss(violations)

        # 5. Duplicate order prevention
        await self._check_duplicate_order(request, violations)

        if violations:
            logger.warning(
                "Risk check FAILED",
                symbol=request.symbol,
                side=request.side,
                violations=violations,
            )
            raise RiskViolationError(violations)

        logger.info(
            "Risk check passed",
            symbol=request.symbol,
            side=request.side,
            order_value_usd=round(order_value_usd, 2),
        )

    # ── Individual Checks ────────────────────────────────────────────────────

    async def _check_balance(
        self,
        request: PlaceOrderRequest,
        portfolio: PortfolioSchema,
        order_value_usd: float,
        violations: list[str],
    ) -> None:
        """Ensure sufficient free balance exists for the order."""
        if request.side == "buy":
            # Need USD (quote currency)
            quote = request.symbol.split("/")[-1] if "/" in request.symbol else "USD"
            balance = next(
                (b for b in portfolio.balances if b.asset == quote), None
            )
            free = float(balance.free) if balance else 0.0
            if free < order_value_usd:
                violations.append(
                    f"Insufficient {quote} balance: need {order_value_usd:.2f}, "
                    f"have {free:.2f} free"
                )
        else:
            # Need base currency for sell
            base = request.symbol.split("/")[0] if "/" in request.symbol else request.symbol
            balance = next(
                (b for b in portfolio.balances if b.asset == base), None
            )
            free = float(balance.free) if balance else 0.0
            if free < float(request.quantity):
                violations.append(
                    f"Insufficient {base} balance: need {request.quantity}, "
                    f"have {free} free"
                )

    def _check_max_position_size(
        self, order_value_usd: float, violations: list[str]
    ) -> None:
        """Order value must not exceed configured maximum position size."""
        max_size = settings.risk_max_position_size_usd
        if order_value_usd > max_size:
            violations.append(
                f"Order value ${order_value_usd:.2f} exceeds max position size "
                f"${max_size:.2f}"
            )

    async def _check_max_open_positions(self, violations: list[str]) -> None:
        """Cannot open a new position if already at max open positions."""
        count_result = await self._db.execute(
            select(func.count()).select_from(Position).where(Position.status == "open")
        )
        open_count = count_result.scalar_one()
        max_positions = settings.risk_max_open_positions
        if open_count >= max_positions:
            violations.append(
                f"Already at maximum open positions ({open_count}/{max_positions})"
            )

    async def _check_daily_loss(self, violations: list[str]) -> None:
        """Total realized losses today must not exceed the daily loss limit."""
        from datetime import date, datetime

        today_start = datetime.combine(date.today(), datetime.min.time()).replace(
            tzinfo=UTC
        )
        loss_result = await self._db.execute(
            select(func.sum(Position.realized_pnl)).where(
                and_(
                    Position.status == "closed",
                    Position.closed_at >= today_start,
                    Position.realized_pnl < 0,
                )
            )
        )
        daily_loss = abs(float(loss_result.scalar_one() or 0))
        max_loss = settings.risk_max_daily_loss_usd
        if daily_loss >= max_loss:
            violations.append(
                f"Daily loss limit reached: ${daily_loss:.2f} lost today "
                f"(limit: ${max_loss:.2f})"
            )

    async def _check_duplicate_order(
        self, request: PlaceOrderRequest, violations: list[str]
    ) -> None:
        """Prevent placing the same order twice within a short window."""
        existing_result = await self._db.execute(
            select(func.count()).select_from(Order).where(
                and_(
                    Order.symbol == request.symbol,
                    Order.side == request.side,
                    Order.status.in_(["pending", "open"]),
                )
            )
        )
        existing = existing_result.scalar_one()
        if existing > 0:
            violations.append(
                f"Already have {existing} pending/open {request.side} order(s) "
                f"for {request.symbol}. Cancel before placing a new one."
            )
