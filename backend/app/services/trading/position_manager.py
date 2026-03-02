"""Position Manager — opens, updates, and closes positions from order fills."""
from __future__ import annotations

from datetime import UTC
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.order import Order
from app.models.position import Position
from app.schemas.position import PositionListResponse, PositionSchema

logger = get_logger(__name__)


class PositionManager:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def update_from_fill(self, order: Order) -> None:
        """
        Update positions based on a filled order.

        Logic:
        - buy fill → open a new long position (or add to existing)
        - sell fill → reduce / close existing long position
        """
        if order.status != "filled" or not order.average_fill_price:
            return

        fill_price = order.average_fill_price
        side = "long" if order.side == "buy" else "short"

        # Look for an existing open position in this symbol
        existing_result = await self._db.execute(
            select(Position).where(
                Position.symbol == order.symbol,
                Position.status == "open",
                Position.trading_mode == order.trading_mode,
            )
        )
        existing = existing_result.scalar_one_or_none()

        if existing is None:
            # Open a new position
            position = Position(
                exchange=order.exchange,
                symbol=order.symbol,
                side=side,
                status="open",
                trading_mode=order.trading_mode,
                quantity=order.filled_quantity,
                entry_price=fill_price,
                current_price=fill_price,
                unrealized_pnl=Decimal("0"),
                realized_pnl=Decimal("0"),
                fees_paid=order.fee,
            )
            self._db.add(position)
            logger.info(
                "Position opened",
                symbol=order.symbol,
                side=side,
                quantity=float(order.filled_quantity),
                entry_price=float(fill_price),
            )
        else:
            # Same direction → add to position (average in)
            if (existing.side == "long" and order.side == "buy") or (
                existing.side == "short" and order.side == "sell"
            ):
                total_qty = existing.quantity + order.filled_quantity
                avg_price = (
                    existing.entry_price * existing.quantity
                    + fill_price * order.filled_quantity
                ) / total_qty
                existing.quantity = total_qty
                existing.entry_price = avg_price
                existing.current_price = fill_price
                existing.fees_paid += order.fee
                self._recalculate_unrealized_pnl(existing)
                logger.info("Position averaged in", symbol=order.symbol)

            # Opposite direction → reduce or close
            else:
                realized = self._calculate_realized_pnl(
                    existing, order.filled_quantity, fill_price
                )
                existing.realized_pnl += realized
                existing.fees_paid += order.fee

                if order.filled_quantity >= existing.quantity:
                    # Fully closed
                    from datetime import datetime
                    existing.status = "closed"
                    existing.quantity = Decimal("0")
                    existing.exit_price = fill_price
                    existing.unrealized_pnl = Decimal("0")
                    existing.closed_at = datetime.now(UTC)
                    logger.info(
                        "Position closed",
                        symbol=order.symbol,
                        realized_pnl=float(realized),
                    )
                else:
                    # Partially reduced
                    existing.quantity -= order.filled_quantity
                    existing.current_price = fill_price
                    self._recalculate_unrealized_pnl(existing)

    async def update_prices(self, symbol: str, current_price: float) -> None:
        """Update unrealized P&L for all open positions in a symbol."""
        result = await self._db.execute(
            select(Position).where(
                Position.symbol == symbol, Position.status == "open"
            )
        )
        positions = result.scalars().all()
        price = Decimal(str(current_price))
        for pos in positions:
            pos.current_price = price
            self._recalculate_unrealized_pnl(pos)
        if positions:
            await self._db.commit()

    async def list_positions(
        self, status: str | None = "open", symbol: str | None = None
    ) -> PositionListResponse:
        """List positions with optional filters."""
        stmt = select(Position).order_by(Position.opened_at.desc())
        if status:
            stmt = stmt.where(Position.status == status)
        if symbol:
            stmt = stmt.where(Position.symbol == symbol)
        result = await self._db.execute(stmt)
        positions = result.scalars().all()

        schemas = [PositionSchema.model_validate(p) for p in positions]
        total_unrealized = sum(p.unrealized_pnl for p in schemas)
        total_realized = sum(p.realized_pnl for p in schemas)

        return PositionListResponse(
            positions=schemas,
            total_unrealized_pnl=total_unrealized,
            total_realized_pnl=total_realized,
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _recalculate_unrealized_pnl(position: Position) -> None:
        """Recalculate unrealized P&L based on current price."""
        if position.side == "long":
            position.unrealized_pnl = (
                position.current_price - position.entry_price
            ) * position.quantity
        else:
            position.unrealized_pnl = (
                position.entry_price - position.current_price
            ) * position.quantity

    @staticmethod
    def _calculate_realized_pnl(
        position: Position, close_qty: Decimal, close_price: Decimal
    ) -> Decimal:
        if position.side == "long":
            return (close_price - position.entry_price) * close_qty
        return (position.entry_price - close_price) * close_qty
