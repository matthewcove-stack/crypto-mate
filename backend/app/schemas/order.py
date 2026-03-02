"""Order request/response schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class PlaceOrderRequest(BaseModel):
    """Request body for placing a new order."""

    symbol: str = Field(..., description="Trading pair e.g. BTC/USD")
    side: Literal["buy", "sell"]
    order_type: Literal["market", "limit", "stop-limit"] = Field(alias="type", default="market")
    quantity: Decimal = Field(..., gt=0, description="Order quantity in base asset")
    price: Decimal | None = Field(None, gt=0, description="Limit price (required for limit/stop-limit)")
    stop_price: Decimal | None = Field(None, gt=0, description="Stop trigger price (stop-limit only)")

    model_config = {"populate_by_name": True}

    @field_validator("symbol")
    @classmethod
    def normalise_symbol(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def validate_price_for_order_type(self) -> PlaceOrderRequest:
        if self.order_type == "limit" and self.price is None:
            raise ValueError("Limit orders require a price")
        if self.order_type == "stop-limit" and (self.price is None or self.stop_price is None):
            raise ValueError("Stop-limit orders require both price and stop_price")
        return self


class OrderSchema(BaseModel):
    """Full order representation returned by the API."""

    id: uuid.UUID
    exchange: str
    symbol: str
    side: str
    order_type: str
    status: str
    trading_mode: str
    quantity: Decimal
    price: Decimal | None
    stop_price: Decimal | None
    filled_quantity: Decimal
    average_fill_price: Decimal | None
    fee: Decimal
    exchange_order_id: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    orders: list[OrderSchema]
    total: int
