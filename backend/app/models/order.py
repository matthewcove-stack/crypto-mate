"""Order and Trade ORM models."""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import DateTime, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Order(Base):
    """
    Represents an order submitted by a strategy or user.

    status lifecycle:
      pending → open → filled / partially_filled → cancelled / rejected
    trading_mode: 'paper' | 'live' — recorded at creation time so backtest
    analysis always knows which fills are real vs simulated.
    """

    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    exchange: Mapped[str] = mapped_column(String(20), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. BTC/USD
    side: Mapped[str] = mapped_column(String(4), nullable=False)  # buy | sell
    order_type: Mapped[str] = mapped_column(String(12), nullable=False)  # market | limit | stop-limit
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    trading_mode: Mapped[str] = mapped_column(String(10), nullable=False)  # paper | live

    # Quantities & prices (Decimal for financial precision)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    stop_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=Decimal("0"))
    average_fill_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    fee: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=Decimal("0"))

    # Exchange reference (None for paper orders)
    exchange_order_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Metadata
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("idx_orders_symbol_status", "symbol", "status"),
        Index("idx_orders_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Order {self.id} {self.side} {self.quantity} {self.symbol} [{self.status}]>"
