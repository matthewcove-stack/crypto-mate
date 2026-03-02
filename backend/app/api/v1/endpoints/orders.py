"""Orders API endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import ExchangeDep, OrderManagerDep
from app.schemas.order import OrderListResponse, OrderSchema, PlaceOrderRequest
from app.utils.exceptions import RiskViolationError

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderSchema, status_code=status.HTTP_201_CREATED)
async def place_order(
    request: PlaceOrderRequest,
    order_manager: OrderManagerDep,
    exchange: ExchangeDep,
) -> OrderSchema:
    """
    Place a new order (paper or live depending on TRADING_MODE).

    The order goes through:
    1. Risk check (balance, position limits, daily loss, duplicates)
    2. Paper or live execution
    3. Position update
    """
    try:
        # Fetch current price and portfolio for risk checks
        ticker = await exchange.get_ticker(request.symbol)
        portfolio = await exchange.get_portfolio()
        current_price = float(ticker.last)
        return await order_manager.place_order(request, portfolio, current_price)
    except RiskViolationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "Risk violation", "violations": e.violations},
        ) from e
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("", response_model=OrderListResponse)
async def list_orders(
    order_manager: OrderManagerDep,
    symbol: str | None = Query(None, description="Filter by trading pair"),
    order_status: str | None = Query(None, alias="status", description="Filter by status"),
    limit: int = Query(50, ge=1, le=200),
) -> OrderListResponse:
    """List orders with optional filters."""
    orders = await order_manager.list_orders(symbol=symbol, status=order_status, limit=limit)
    return OrderListResponse(orders=orders, total=len(orders))


@router.delete("/{order_id}", response_model=OrderSchema)
async def cancel_order(
    order_id: str,
    order_manager: OrderManagerDep,
) -> OrderSchema:
    """Cancel a pending or open order."""
    try:
        return await order_manager.cancel_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
