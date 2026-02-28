"""Market data endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import ExchangeDep
from app.schemas.market import OHLCVSchema, OrderBookSchema, TickerSchema, TradingPairSchema
from app.utils.exceptions import ExchangeAPIError, PairNotFoundError

router = APIRouter(prefix="/markets", tags=["markets"])

_VALID_INTERVALS = {1, 5, 15, 30, 60, 240, 1440}


@router.get(
    "/pairs",
    response_model=list[TradingPairSchema],
    summary="List all trading pairs",
)
async def list_trading_pairs(exchange: ExchangeDep) -> list[TradingPairSchema]:
    """Returns all available trading pairs on the exchange."""
    try:
        return await exchange.get_trading_pairs()
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e


@router.get(
    "/ticker/{pair:path}",
    response_model=TickerSchema,
    summary="Get current ticker",
)
async def get_ticker(pair: str, exchange: ExchangeDep) -> TickerSchema:
    """
    Get the current ticker for a trading pair.

    - **pair**: Normalised pair e.g. `BTC/USD`, `ETH/USD`
    """
    try:
        return await exchange.get_ticker(pair)
    except PairNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e


@router.get(
    "/ohlcv/{pair:path}",
    response_model=list[OHLCVSchema],
    summary="Get OHLCV candlestick data",
)
async def get_ohlcv(
    pair: str,
    exchange: ExchangeDep,
    timeframe: int = Query(default=60, description="Candle interval in minutes"),
    limit: int = Query(default=200, ge=1, le=720, description="Number of candles"),
) -> list[OHLCVSchema]:
    """
    Get OHLCV (candlestick) data for a trading pair.

    - **pair**: Normalised pair e.g. `BTC/USD`
    - **timeframe**: Interval in minutes — one of: 1, 5, 15, 30, 60, 240, 1440
    - **limit**: Number of candles to return (max 720)
    """
    if timeframe not in _VALID_INTERVALS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid timeframe {timeframe}. Must be one of: {sorted(_VALID_INTERVALS)}",
        )
    try:
        return await exchange.get_ohlcv(pair, interval=timeframe, limit=limit)
    except PairNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e


@router.get(
    "/orderbook/{pair:path}",
    response_model=OrderBookSchema,
    summary="Get order book",
)
async def get_order_book(
    pair: str,
    exchange: ExchangeDep,
    depth: int = Query(default=25, ge=5, le=100, description="Number of levels per side"),
) -> OrderBookSchema:
    """Get the current order book snapshot for a trading pair."""
    try:
        return await exchange.get_order_book(pair, depth=depth)
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e
