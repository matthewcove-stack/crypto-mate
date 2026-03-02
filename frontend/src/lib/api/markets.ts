/** Market data API calls. */

import { apiFetch } from "./client";
import type { OHLCVCandle, OrderBook, Ticker, TradingPair, Timeframe } from "@/types/market";

export const marketsApi = {
  getPairs: (): Promise<TradingPair[]> =>
    apiFetch<TradingPair[]>("/api/v1/markets/pairs"),

  getTicker: (pair: string): Promise<Ticker> =>
    apiFetch<Ticker>(`/api/v1/markets/ticker/${encodeURIComponent(pair)}`),

  getOHLCV: (pair: string, timeframe: Timeframe, limit = 200): Promise<OHLCVCandle[]> =>
    apiFetch<OHLCVCandle[]>(
      `/api/v1/markets/ohlcv/${encodeURIComponent(pair)}?timeframe=${timeframe}&limit=${limit}`
    ),

  getOrderBook: (pair: string, depth = 25): Promise<OrderBook> =>
    apiFetch<OrderBook>(
      `/api/v1/markets/orderbook/${encodeURIComponent(pair)}?depth=${depth}`
    ),

  getIndicators: (pair: string, timeframe: Timeframe) =>
    apiFetch<Record<string, unknown>>(
      `/api/v1/indicators/${encodeURIComponent(pair)}?timeframe=${timeframe}`
    ),
};
