"""Position ORM model."""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import DateTime, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Position(Base):
    """
    Tracks an open or closed trading position.

    A position is opened when an order fills and no existing position
    in the same symbol exists. It is closed (or reduced) when a
    counter-direction fill occurs.
    """

    __tablename__ = "positions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    exchange: Mapped[str] = mapped_column(String(20), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    side: Mapped[str] = mapped_column(String(5), nullable=False)  # long | short
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="open")  # open | closed
    trading_mode: Mapped[str] = mapped_column(String(10), nullable=False)

    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    entry_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    current_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    exit_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)

    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=Decimal("0"))
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=Decimal("0"))
    fees_paid: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=Decimal("0"))

    opened_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("idx_positions_symbol_status", "symbol", "status"),
    )

    @property
    def pnl_pct(self) -> Decimal:
        """Unrealized P&L as a percentage of entry value."""
        entry_value = self.entry_price * self.quantity
        if entry_value == 0:
            return Decimal("0")
        return (self.unrealized_pnl / entry_value * 100).quantize(Decimal("0.01"))

    def __repr__(self) -> str:
        return (
            f"<Position {self.id} {self.side} {self.quantity} {self.symbol} "
            f"@ {self.entry_price} [{self.status}]>"
        )
