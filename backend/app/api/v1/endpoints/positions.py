"""Positions API endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.dependencies import PositionManagerDep
from app.schemas.position import PositionListResponse

router = APIRouter(prefix="/positions", tags=["positions"])


@router.get("", response_model=PositionListResponse)
async def list_positions(
    position_manager: PositionManagerDep,
    position_status: str | None = Query("open", alias="status", description="open | closed | None for all"),
    symbol: str | None = Query(None, description="Filter by trading pair"),
) -> PositionListResponse:
    """List positions with optional filters."""
    return await position_manager.list_positions(status=position_status, symbol=symbol)
