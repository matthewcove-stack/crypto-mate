"""API v1 router — assembles all endpoint routers."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import health, indicators, markets, portfolio

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router)
api_router.include_router(markets.router)
api_router.include_router(indicators.router)
api_router.include_router(portfolio.router)
