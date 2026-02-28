"""Market data ORM models — OHLCV TimescaleDB hypertable."""
from __future__ import annotations

import datetime

from sqlalchemy import Index, Integer, String, Double, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OHLCV(Base):
    """
    OHLCV candlestick data stored in a TimescaleDB hypertable.

    The 'time' + 'symbol' + 'interval' composite forms the primary key.
    TimescaleDB partitions by 'time' for fast time-range queries.
    Continuous aggregates (defined in migration) auto-downsample 1m → 15m, 1h, etc.
    """

    __tablename__ = "ohlcv"

    time: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True, nullable=False
    )
    symbol: Mapped[str] = mapped_column(String(20), primary_key=True, nullable=False)
    interval: Mapped[int] = mapped_column(Integer, primary_key=True, nullable=False)
    exchange: Mapped[str] = mapped_column(String(20), nullable=False, default="kraken")
    open: Mapped[float] = mapped_column(Double, nullable=False)
    high: Mapped[float] = mapped_column(Double, nullable=False)
    low: Mapped[float] = mapped_column(Double, nullable=False)
    close: Mapped[float] = mapped_column(Double, nullable=False)
    volume: Mapped[float] = mapped_column(Double, nullable=False)
    vwap: Mapped[float | None] = mapped_column(Double, nullable=True)
    trade_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (
        Index("idx_ohlcv_symbol_interval_time", "symbol", "interval", "time"),
    )

    def __repr__(self) -> str:
        return f"<OHLCV {self.symbol} {self.interval}m @ {self.time} close={self.close}>"
