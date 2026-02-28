"""Kraken WebSocket v2 client.

Connects to wss://ws.kraken.com/v2 (public) and publishes normalised
market data to Redis pub/sub channels for fan-out to frontend clients.

Reconnects automatically with exponential backoff.

Reference: https://docs.kraken.com/api/docs/guides/spot-ws-intro/
WS v2 pair format: BTC/USD (not XBT/USD) — no translation needed for WS.
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Callable

import websockets
from websockets.exceptions import ConnectionClosed

from app.core.logging import get_logger
from app.core.redis import get_redis
from app.schemas.market import OHLCVSchema, TickerSchema

logger = get_logger(__name__)

_WS_PUBLIC_URL = "wss://ws.kraken.com/v2"
_WS_PRIVATE_URL = "wss://ws-auth.kraken.com/v2"

# Redis channel names
TICKER_CHANNEL = "market:ticker:{symbol}"
OHLCV_CHANNEL = "market:ohlcv:{symbol}:{interval}"
BOOK_CHANNEL = "market:book:{symbol}"


class KrakenWebSocketClient:
    """
    Subscribes to Kraken WebSocket v2 channels and publishes to Redis.

    Usage:
        client = KrakenWebSocketClient(symbols=["BTC/USD", "ETH/USD"])
        await client.run()  # Runs forever, reconnecting on disconnect
    """

    def __init__(self, symbols: list[str], intervals: list[int] | None = None) -> None:
        self._symbols = symbols
        self._intervals = intervals or [1, 5, 15, 60]  # 1m, 5m, 15m, 1h
        self._running = False
        self._reconnect_delay = 1.0
        self._max_reconnect_delay = 60.0

    async def run(self) -> None:
        """Run the WebSocket client indefinitely, reconnecting on failure."""
        self._running = True
        while self._running:
            try:
                await self._connect_and_subscribe()
                self._reconnect_delay = 1.0  # Reset on successful connection
            except ConnectionClosed as e:
                logger.warning("Kraken WS disconnected", reason=str(e), delay=self._reconnect_delay)
            except Exception as e:
                logger.error("Kraken WS error", error=str(e), delay=self._reconnect_delay)
            finally:
                if self._running:
                    await asyncio.sleep(self._reconnect_delay)
                    self._reconnect_delay = min(
                        self._reconnect_delay * 2, self._max_reconnect_delay
                    )

    async def stop(self) -> None:
        self._running = False

    async def _connect_and_subscribe(self) -> None:
        logger.info("Connecting to Kraken WebSocket v2", url=_WS_PUBLIC_URL)
        async with websockets.connect(
            _WS_PUBLIC_URL,
            ping_interval=20,
            ping_timeout=10,
            close_timeout=5,
        ) as ws:
            logger.info("Kraken WS connected, subscribing", symbols=self._symbols)

            # Subscribe to ticker channel
            await ws.send(json.dumps({
                "method": "subscribe",
                "params": {"channel": "ticker", "symbol": self._symbols},
            }))

            # Subscribe to OHLC for each interval
            for interval in self._intervals:
                await ws.send(json.dumps({
                    "method": "subscribe",
                    "params": {
                        "channel": "ohlc",
                        "symbol": self._symbols,
                        "interval": interval,
                        "snapshot": True,
                    },
                }))

            # Subscribe to book (L2 depth 10)
            await ws.send(json.dumps({
                "method": "subscribe",
                "params": {"channel": "book", "symbol": self._symbols, "depth": 25},
            }))

            async for raw_message in ws:
                await self._handle_message(json.loads(raw_message))

    async def _handle_message(self, msg: dict[str, object]) -> None:
        channel = msg.get("channel")
        msg_type = msg.get("type")

        # Skip status/subscription confirmation messages
        if channel in ("heartbeat", "status") or msg_type in ("subscribed", "unsubscribed"):
            return

        redis = await get_redis()

        if channel == "ticker":
            await self._handle_ticker(redis, msg)
        elif channel == "ohlc":
            await self._handle_ohlc(redis, msg)
        elif channel == "book":
            await self._handle_book(redis, msg)

    async def _handle_ticker(self, redis: object, msg: dict[str, object]) -> None:
        data_list = msg.get("data", [])
        for data in data_list:  # type: ignore[union-attr]
            symbol: str = data["symbol"]  # type: ignore[index]
            payload = {
                "type": "ticker",
                "symbol": symbol,
                "bid": data.get("bid"),
                "ask": data.get("ask"),
                "last": data.get("last"),
                "volume_24h": data.get("volume_24h"),
                "change_24h_pct": data.get("change_pct_24h"),
                "high_24h": data.get("high_24h"),
                "low_24h": data.get("low_24h"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            channel = TICKER_CHANNEL.format(symbol=symbol.replace("/", "_"))
            await redis.publish(channel, json.dumps(payload))  # type: ignore[union-attr]
            # Cache latest price (5s TTL)
            await redis.set(f"price:{symbol}", str(data.get("last", 0)), ex=5)  # type: ignore[union-attr]

    async def _handle_ohlc(self, redis: object, msg: dict[str, object]) -> None:
        data_list = msg.get("data", [])
        interval_min = msg.get("interval_min") or (
            msg.get("params", {}).get("interval")  # type: ignore[union-attr]
        )
        for data in data_list:  # type: ignore[union-attr]
            symbol: str = data["symbol"]  # type: ignore[index]
            payload = {
                "type": "ohlcv",
                "symbol": symbol,
                "interval": interval_min,
                "time": data.get("interval_begin"),
                "open": data.get("open"),
                "high": data.get("high"),
                "low": data.get("low"),
                "close": data.get("close"),
                "volume": data.get("volume"),
                "vwap": data.get("vwap"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            channel = OHLCV_CHANNEL.format(
                symbol=symbol.replace("/", "_"), interval=interval_min
            )
            await redis.publish(channel, json.dumps(payload))  # type: ignore[union-attr]

    async def _handle_book(self, redis: object, msg: dict[str, object]) -> None:
        data_list = msg.get("data", [])
        for data in data_list:  # type: ignore[union-attr]
            symbol: str = data["symbol"]  # type: ignore[index]
            payload = {
                "type": "orderbook",
                "symbol": symbol,
                "bids": data.get("bids", []),
                "asks": data.get("asks", []),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            channel = BOOK_CHANNEL.format(symbol=symbol.replace("/", "_"))
            await redis.publish(channel, json.dumps(payload))  # type: ignore[union-attr]
