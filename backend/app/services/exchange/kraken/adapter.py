"""Kraken implementation of ExchangeAdapter."""
from __future__ import annotations

from app.schemas.market import OHLCVSchema, OrderBookSchema, TickerSchema, TradingPairSchema
from app.schemas.portfolio import PortfolioSchema
from app.services.exchange.base import ExchangeAdapter
from app.services.exchange.kraken.client import KrakenRestClient


class KrakenAdapter(ExchangeAdapter):
    """Kraken exchange adapter — delegates to KrakenRestClient."""

    def __init__(self, client: KrakenRestClient | None = None) -> None:
        self._client = client or KrakenRestClient()

    @property
    def exchange_id(self) -> str:
        return "kraken"

    async def get_ticker(self, pair: str) -> TickerSchema:
        return await self._client.get_ticker(pair)

    async def get_ohlcv(self, pair: str, interval: int, limit: int = 200) -> list[OHLCVSchema]:
        return await self._client.get_ohlcv(pair, interval=interval, limit=limit)

    async def get_order_book(self, pair: str, depth: int = 25) -> OrderBookSchema:
        return await self._client.get_order_book(pair, depth=depth)

    async def get_trading_pairs(self) -> list[TradingPairSchema]:
        return await self._client.get_asset_pairs()

    async def get_portfolio(self) -> PortfolioSchema:
        return await self._client.get_balance()

    async def close(self) -> None:
        await self._client.aclose()
