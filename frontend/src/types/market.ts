/** Trading pair market data types — mirrors backend schemas. */

export interface Ticker {
  pair: string;
  exchange: string;
  bid: number;
  ask: number;
  last: number;
  volume_24h: number;
  change_24h_pct: number;
  high_24h: number;
  low_24h: number;
  timestamp: string;
}

export interface OHLCVCandle {
  time: string;      // ISO 8601
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  vwap: number | null;
}

export interface OrderBookLevel {
  price: number;
  quantity: number;
}

export interface OrderBook {
  pair: string;
  exchange: string;
  bids: OrderBookLevel[];
  asks: OrderBookLevel[];
  timestamp: string;
}

export interface TradingPair {
  symbol: string;
  base: string;
  quote: string;
  min_order_size: number;
  price_decimals: number;
  quantity_decimals: number;
  exchange: string;
}

export type Timeframe = 1 | 5 | 15 | 30 | 60 | 240 | 1440;

export const TIMEFRAME_LABELS: Record<Timeframe, string> = {
  1: "1m",
  5: "5m",
  15: "15m",
  30: "30m",
  60: "1h",
  240: "4h",
  1440: "1d",
};

// WebSocket message types from backend /ws/market/{pair}
export type WsMarketMessage =
  | { type: "ticker"; symbol: string; bid: number; ask: number; last: number; volume_24h: number; change_24h_pct: number; high_24h: number; low_24h: number; timestamp: string }
  | { type: "ohlcv"; symbol: string; interval: number; time: string; open: number; high: number; low: number; close: number; volume: number; vwap: number | null; timestamp: string }
  | { type: "orderbook"; symbol: string; bids: [number, number][]; asks: [number, number][]; timestamp: string };
