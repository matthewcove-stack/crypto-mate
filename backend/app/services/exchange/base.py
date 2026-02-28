"""Exchange adapter abstract base class — the port interface.

All exchange connectors implement this interface. Adding a new exchange
requires only a new class that implements ExchangeAdapter — zero changes
to the service or API layers.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.market import OHLCVSchema, OrderBookSchema, TickerSchema, TradingPairSchema
from app.schemas.portfolio import PortfolioSchema


class ExchangeAdapter(ABC):
    """Abstract exchange adapter. All exchanges implement this contract."""

    @property
    @abstractmethod
    def exchange_id(self) -> str:
        """Unique exchange identifier e.g. 'kraken'."""

    # ── Market Data ──────────────────────────────────────────────────────────

    @abstractmethod
    async def get_ticker(self, pair: str) -> TickerSchema:
        """Get current ticker for a trading pair (normalised name e.g. BTC/USD)."""

    @abstractmethod
    async def get_ohlcv(self, pair: str, interval: int, limit: int = 200) -> list[OHLCVSchema]:
        """
        Get OHLCV candles.

        Args:
            pair: Normalised pair e.g. 'BTC/USD'
            interval: Candle interval in minutes (1, 5, 15, 30, 60, 240, 1440)
            limit: Max number of candles to return
        """

    @abstractmethod
    async def get_order_book(self, pair: str, depth: int = 25) -> OrderBookSchema:
        """Get current order book snapshot."""

    @abstractmethod
    async def get_trading_pairs(self) -> list[TradingPairSchema]:
        """List all available trading pairs."""

    # ── Account ──────────────────────────────────────────────────────────────

    @abstractmethod
    async def get_portfolio(self) -> PortfolioSchema:
        """Get account balances and portfolio."""
