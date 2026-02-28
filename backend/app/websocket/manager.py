"""WebSocket connection manager — fan-out from Redis pub/sub to frontend clients."""
from __future__ import annotations

import asyncio
import json
from collections import defaultdict

from fastapi import WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
from app.core.redis import get_redis

logger = get_logger(__name__)


class ConnectionManager:
    """
    Manages frontend WebSocket connections.

    Each connected client subscribes to specific Redis channels (e.g. ticker,
    ohlcv for a pair). Messages published by KrakenWebSocketClient are fanned
    out to all interested frontend clients.

    Architecture:
        KrakenWSClient → Redis Pub/Sub → ConnectionManager → Browser WebSocket
    """

    def __init__(self) -> None:
        # symbol → set of connected WebSocket clients
        self._subscribers: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, websocket: WebSocket, symbol: str) -> None:
        """Accept a new WebSocket connection and subscribe it to a symbol's channels."""
        await websocket.accept()
        self._subscribers[symbol].add(websocket)
        logger.info("WebSocket client connected", symbol=symbol, total=len(self._subscribers[symbol]))

    def disconnect(self, websocket: WebSocket, symbol: str) -> None:
        """Remove a client from subscriptions."""
        self._subscribers[symbol].discard(websocket)
        logger.info("WebSocket client disconnected", symbol=symbol, remaining=len(self._subscribers[symbol]))

    async def stream_market_data(self, websocket: WebSocket, symbol: str) -> None:
        """
        Stream Redis pub/sub messages to a connected WebSocket client.
        Runs until the client disconnects.
        """
        redis = await get_redis()
        pubsub = redis.pubsub()

        # Normalise symbol for Redis channel names (BTC/USD → BTC_USD)
        safe_symbol = symbol.replace("/", "_")

        channels = [
            f"market:ticker:{safe_symbol}",
            f"market:ohlcv:{safe_symbol}:1",
            f"market:ohlcv:{safe_symbol}:5",
            f"market:ohlcv:{safe_symbol}:60",
            f"market:book:{safe_symbol}",
        ]
        await pubsub.subscribe(*channels)
        logger.debug("Subscribed to Redis channels", channels=channels)

        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                try:
                    await websocket.send_text(message["data"])
                except WebSocketDisconnect:
                    break
                except Exception as e:
                    logger.warning("WS send error", error=str(e))
                    break
        finally:
            await pubsub.unsubscribe(*channels)
            await pubsub.aclose()

    async def broadcast_to_symbol(self, symbol: str, data: dict[str, object]) -> None:
        """Directly broadcast a message to all clients subscribed to a symbol."""
        disconnected = set()
        for ws in self._subscribers.get(symbol, set()):
            try:
                await ws.send_text(json.dumps(data))
            except Exception:
                disconnected.add(ws)
        for ws in disconnected:
            self._subscribers[symbol].discard(ws)


# Singleton instance shared across the application
connection_manager = ConnectionManager()
