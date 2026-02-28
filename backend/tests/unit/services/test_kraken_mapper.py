"""Unit tests for Kraken ↔ internal pair/asset mapping."""
from __future__ import annotations

import pytest

from app.services.exchange.kraken.mapper import (
    kraken_pair_for_rest,
    normalise_asset,
    normalise_pair,
    map_ohlcv,
    map_ticker,
    _calculate_change_pct,
)


class TestPairNormalisation:
    def test_xxbtzusd_to_btc_usd(self) -> None:
        assert normalise_pair("XXBTZUSD") == "BTC/USD"

    def test_xethzusd_to_eth_usd(self) -> None:
        assert normalise_pair("XETHZUSD") == "ETH/USD"

    def test_short_form_xbtusd(self) -> None:
        assert normalise_pair("XBTUSD") == "BTC/USD"

    def test_short_form_ethusd(self) -> None:
        assert normalise_pair("ETHUSD") == "ETH/USD"

    def test_unknown_pair_heuristic(self) -> None:
        # Unknown pair should still produce a sensible result
        result = normalise_pair("ADAUSD")
        assert "/" in result

    def test_normalised_to_rest_btc(self) -> None:
        result = kraken_pair_for_rest("BTC/USD")
        assert result in {"XBTUSD", "XXBTZUSD"}

    def test_normalised_to_rest_eth(self) -> None:
        result = kraken_pair_for_rest("ETH/USD")
        assert result in {"ETHUSD", "XETHZUSD"}


class TestAssetNormalisation:
    def test_xxbt_to_btc(self) -> None:
        assert normalise_asset("XXBT") == "BTC"

    def test_xbt_to_btc(self) -> None:
        assert normalise_asset("XBT") == "BTC"

    def test_zusd_to_usd(self) -> None:
        assert normalise_asset("ZUSD") == "USD"

    def test_xeth_to_eth(self) -> None:
        assert normalise_asset("XETH") == "ETH"

    def test_unknown_asset_passthrough(self) -> None:
        assert normalise_asset("DOGE") == "DOGE"


class TestOHLCVMapper:
    def test_map_ohlcv_basic(self) -> None:
        raw_candles = [
            [1706745600, "45000.0", "45500.0", "44800.0", "45200.0", "45100.0", "12.5", 87],
            [1706749200, "45200.0", "45800.0", "45100.0", "45600.0", "45400.0", "15.2", 102],
        ]
        candles = map_ohlcv(raw_candles)  # type: ignore[arg-type]
        assert len(candles) == 2
        assert candles[0].open == 45000.0
        assert candles[0].high == 45500.0
        assert candles[0].low == 44800.0
        assert candles[0].close == 45200.0
        assert candles[0].volume == 12.5

    def test_map_ohlcv_empty(self) -> None:
        assert map_ohlcv([]) == []

    def test_map_ohlcv_timestamps_are_utc(self) -> None:
        import datetime
        raw_candles = [[1706745600, "45000.0", "45500.0", "44800.0", "45200.0", "45100.0", "12.5", 87]]
        candles = map_ohlcv(raw_candles)  # type: ignore[arg-type]
        assert candles[0].time.tzinfo == datetime.timezone.utc


class TestTickerMapper:
    def test_map_ticker_basic(self) -> None:
        raw = {
            "a": ["45300.00", 1, "1.000"],
            "b": ["45290.00", 1, "1.000"],
            "c": ["45295.00", "0.001"],
            "v": ["100.0", "2500.0"],
            "p": ["45100.0", "45200.0"],
            "t": [100, 2500],
            "l": ["44800.0", "44000.0"],
            "h": ["45600.0", "46000.0"],
            "o": "45000.0",
        }
        ticker = map_ticker("XXBTZUSD", raw)
        assert ticker.pair == "BTC/USD"
        assert ticker.exchange == "kraken"
        assert ticker.ask == 45300.0
        assert ticker.bid == 45290.0
        assert ticker.last == 45295.0
        assert ticker.volume_24h == 2500.0


class TestChangePct:
    def test_positive_change(self) -> None:
        pct = _calculate_change_pct(100.0, 105.0)
        assert pct == pytest.approx(5.0, rel=1e-4)

    def test_negative_change(self) -> None:
        pct = _calculate_change_pct(100.0, 90.0)
        assert pct == pytest.approx(-10.0, rel=1e-4)

    def test_zero_open_returns_zero(self) -> None:
        assert _calculate_change_pct(0.0, 100.0) == 0.0
