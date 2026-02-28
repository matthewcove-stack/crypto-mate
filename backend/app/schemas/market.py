"""Market data schemas — ticker, OHLCV, order book."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TickerSchema(BaseModel):
    """Normalised ticker (exchange-agnostic)."""

    pair: str = Field(description="Trading pair e.g. BTC/USD")
    exchange: str
    bid: float
    ask: float
    last: float
    volume_24h: float
    change_24h_pct: float
    high_24h: float
    low_24h: float
    timestamp: datetime


class OHLCVSchema(BaseModel):
    """Single OHLCV candle."""

    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    vwap: float | None = None


class OrderBookLevel(BaseModel):
    """Single price level in the order book."""

    price: float
    quantity: float


class OrderBookSchema(BaseModel):
    """Order book snapshot."""

    pair: str
    exchange: str
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]
    timestamp: datetime


class TradingPairSchema(BaseModel):
    """Trading pair metadata."""

    symbol: str = Field(description="e.g. BTC/USD")
    base: str = Field(description="Base asset e.g. BTC")
    quote: str = Field(description="Quote asset e.g. USD")
    min_order_size: float
    price_decimals: int
    quantity_decimals: int
    exchange: str
