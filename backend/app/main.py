"""CryptoMate FastAPI application factory."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.redis import close_redis, get_redis
from app.services.exchange.kraken.websocket import KrakenWebSocketClient
from app.utils.exceptions import CryptoMateError, ExchangeAPIError
from app.websocket.manager import connection_manager

configure_logging(settings.log_level)
logger = get_logger(__name__)

# Default pairs to subscribe to on startup
_DEFAULT_WS_SYMBOLS = ["BTC/USD", "ETH/USD", "SOL/USD", "XRP/USD"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup → yield → shutdown."""
    logger.info(
        "Starting CryptoMate",
        version=settings.app_version,
        env=settings.app_env,
        trading_mode=settings.trading_mode,
    )
    if settings.is_live_trading:
        logger.warning(
            "LIVE TRADING MODE ACTIVE — real orders will be placed on the exchange",
            exchange="kraken",
        )

    # Verify Redis connection on startup
    redis = await get_redis()
    await redis.ping()
    logger.info("Redis connected")

    # Start Kraken WebSocket data feed in the background
    kraken_ws = KrakenWebSocketClient(symbols=_DEFAULT_WS_SYMBOLS)
    ws_task = asyncio.create_task(kraken_ws.run(), name="kraken_ws_feed")
    logger.info("Kraken WebSocket feed started", symbols=_DEFAULT_WS_SYMBOLS)

    yield

    # Shutdown
    ws_task.cancel()
    try:
        await ws_task
    except asyncio.CancelledError:
        pass
    await kraken_ws.stop()
    await close_redis()
    logger.info("CryptoMate shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-enabled crypto trading bot API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────────────
    origins = (
        ["http://localhost:3000", "http://127.0.0.1:3000"]
        if settings.is_development
        else []  # Set production origins via env in production
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception Handlers ───────────────────────────────────────────────────
    @app.exception_handler(ExchangeAPIError)
    async def exchange_error_handler(request: Request, exc: ExchangeAPIError) -> JSONResponse:
        logger.error("Exchange API error", path=str(request.url), error=str(exc))
        return JSONResponse(
            status_code=502,
            content={"success": False, "error": "Exchange error", "detail": str(exc)},
        )

    @app.exception_handler(CryptoMateError)
    async def domain_error_handler(request: Request, exc: CryptoMateError) -> JSONResponse:
        logger.error("Domain error", path=str(request.url), error=str(exc))
        return JSONResponse(
            status_code=400,
            content={"success": False, "error": type(exc).__name__, "detail": str(exc)},
        )

    # ── Routes ───────────────────────────────────────────────────────────────
    app.include_router(api_router)

    # ── WebSocket Endpoint ───────────────────────────────────────────────────
    @app.websocket("/ws/market/{pair:path}")
    async def market_websocket(websocket: WebSocket, pair: str) -> None:
        """
        WebSocket endpoint for real-time market data.

        Clients connect to `/ws/market/BTC/USD` and receive a stream of
        JSON messages for ticker, OHLCV candles, and order book updates.

        Message format:
            {"type": "ticker", "symbol": "BTC/USD", "last": 45300.0, ...}
            {"type": "ohlcv", "symbol": "BTC/USD", "interval": 1, ...}
            {"type": "orderbook", "symbol": "BTC/USD", "bids": [...], "asks": [...]}
        """
        await connection_manager.connect(websocket, pair)
        try:
            await connection_manager.stream_market_data(websocket, pair)
        except WebSocketDisconnect:
            pass
        finally:
            connection_manager.disconnect(websocket, pair)

    return app


app = create_app()
