"""Position schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class PositionSchema(BaseModel):
    """Full position representation."""

    id: uuid.UUID
    exchange: str
    symbol: str
    side: str
    status: str
    trading_mode: str
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    exit_price: Decimal | None
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    fees_paid: Decimal
    pnl_pct: Decimal
    opened_at: datetime
    closed_at: datetime | None

    model_config = {"from_attributes": True}


class PositionListResponse(BaseModel):
    positions: list[PositionSchema]
    total_unrealized_pnl: Decimal
    total_realized_pnl: Decimal
