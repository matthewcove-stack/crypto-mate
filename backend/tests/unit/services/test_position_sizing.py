"""Tests for position sizing strategies."""
from __future__ import annotations

from decimal import Decimal

import pytest

from app.services.risk.sizing import (
    atr_based,
    fixed_quantity,
    kelly_criterion,
    percentage_of_portfolio,
)


class TestFixedQuantity:
    def test_returns_decimal(self) -> None:
        qty = fixed_quantity(0.5)
        assert qty == Decimal("0.5")

    def test_fractional_quantity(self) -> None:
        qty = fixed_quantity(0.001)
        assert qty == Decimal("0.001")


class TestPercentageOfPortfolio:
    def test_two_percent_of_50k_at_price_45k(self) -> None:
        # 2% of $50,000 = $1,000; $1,000 / $45,000 ≈ 0.02222 BTC
        qty = percentage_of_portfolio(
            portfolio_value_usd=50_000.0,
            percentage=2.0,
            current_price=45_000.0,
        )
        assert float(qty) == pytest.approx(50_000.0 * 0.02 / 45_000.0, rel=0.001)

    def test_zero_price_returns_zero(self) -> None:
        qty = percentage_of_portfolio(1000.0, 10.0, 0.0)
        assert qty == Decimal("0")

    def test_hundred_percent(self) -> None:
        qty = percentage_of_portfolio(1_000.0, 100.0, 1_000.0)
        assert float(qty) == pytest.approx(1.0, rel=0.001)


class TestKellyCriterion:
    def test_positive_edge(self) -> None:
        # avg_win=20%, avg_loss=10% → b=2; p=0.6 → Kelly=(0.6*2-0.4)/2=0.4
        # half-Kelly=0.2 → $10,000*0.2=2000; 2000/1000=2.0
        qty = kelly_criterion(
            win_rate=0.6,
            avg_win_pct=20.0,
            avg_loss_pct=10.0,
            portfolio_value_usd=10_000.0,
            current_price=1_000.0,
        )
        assert float(qty) == pytest.approx(2.0, rel=0.01)

    def test_negative_edge_returns_zero(self) -> None:
        # win_rate=0.3, equal avg_win/loss → kelly = (0.3-0.7)/1 = -0.4 → 0
        qty = kelly_criterion(
            win_rate=0.3,
            avg_win_pct=10.0,
            avg_loss_pct=10.0,
            portfolio_value_usd=10_000.0,
            current_price=1_000.0,
        )
        assert qty == Decimal("0")

    def test_capped_at_max_fraction(self) -> None:
        # Very high edge; max_fraction=0.05 → at most 5% of $10,000/$1,000 = 0.5 BTC
        qty = kelly_criterion(
            win_rate=0.99,
            avg_win_pct=100.0,
            avg_loss_pct=1.0,
            portfolio_value_usd=10_000.0,
            current_price=1_000.0,
            max_fraction=0.05,
        )
        assert float(qty) <= 0.5 + 0.001

    def test_invalid_win_rate_zero(self) -> None:
        qty = kelly_criterion(0.0, 20.0, 10.0, 10_000.0, 1_000.0)
        assert qty == Decimal("0")


class TestATRBased:
    def test_normal_sizing(self) -> None:
        # risk_pct=1.0%, portfolio=$10,000 → $100 at risk
        # ATR=200, stop_multiplier=2.0 → stop_distance=400
        # qty = 100/400 = 0.25
        qty = atr_based(
            portfolio_value_usd=10_000.0,
            current_price=50_000.0,
            atr=200.0,
            risk_pct=1.0,
            stop_atr_multiplier=2.0,
        )
        assert float(qty) == pytest.approx(0.25, rel=0.001)

    def test_zero_atr_returns_zero(self) -> None:
        qty = atr_based(10_000.0, 50_000.0, 0.0, 1.0, 2.0)
        assert qty == Decimal("0")

    def test_zero_price_returns_zero(self) -> None:
        qty = atr_based(10_000.0, 0.0, 200.0, 1.0, 2.0)
        assert qty == Decimal("0")
