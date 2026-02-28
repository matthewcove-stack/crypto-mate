"""Health check endpoint."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.core.redis import ping_redis
from app.schemas.common import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus, summary="Health check")
async def health_check() -> HealthStatus:
    """
    Returns service health status and connectivity for each backing service.
    Always returns 200 — use the `status` field to determine health.
    """
    redis_ok = await ping_redis()

    service_statuses = {
        "redis": "ok" if redis_ok else "error",
        "trading_mode": settings.trading_mode,
    }

    overall = "ok" if all(v in {"ok", "paper", "live"} for v in service_statuses.values()) else "degraded"

    return HealthStatus(
        status=overall,
        version=settings.app_version,
        trading_mode=settings.trading_mode,
        services=service_statuses,
    )
