"""Kraken REST API client.

Wraps the Kraken REST API (base path /0/) with authentication,
rate limiting, and response normalisation. Uses httpx for async HTTP.

Reference: https://docs.kraken.com/api/docs/guides/spot-rest-intro/
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time
import urllib.parse

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.market import OHLCVSchema, OrderBookSchema, TickerSchema, TradingPairSchema
from app.schemas.portfolio import PortfolioSchema
from app.services.exchange.kraken import mapper
from app.services.exchange.kraken.rate_limiter import KrakenRateLimiter
from app.utils.exceptions import ExchangeAPIError

logger = get_logger(__name__)

_BASE_URL = "https://api.kraken.com"


class KrakenRestClient:
    """Async Kraken REST API client with rate limiting and HMAC auth."""

    def __init__(self, api_key: str = "", api_secret: str = "") -> None:
        self._api_key = api_key or settings.kraken_api_key
        self._api_secret = api_secret or settings.kraken_api_secret
        self._rate_limiter = KrakenRateLimiter()
        self._http = httpx.AsyncClient(
            base_url=_BASE_URL,
            timeout=httpx.Timeout(10.0, connect=5.0),
            headers={"User-Agent": f"CryptoMate/{settings.app_version}"},
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    # ── Public Endpoints ─────────────────────────────────────────────────────

    async def get_ticker(self, pair: str) -> TickerSchema:
        """GET /0/public/Ticker — normalised pair e.g. 'BTC/USD'."""
        await self._rate_limiter.throttle_public()
        kraken_pair = mapper.kraken_pair_for_rest(pair)
        raw = await self._public_get("/0/public/Ticker", {"pair": kraken_pair})
        # Response: {"error": [], "result": {"XXBTZUSD": {...}}}
        result = raw["result"]
        ticker_data = next(iter(result.values()))
        ticker_key = next(iter(result.keys()))
        return mapper.map_ticker(ticker_key, ticker_data)

    async def get_ohlcv(self, pair: str, interval: int = 60, limit: int = 200) -> list[OHLCVSchema]:
        """GET /0/public/OHLC — interval in minutes."""
        await self._rate_limiter.throttle_public()
        kraken_pair = mapper.kraken_pair_for_rest(pair)
        raw = await self._public_get("/0/public/OHLC", {"pair": kraken_pair, "interval": interval})
        result = raw["result"]
        # Result keys: pair name + "last" timestamp
        candle_key = next(k for k in result if k != "last")
        candles: list[list[object]] = result[candle_key]
        return mapper.map_ohlcv(candles[-limit:])

    async def get_order_book(self, pair: str, depth: int = 25) -> OrderBookSchema:
        """GET /0/public/Depth — order book snapshot."""
        await self._rate_limiter.throttle_public()
        kraken_pair = mapper.kraken_pair_for_rest(pair)
        raw = await self._public_get("/0/public/Depth", {"pair": kraken_pair, "count": depth})
        result = raw["result"]
        book_key = next(iter(result.keys()))
        return mapper.map_order_book(book_key, result[book_key])

    async def get_asset_pairs(self) -> list[TradingPairSchema]:
        """GET /0/public/AssetPairs — all tradeable pairs."""
        await self._rate_limiter.throttle_public()
        raw = await self._public_get("/0/public/AssetPairs", {})
        return mapper.map_trading_pairs(raw["result"])

    # ── Private Endpoints ────────────────────────────────────────────────────

    async def get_balance(self) -> PortfolioSchema:
        """POST /0/private/Balance — account balances."""
        await self._rate_limiter.throttle_private()
        raw = await self._private_post("/0/private/Balance", {})
        return mapper.map_portfolio(raw["result"], settings.trading_mode)

    # ── HTTP Helpers ─────────────────────────────────────────────────────────

    async def _public_get(self, path: str, params: dict[str, object]) -> dict[str, object]:
        try:
            response = await self._http.get(path, params=params)
            response.raise_for_status()
            data: dict[str, object] = response.json()
            self._check_kraken_errors(data)
            return data
        except httpx.HTTPError as e:
            logger.error("Kraken public GET failed", path=path, error=str(e))
            raise ExchangeAPIError(f"Kraken request failed: {e}") from e

    async def _private_post(self, path: str, data: dict[str, object]) -> dict[str, object]:
        nonce = str(int(time.time() * 1000))
        post_data = {"nonce": nonce, **data}
        signature = self._sign(path, nonce, post_data)
        try:
            response = await self._http.post(
                path,
                data=post_data,
                headers={"API-Key": self._api_key, "API-Sign": signature},
            )
            response.raise_for_status()
            result: dict[str, object] = response.json()
            self._check_kraken_errors(result)
            return result
        except httpx.HTTPError as e:
            logger.error("Kraken private POST failed", path=path, error=str(e))
            raise ExchangeAPIError(f"Kraken request failed: {e}") from e

    def _sign(self, path: str, nonce: str, post_data: dict[str, object]) -> str:
        """Generate Kraken HMAC-SHA512 signature."""
        encoded = (nonce + urllib.parse.urlencode(post_data)).encode()
        message = path.encode() + hashlib.sha256(encoded).digest()
        secret = base64.b64decode(self._api_secret)
        signature = hmac.new(secret, message, hashlib.sha512)  # type: ignore[attr-defined]
        return base64.b64encode(signature.digest()).decode()

    @staticmethod
    def _check_kraken_errors(data: dict[str, object]) -> None:
        errors: list[str] = data.get("error", [])  # type: ignore[assignment]
        if errors:
            error_str = ", ".join(errors)
            logger.error("Kraken API error", errors=errors)
            raise ExchangeAPIError(f"Kraken error: {error_str}")
