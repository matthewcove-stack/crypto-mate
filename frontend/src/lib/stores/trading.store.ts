"use client";

/** Global trading state — Zustand store. */

import { create } from "zustand";
import { devtools } from "zustand/middleware";
import type { Ticker, OrderBook, Timeframe, WsMarketMessage } from "@/types/market";

interface TradingState {
  // Selection
  selectedPair: string;
  selectedTimeframe: Timeframe;
  selectedSide: "buy" | "sell";

  // Live data (updated via WebSocket)
  ticker: Ticker | null;
  orderBook: OrderBook | null;
  wsConnected: boolean;

  // Actions
  setSelectedPair: (pair: string) => void;
  setSelectedTimeframe: (tf: Timeframe) => void;
  setSelectedSide: (side: "buy" | "sell") => void;
  updateFromWsMessage: (msg: WsMarketMessage) => void;
  setWsConnected: (connected: boolean) => void;
}

export const useTradingStore = create<TradingState>()(
  devtools(
    (set) => ({
      selectedPair: "BTC/USD",
      selectedTimeframe: 60,
      selectedSide: "buy",
      ticker: null,
      orderBook: null,
      wsConnected: false,

      setSelectedPair: (pair) => set({ selectedPair: pair, ticker: null, orderBook: null }),
      setSelectedTimeframe: (tf) => set({ selectedTimeframe: tf }),
      setSelectedSide: (side) => set({ selectedSide: side }),
      setWsConnected: (connected) => set({ wsConnected: connected }),

      updateFromWsMessage: (msg) => {
        if (msg.type === "ticker") {
          set({
            ticker: {
              pair: msg.symbol,
              exchange: "kraken",
              bid: msg.bid,
              ask: msg.ask,
              last: msg.last,
              volume_24h: msg.volume_24h,
              change_24h_pct: msg.change_24h_pct,
              high_24h: msg.high_24h,
              low_24h: msg.low_24h,
              timestamp: msg.timestamp,
            },
          });
        } else if (msg.type === "orderbook") {
          set({
            orderBook: {
              pair: msg.symbol,
              exchange: "kraken",
              bids: msg.bids.map(([price, quantity]) => ({ price, quantity })),
              asks: msg.asks.map(([price, quantity]) => ({ price, quantity })),
              timestamp: msg.timestamp,
            },
          });
        }
      },
    }),
    { name: "trading-store" }
  )
);
