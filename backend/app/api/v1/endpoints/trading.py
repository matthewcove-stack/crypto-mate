"""Trading control endpoints — kill switch, trading status."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.core.dependencies import OrderManagerDep

router = APIRouter(prefix="/trading", tags=["trading"])


@router.post("/kill-switch", response_model=dict)
async def kill_switch(order_manager: OrderManagerDep) -> dict[str, int]:
    """
    Emergency kill switch — cancels all pending/open orders immediately.

    Does NOT close positions (that remains the trader's explicit decision).
    Use this when you need to halt all activity immediately.
    """
    return await order_manager.kill_switch()


@router.get("/status")
async def trading_status() -> dict[str, str]:
    """Return the current trading mode and safety status."""
    return {
        "trading_mode": settings.trading_mode,
        "is_live": str(settings.is_live_trading),
        "exchange": "kraken",
    }
