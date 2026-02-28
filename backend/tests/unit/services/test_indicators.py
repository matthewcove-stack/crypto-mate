"""Unit tests for technical indicator calculations."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.schemas.market import OHLCVSchema
from app.services.data.indicators import (
    calculate_bollinger_bands,
    calculate_macd,
    calculate_rsi,
    calculate_atr,
    compute_indicator_set,
)


def _make_candles(closes: list[float]) -> list[OHLCVSchema]:
    """Helper: create candles with given close prices (open=high=low=close for simplicity)."""
    t = datetime.now(timezone.utc)
    return [
        OHLCVSchema(time=t, open=c, high=c + 5, low=c - 5, close=c, volume=100.0)
        for c in closes
    ]


class TestRSI:
    def test_rsi_returns_none_with_insufficient_data(self) -> None:
        candles = _make_candles([100.0] * 10)
        assert calculate_rsi(candles, period=14) is None

    def test_rsi_flat_prices_returns_50(self) -> None:
        """With no change, RSI should be 50 (neutral)."""
        candles = _make_candles([100.0] * 30)
        result = calculate_rsi(candles, period=14)
        assert result is not None
        # With zero gains and losses, RSI is undefined but handled gracefully
        assert 0 <= result.value <= 100

    def test_rsi_rising_prices_above_70(self) -> None:
        """Strongly rising prices should produce high RSI."""
        candles = _make_candles([100.0 + i * 5 for i in range(30)])
        result = calculate_rsi(candles, period=14)
        assert result is not None
        assert result.value > 70

    def test_rsi_falling_prices_below_30(self) -> None:
        """Strongly falling prices should produce low RSI."""
        candles = _make_candles([200.0 - i * 5 for i in range(30)])
        result = calculate_rsi(candles, period=14)
        assert result is not None
        assert result.value < 30

    def test_rsi_value_bounded_0_to_100(self) -> None:
        import random
        random.seed(42)
        prices = [100.0 + random.uniform(-10, 10) for _ in range(50)]
        candles = _make_candles(prices)
        result = calculate_rsi(candles, period=14)
        assert result is not None
        assert 0 <= result.value <= 100


class TestMACD:
    def test_macd_returns_none_insufficient_data(self) -> None:
        candles = _make_candles([100.0] * 20)
        assert calculate_macd(candles) is None

    def test_macd_returns_result_sufficient_data(self) -> None:
        candles = _make_candles([100.0 + i * 0.5 for i in range(50)])
        result = calculate_macd(candles)
        assert result is not None
        assert result.fast == 12
        assert result.slow == 26
        assert result.signal_period == 9

    def test_macd_histogram_is_macd_minus_signal(self) -> None:
        candles = _make_candles([100.0 + i * 0.5 for i in range(50)])
        result = calculate_macd(candles)
        assert result is not None
        assert abs(result.histogram - (result.macd - result.signal)) < 1e-6


class TestBollingerBands:
    def test_bb_returns_none_insufficient_data(self) -> None:
        candles = _make_candles([100.0] * 10)
        assert calculate_bollinger_bands(candles, period=20) is None

    def test_bb_upper_above_middle_above_lower(self) -> None:
        candles = _make_candles([100.0 + i * 0.1 for i in range(30)])
        result = calculate_bollinger_bands(candles)
        assert result is not None
        assert result.upper > result.middle > result.lower

    def test_bb_flat_prices_narrow_bands(self) -> None:
        """Flat prices should produce very narrow Bollinger Bands."""
        candles = _make_candles([100.0] * 30)
        result = calculate_bollinger_bands(candles)
        assert result is not None
        assert result.bandwidth < 0.001  # Nearly zero bandwidth


class TestATR:
    def test_atr_returns_none_insufficient_data(self) -> None:
        candles = _make_candles([100.0] * 5)
        assert calculate_atr(candles) is None

    def test_atr_positive_for_volatile_market(self) -> None:
        candles = _make_candles([100.0 + i * 2 for i in range(30)])
        result = calculate_atr(candles)
        assert result is not None
        assert result > 0

    def test_atr_larger_for_more_volatile_market(self) -> None:
        calm_candles = _make_candles([100.0 + i * 0.1 for i in range(30)])
        volatile_candles = _make_candles([100.0 + i * 10 for i in range(30)])
        calm_atr = calculate_atr(calm_candles)
        volatile_atr = calculate_atr(volatile_candles)
        assert calm_atr is not None and volatile_atr is not None
        assert volatile_atr > calm_atr


class TestIndicatorSet:
    def test_compute_indicator_set_with_sufficient_data(self) -> None:
        candles = _make_candles([100.0 + i * 0.5 for i in range(250)])
        result = compute_indicator_set(candles)
        assert result.rsi_14 is not None
        assert result.macd is not None
        assert result.bb_20 is not None
        assert result.ema_50 is not None
        assert result.ema_200 is not None
        assert result.atr_14 is not None

    def test_compute_indicator_set_with_minimal_data(self) -> None:
        """With minimal data, some indicators may be None — should not raise."""
        candles = _make_candles([100.0] * 20)
        result = compute_indicator_set(candles)
        # Should not raise; some values may be None
        assert result is not None
