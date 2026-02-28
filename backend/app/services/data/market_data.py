"""Market data service — OHLCV storage and retrieval from TimescaleDB."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, and_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.market import OHLCV
from app.schemas.market import OHLCVSchema

logger = get_logger(__name__)


class MarketDataService:
    """Service for storing and querying OHLCV market data."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def store_ohlcv(
        self,
        symbol: str,
        interval: int,
        candles: list[OHLCVSchema],
        exchange: str = "kraken",
    ) -> int:
        """
        Upsert OHLCV candles into TimescaleDB. Returns number of rows upserted.
        Uses ON CONFLICT DO UPDATE so re-ingesting data is safe.
        """
        if not candles:
            return 0

        rows = [
            {
                "time": candle.time,
                "symbol": symbol,
                "interval": interval,
                "exchange": exchange,
                "open": candle.open,
                "high": candle.high,
                "low": candle.low,
                "close": candle.close,
                "volume": candle.volume,
                "vwap": candle.vwap,
            }
            for candle in candles
        ]

        stmt = insert(OHLCV).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["time", "symbol", "interval"],
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "vwap": stmt.excluded.vwap,
            },
        )
        result = await self._db.execute(stmt)
        await self._db.commit()
        logger.debug(
            "Stored OHLCV candles",
            symbol=symbol,
            interval=interval,
            count=len(candles),
        )
        return result.rowcount

    async def get_ohlcv(
        self,
        symbol: str,
        interval: int,
        limit: int = 200,
        since: datetime | None = None,
        until: datetime | None = None,
        exchange: str = "kraken",
    ) -> list[OHLCVSchema]:
        """Query OHLCV candles from TimescaleDB, most recent last."""
        conditions = [
            OHLCV.symbol == symbol,
            OHLCV.interval == interval,
            OHLCV.exchange == exchange,
        ]
        if since:
            conditions.append(OHLCV.time >= since)
        if until:
            conditions.append(OHLCV.time <= until)

        stmt = (
            select(OHLCV)
            .where(and_(*conditions))
            .order_by(OHLCV.time.desc())
            .limit(limit)
        )
        result = await self._db.execute(stmt)
        rows = result.scalars().all()

        # Return chronologically (oldest first)
        return [
            OHLCVSchema(
                time=row.time,
                open=row.open,
                high=row.high,
                low=row.low,
                close=row.close,
                volume=row.volume,
                vwap=row.vwap,
            )
            for row in reversed(rows)
        ]

    async def get_latest_price(self, symbol: str, interval: int = 1) -> float | None:
        """Get the most recent close price for a symbol."""
        stmt = (
            select(OHLCV.close)
            .where(OHLCV.symbol == symbol, OHLCV.interval == interval)
            .order_by(OHLCV.time.desc())
            .limit(1)
        )
        result = await self._db.execute(stmt)
        row = result.scalar_one_or_none()
        return float(row) if row is not None else None
