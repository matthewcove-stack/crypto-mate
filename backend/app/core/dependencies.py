"""FastAPI dependency providers."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.services.exchange.base import ExchangeAdapter
from app.services.exchange.factory import get_exchange_adapter
from app.services.risk.risk_manager import RiskManager
from app.services.trading.order_manager import OrderManager
from app.services.trading.paper_engine import PaperTradingEngine
from app.services.trading.position_manager import PositionManager

bearer_scheme = HTTPBearer(auto_error=False)

DbDep = Annotated[AsyncSession, Depends(get_db)]
ExchangeDep = Annotated[ExchangeAdapter, Depends(get_exchange_adapter)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str:
    """Validate JWT bearer token and return user subject."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    subject = decode_access_token(credentials.credentials)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return subject


CurrentUserDep = Annotated[str, Depends(get_current_user)]


# ── Trading service dependencies ──────────────────────────────────────────────

def get_risk_manager(db: DbDep) -> RiskManager:
    return RiskManager(db)


def get_paper_engine() -> PaperTradingEngine:
    return PaperTradingEngine()


def get_position_manager(db: DbDep) -> PositionManager:
    return PositionManager(db)


def get_order_manager(
    db: DbDep,
    exchange: ExchangeDep,
    risk: Annotated[RiskManager, Depends(get_risk_manager)],
    paper: Annotated[PaperTradingEngine, Depends(get_paper_engine)],
    positions: Annotated[PositionManager, Depends(get_position_manager)],
) -> OrderManager:
    return OrderManager(db, exchange, risk, paper, positions)


RiskManagerDep = Annotated[RiskManager, Depends(get_risk_manager)]
PositionManagerDep = Annotated[PositionManager, Depends(get_position_manager)]
OrderManagerDep = Annotated[OrderManager, Depends(get_order_manager)]
