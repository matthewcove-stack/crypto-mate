"""CryptoMate FastAPI application factory."""
from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.redis import close_redis, get_redis
from app.utils.exceptions import CryptoMateError, ExchangeAPIError

configure_logging(settings.log_level)
logger = get_logger(__name__)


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

    yield

    # Shutdown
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

    return app


app = create_app()
