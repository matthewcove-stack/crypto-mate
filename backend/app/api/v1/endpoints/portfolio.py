"""Portfolio and balance endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import ExchangeDep
from app.schemas.portfolio import PortfolioSchema
from app.utils.exceptions import AuthenticationError, ExchangeAPIError

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get(
    "/balances",
    response_model=PortfolioSchema,
    summary="Get account balances",
)
async def get_balances(exchange: ExchangeDep) -> PortfolioSchema:
    """
    Returns account balances from the exchange.

    In **paper** trading mode, returns simulated paper balances.
    In **live** mode, returns real exchange balances (requires valid API keys).
    """
    try:
        return await exchange.get_portfolio()
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Exchange authentication failed: {e}",
        ) from e
    except ExchangeAPIError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e
