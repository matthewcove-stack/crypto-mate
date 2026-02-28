"""Portfolio and balance schemas."""
from __future__ import annotations

from pydantic import BaseModel


class BalanceSchema(BaseModel):
    """Single asset balance."""

    asset: str
    free: float
    locked: float
    total: float
    usd_value: float | None = None


class PortfolioSchema(BaseModel):
    """Full portfolio snapshot."""

    exchange: str
    balances: list[BalanceSchema]
    total_usd_value: float | None = None
    trading_mode: str
