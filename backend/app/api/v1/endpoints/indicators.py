"""Technical indicators endpoint."""
from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import ExchangeDep
from app.services.data.indicators import compute_indicator_set
from app.utils.exceptions import ExchangeAPIError

router = APIRouter(prefix="/indicators", tags=["indicators"])


@router.get(
    "/{pair:path}",
    summary="Compute technical indicators for a trading pair",
)
async def get_indicators(
    pair: str,
    exchange: ExchangeDep,
    timeframe: int = Query(default=60, description="Candle interval in minutes"),
    limit: int = Query(default=200, ge=50, le=500),
) -> dict[str, object]:
    """
    Compute RSI, MACD, Bollinger Bands, EMA-50, EMA-200, ATR-14
    from live OHLCV data fetched from the exchange.
    """
    try:
        candles = await exchange.get_ohlcv(pair, interval=timeframe, limit=limit)
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e

    if len(candles) < 30:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Insufficient candle data for indicator calculation (need ≥ 30)",
        )

    indicators = compute_indicator_set(candles)

    return {
        "pair": pair,
        "timeframe": timeframe,
        "candles_used": len(candles),
        "rsi_14": asdict(indicators.rsi_14) if indicators.rsi_14 else None,
        "macd": asdict(indicators.macd) if indicators.macd else None,
        "bollinger_bands": asdict(indicators.bb_20) if indicators.bb_20 else None,
        "ema_50": indicators.ema_50,
        "ema_200": indicators.ema_200,
        "atr_14": indicators.atr_14,
    }
