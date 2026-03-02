"""Kraken ↔ internal normalisation.

CRITICAL: Kraken uses two different pair naming conventions:
  - REST API: legacy format e.g. 'XBTUSD', 'XXBTZUSD', 'XETHZUSD'
  - WebSocket v2: readable format e.g. 'BTC/USD', 'ETH/USD'

This mapper handles translation between Kraken's formats and the
internal normalised format used throughout CryptoMate: 'BTC/USD'.
"""
from __future__ import annotations

from datetime import UTC, datetime

from app.schemas.market import (
    OHLCVSchema,
    OrderBookLevel,
    OrderBookSchema,
    TickerSchema,
    TradingPairSchema,
)
from app.schemas.portfolio import BalanceSchema, PortfolioSchema

# REST pair → normalised pair
# Kraken uses 'X' prefix for crypto, 'Z' prefix for fiat in legacy pairs
_REST_TO_NORMALISED: dict[str, str] = {
    "XXBTZUSD": "BTC/USD",
    "XXBTZEUR": "BTC/EUR",
    "XETHZUSD": "ETH/USD",
    "XETHZEUR": "ETH/EUR",
    "XSOLUSD": "SOL/USD",
    "XXRPZUSD": "XRP/USD",
    "XDOTZUSD": "DOT/USD",
    "ADAUSD": "ADA/USD",
    "AVAXUSD": "AVAX/USD",
    "MATICUSD": "MATIC/USD",
    "LINKUSD": "LINK/USD",
    # Shortened forms also used by Kraken
    "XBTUSD": "BTC/USD",
    "ETHUSD": "ETH/USD",
    "SOLUSD": "SOL/USD",
    "XRPUSD": "XRP/USD",
}
_NORMALISED_TO_REST: dict[str, str] = {v: k for k, v in _REST_TO_NORMALISED.items()}

# Asset name normalisation (Kraken uses XXBT for BTC, ZUSD for USD, etc.)
_ASSET_NORMALISED: dict[str, str] = {
    "XXBT": "BTC",
    "XBT": "BTC",
    "XETH": "ETH",
    "ETH": "ETH",
    "ZUSD": "USD",
    "USD": "USD",
    "ZEUR": "EUR",
    "EUR": "EUR",
    "XSOL": "SOL",
    "SOL": "SOL",
}


def normalise_pair(kraken_pair: str) -> str:
    """Convert a Kraken REST pair name to normalised format (BTC/USD)."""
    if kraken_pair in _REST_TO_NORMALISED:
        return _REST_TO_NORMALISED[kraken_pair]
    # Try to parse unknown pairs by inserting slash
    if "/" not in kraken_pair and len(kraken_pair) >= 6:
        # Heuristic: last 3 chars are quote, rest is base
        base = kraken_pair[:-3]
        quote = kraken_pair[-3:]
        norm_base = _ASSET_NORMALISED.get(base, base)
        norm_quote = _ASSET_NORMALISED.get(quote, quote)
        return f"{norm_base}/{norm_quote}"
    return kraken_pair


def kraken_pair_for_rest(normalised_pair: str) -> str:
    """Convert normalised pair (BTC/USD) to Kraken REST pair name (XBTUSD)."""
    return _NORMALISED_TO_REST.get(normalised_pair, normalised_pair.replace("/", ""))


def normalise_asset(kraken_asset: str) -> str:
    """Normalise a Kraken asset name (XXBT → BTC, ZUSD → USD)."""
    return _ASSET_NORMALISED.get(kraken_asset, kraken_asset)


def map_ticker(pair: str, raw: dict[str, object]) -> TickerSchema:
    """Map a Kraken REST ticker response to TickerSchema."""
    # Kraken ticker values are lists: [price, lot_volume, ...]
    return TickerSchema(
        pair=normalise_pair(pair),
        exchange="kraken",
        bid=float(raw["b"][0]),  # type: ignore[index]
        ask=float(raw["a"][0]),  # type: ignore[index]
        last=float(raw["c"][0]),  # type: ignore[index]
        volume_24h=float(raw["v"][1]),  # type: ignore[index]  [1] = last 24h
        change_24h_pct=_calculate_change_pct(
            float(raw["o"]),  # type: ignore[arg-type]
            float(raw["c"][0]),  # type: ignore[index]
        ),
        high_24h=float(raw["h"][1]),  # type: ignore[index]
        low_24h=float(raw["l"][1]),  # type: ignore[index]
        timestamp=datetime.now(UTC),
    )


def map_ohlcv(raw_candles: list[list[object]]) -> list[OHLCVSchema]:
    """Map Kraken OHLC response array to list of OHLCVSchema."""
    # Kraken OHLC: [time, open, high, low, close, vwap, volume, count]
    return [
        OHLCVSchema(
            time=datetime.fromtimestamp(int(candle[0]), tz=UTC),
            open=float(candle[1]),  # type: ignore[arg-type]
            high=float(candle[2]),  # type: ignore[arg-type]
            low=float(candle[3]),  # type: ignore[arg-type]
            close=float(candle[4]),  # type: ignore[arg-type]
            vwap=float(candle[5]),  # type: ignore[arg-type]
            volume=float(candle[6]),  # type: ignore[arg-type]
        )
        for candle in raw_candles
    ]


def map_order_book(pair: str, raw: dict[str, object]) -> OrderBookSchema:
    """Map Kraken order book response to OrderBookSchema."""

    def parse_levels(levels: list[list[str]]) -> list[OrderBookLevel]:
        return [OrderBookLevel(price=float(level[0]), quantity=float(level[1])) for level in levels]

    return OrderBookSchema(
        pair=normalise_pair(pair),
        exchange="kraken",
        bids=parse_levels(raw["bids"]),  # type: ignore[arg-type]
        asks=parse_levels(raw["asks"]),  # type: ignore[arg-type]
        timestamp=datetime.now(UTC),
    )


def map_portfolio(raw_balance: dict[str, str], trading_mode: str) -> PortfolioSchema:
    """Map Kraken balance response to PortfolioSchema."""
    balances = []
    for asset, amount in raw_balance.items():
        free = float(amount)
        if free == 0.0:
            continue
        balances.append(
            BalanceSchema(
                asset=normalise_asset(asset),
                free=free,
                locked=0.0,
                total=free,
            )
        )
    return PortfolioSchema(exchange="kraken", balances=balances, trading_mode=trading_mode)


def map_trading_pairs(raw_pairs: dict[str, dict[str, object]]) -> list[TradingPairSchema]:
    """Map Kraken AssetPairs response to list of TradingPairSchema."""
    pairs = []
    for _kraken_pair, info in raw_pairs.items():
        if info.get("status") != "online":
            continue
        base = normalise_asset(str(info["base"]))
        quote = normalise_asset(str(info["quote"]))
        pairs.append(
            TradingPairSchema(
                symbol=f"{base}/{quote}",
                base=base,
                quote=quote,
                min_order_size=float(info.get("ordermin", 0.0)),  # type: ignore[arg-type]
                price_decimals=int(info.get("pair_decimals", 8)),  # type: ignore[arg-type]
                quantity_decimals=int(info.get("lot_decimals", 8)),  # type: ignore[arg-type]
                exchange="kraken",
            )
        )
    return pairs


def _calculate_change_pct(open_price: float, close_price: float) -> float:
    if open_price == 0:
        return 0.0
    return round((close_price - open_price) / open_price * 100, 4)
