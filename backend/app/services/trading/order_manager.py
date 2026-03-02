"""Order Manager — orchestrates the full order lifecycle.

This is the single entry point for placing orders. It enforces:
  1. Risk check (always)
  2. Mode routing (paper vs live)
  3. DB persistence
  4. Position update after fill
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.order import Order
from app.schemas.order import OrderSchema, PlaceOrderRequest
from app.schemas.portfolio import PortfolioSchema
from app.services.exchange.base import ExchangeAdapter
from app.services.risk.risk_manager import RiskManager
from app.services.trading.paper_engine import PaperTradingEngine
from app.services.trading.position_manager import PositionManager

logger = get_logger(__name__)


class OrderManager:
    def __init__(
        self,
        db: AsyncSession,
        exchange: ExchangeAdapter,
        risk: RiskManager,
        paper_engine: PaperTradingEngine,
        position_manager: PositionManager,
    ) -> None:
        self._db = db
        self._exchange = exchange
        self._risk = risk
        self._paper = paper_engine
        self._positions = position_manager

    async def place_order(
        self,
        request: PlaceOrderRequest,
        portfolio: PortfolioSchema,
        current_price: float,
    ) -> OrderSchema:
        """
        Full order placement flow:
          risk check → execute (paper/live) → persist → update position
        """
        # ── 1. Risk check — BLOCKING, always first ───────────────────────────
        await self._risk.check(request, portfolio, current_price)

        # ── 2. Execute ───────────────────────────────────────────────────────
        if settings.is_live_trading:
            logger.warning(
                "LIVE ORDER BEING PLACED",
                symbol=request.symbol,
                side=request.side,
                quantity=float(request.quantity),
            )
            # Phase 4: placeholder — live order execution wired in Phase 9
            raise NotImplementedError(
                "Live order execution is not yet implemented. "
                "Set TRADING_MODE=paper to use paper trading."
            )
        else:
            order = await self._paper.fill(request, exchange=self._exchange.exchange_id)

        # ── 3. Persist ───────────────────────────────────────────────────────
        self._db.add(order)
        await self._db.flush()  # get the generated UUID

        # ── 4. Update position ───────────────────────────────────────────────
        await self._positions.update_from_fill(order)
        await self._db.commit()
        await self._db.refresh(order)

        logger.info(
            "Order placed and recorded",
            order_id=str(order.id),
            symbol=order.symbol,
            side=order.side,
            status=order.status,
            fill_price=float(order.average_fill_price or 0),
        )
        return OrderSchema.model_validate(order)

    async def cancel_order(self, order_id: str) -> OrderSchema:
        """Cancel a pending/open order."""
        result = await self._db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise ValueError(f"Order {order_id} not found")
        if order.status not in ("pending", "open"):
            raise ValueError(f"Order {order_id} cannot be cancelled (status: {order.status})")

        order.status = "cancelled"
        await self._db.commit()
        await self._db.refresh(order)
        logger.info("Order cancelled", order_id=str(order.id))
        return OrderSchema.model_validate(order)

    async def list_orders(
        self,
        symbol: str | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[OrderSchema]:
        """List orders with optional filters."""
        stmt = select(Order).order_by(Order.created_at.desc()).limit(limit)
        if symbol:
            stmt = stmt.where(Order.symbol == symbol)
        if status:
            stmt = stmt.where(Order.status == status)
        result = await self._db.execute(stmt)
        return [OrderSchema.model_validate(o) for o in result.scalars().all()]

    async def kill_switch(self) -> dict[str, int]:
        """
        Emergency kill switch — cancel all pending/open orders.
        Does NOT close positions (that's the trader's decision).
        Returns counts of cancelled orders.
        """
        result = await self._db.execute(
            select(Order).where(Order.status.in_(["pending", "open"]))
        )
        orders = result.scalars().all()
        cancelled = 0
        for order in orders:
            order.status = "cancelled"
            cancelled += 1

        await self._db.commit()
        logger.warning("KILL SWITCH ACTIVATED", cancelled_orders=cancelled)
        return {"cancelled_orders": cancelled}
