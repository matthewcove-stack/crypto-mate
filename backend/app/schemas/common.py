"""Common response envelope schemas."""
from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")  # noqa: UP046


class APIResponse(BaseModel, Generic[DataT]):  # noqa: UP046
    """Standard API response envelope."""

    success: bool = True
    data: DataT
    message: str = ""


class ErrorResponse(BaseModel):
    """Standard error response."""

    success: bool = False
    error: str
    detail: str | None = None


class HealthStatus(BaseModel):
    """Health check response."""

    status: str = Field(description="ok | degraded | error")
    version: str
    trading_mode: str
    services: dict[str, str] = Field(default_factory=dict)
