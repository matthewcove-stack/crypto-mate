"""Position sizing algorithms.

All functions return the recommended order quantity in the base asset.
They are pure functions — no I/O, no side effects.
"""
from __future__ import annotations

from decimal import Decimal


def fixed_quantity(quantity: float) -> Decimal:
    """Fixed quantity — always use the specified amount."""
    return Decimal(str(quantity))


def percentage_of_portfolio(
    portfolio_value_usd: float,
    percentage: float,
    current_price: float,
) -> Decimal:
    """
    Size position as a percentage of total portfolio value.
    E.g. 2% of a $50,000 portfolio at $45,000/BTC → buy 0.0222 BTC.
    """
    if current_price <= 0:
        return Decimal("0")
    usd_amount = portfolio_value_usd * (percentage / 100)
    quantity = usd_amount / current_price
    return Decimal(str(quantity)).quantize(Decimal("0.00000001"))


def kelly_criterion(
    win_rate: float,
    avg_win_pct: float,
    avg_loss_pct: float,
    portfolio_value_usd: float,
    current_price: float,
    max_fraction: float = 0.25,
) -> Decimal:
    """
    Kelly Criterion position sizing.
    f* = (p * b - q) / b
    where p = win probability, q = 1-p, b = win/loss ratio.
    Capped at max_fraction of portfolio to prevent overbetting.
    """
    if avg_loss_pct <= 0 or win_rate <= 0 or win_rate >= 1:
        return Decimal("0")

    p = win_rate
    q = 1.0 - win_rate
    b = avg_win_pct / avg_loss_pct

    kelly_fraction = (p * b - q) / b
    # Apply half-Kelly for safety, cap at max_fraction
    safe_fraction = min(kelly_fraction * 0.5, max_fraction)
    safe_fraction = max(safe_fraction, 0.0)

    usd_amount = portfolio_value_usd * safe_fraction
    if current_price <= 0:
        return Decimal("0")
    quantity = usd_amount / current_price
    return Decimal(str(quantity)).quantize(Decimal("0.00000001"))


def atr_based(
    portfolio_value_usd: float,
    current_price: float,
    atr: float,
    risk_pct: float = 1.0,
    stop_atr_multiplier: float = 2.0,
) -> Decimal:
    """
    ATR-based position sizing: risk a fixed percentage of portfolio per trade,
    with stop distance defined as a multiple of ATR.

    stop_distance = atr * stop_atr_multiplier
    usd_at_risk   = portfolio_value_usd * (risk_pct / 100)
    quantity      = usd_at_risk / stop_distance
    """
    if atr <= 0 or current_price <= 0:
        return Decimal("0")

    stop_distance = atr * stop_atr_multiplier
    usd_at_risk = portfolio_value_usd * (risk_pct / 100)
    quantity = usd_at_risk / stop_distance
    return Decimal(str(quantity)).quantize(Decimal("0.00000001"))
