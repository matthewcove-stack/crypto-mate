"""Technical indicator calculations.

All indicators operate on lists of OHLCVSchema (chronological order, oldest first).
Returns are plain dicts for easy JSON serialisation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.schemas.market import OHLCVSchema


@dataclass
class RSIResult:
    value: float
    period: int


@dataclass
class MACDResult:
    macd: float
    signal: float
    histogram: float
    fast: int
    slow: int
    signal_period: int


@dataclass
class BollingerBandsResult:
    upper: float
    middle: float
    lower: float
    bandwidth: float
    period: int
    std_dev: float


@dataclass
class IndicatorSet:
    """Full set of computed indicators for a symbol."""

    rsi_14: RSIResult | None
    macd: MACDResult | None
    bb_20: BollingerBandsResult | None
    ema_50: float | None
    ema_200: float | None
    atr_14: float | None


def _ema(prices: list[float], period: int) -> list[float]:
    """Exponential Moving Average."""
    if len(prices) < period:
        return []
    k = 2.0 / (period + 1)
    result = [sum(prices[:period]) / period]  # Seed with SMA
    for price in prices[period:]:
        result.append(price * k + result[-1] * (1 - k))
    return result


def _sma(prices: list[float], period: int) -> list[float]:
    """Simple Moving Average."""
    if len(prices) < period:
        return []
    return [
        sum(prices[i : i + period]) / period for i in range(len(prices) - period + 1)
    ]


def calculate_rsi(candles: list[OHLCVSchema], period: int = 14) -> RSIResult | None:
    """
    RSI using Wilder's smoothing method.
    Requires at least period + 1 candles.
    """
    closes = [c.close for c in candles]
    if len(closes) < period + 1:
        return None

    gains, losses = [], []
    for i in range(1, len(closes)):
        delta = closes[i] - closes[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(abs(min(delta, 0.0)))

    # Initial averages (simple average for seed)
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    # Wilder's smoothing
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return RSIResult(value=100.0, period=period)
    rs = avg_gain / avg_loss
    return RSIResult(value=round(100.0 - (100.0 / (1 + rs)), 4), period=period)


def calculate_macd(
    candles: list[OHLCVSchema],
    fast: int = 12,
    slow: int = 26,
    signal_period: int = 9,
) -> MACDResult | None:
    """MACD = fast_EMA - slow_EMA, Signal = EMA of MACD."""
    closes = [c.close for c in candles]
    if len(closes) < slow + signal_period:
        return None

    fast_ema = _ema(closes, fast)
    slow_ema = _ema(closes, slow)

    # Align: slow_ema starts later, so trim fast_ema to match
    offset = slow - fast
    fast_aligned = fast_ema[offset:]
    macd_line = [f - s for f, s in zip(fast_aligned, slow_ema, strict=False)]

    if len(macd_line) < signal_period:
        return None

    signal_line = _ema(macd_line, signal_period)
    if not signal_line:
        return None

    macd_val = macd_line[-1]
    sig_val = signal_line[-1]
    return MACDResult(
        macd=round(macd_val, 8),
        signal=round(sig_val, 8),
        histogram=round(macd_val - sig_val, 8),
        fast=fast,
        slow=slow,
        signal_period=signal_period,
    )


def calculate_bollinger_bands(
    candles: list[OHLCVSchema], period: int = 20, std_dev: float = 2.0
) -> BollingerBandsResult | None:
    """Bollinger Bands: middle ± (std_dev × standard deviation)."""
    closes = [c.close for c in candles]
    if len(closes) < period:
        return None

    window = closes[-period:]
    middle = sum(window) / period
    variance = sum((x - middle) ** 2 for x in window) / period
    sigma = math.sqrt(variance)
    band = std_dev * sigma

    return BollingerBandsResult(
        upper=round(middle + band, 8),
        middle=round(middle, 8),
        lower=round(middle - band, 8),
        bandwidth=round((band * 2) / middle * 100, 4) if middle else 0.0,
        period=period,
        std_dev=std_dev,
    )


def calculate_atr(candles: list[OHLCVSchema], period: int = 14) -> float | None:
    """Average True Range — measures volatility."""
    if len(candles) < period + 1:
        return None

    true_ranges = []
    for i in range(1, len(candles)):
        high = candles[i].high
        low = candles[i].low
        prev_close = candles[i - 1].close
        tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        true_ranges.append(tr)

    # Wilder's smoothing
    atr = sum(true_ranges[:period]) / period
    for tr in true_ranges[period:]:
        atr = (atr * (period - 1) + tr) / period

    return round(atr, 8)


def compute_indicator_set(candles: list[OHLCVSchema]) -> IndicatorSet:
    """Compute the full standard indicator set from a candle series."""
    closes = [c.close for c in candles]
    ema_50_series = _ema(closes, 50)
    ema_200_series = _ema(closes, 200)

    return IndicatorSet(
        rsi_14=calculate_rsi(candles, period=14),
        macd=calculate_macd(candles),
        bb_20=calculate_bollinger_bands(candles),
        ema_50=round(ema_50_series[-1], 8) if ema_50_series else None,
        ema_200=round(ema_200_series[-1], 8) if ema_200_series else None,
        atr_14=calculate_atr(candles),
    )
