"use client";

/**
 * Trading Terminal — the main trading interface.
 *
 * Layout:
 *  ┌─ Header (live price, pair selector) ──────────────────────┐
 *  ├── Sidebar │  Chart (TradingView)  │  Order Book │ Trade   │
 *  │           │                       │             │ Panel   │
 *  └───────────┴───────────────────────┴─────────────┴─────────┘
 */

import { use, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Header } from "@/components/common/Header";
import { Sidebar } from "@/components/common/Sidebar";
import { CandlestickChart } from "@/components/charts/CandlestickChart";
import { OrderBook } from "@/components/trading/OrderBook";
import { TradePanel } from "@/components/trading/TradePanel";
import { PairSelector } from "@/components/trading/PairSelector";
import { PositionsPanel } from "@/components/trading/PositionsPanel";
import { OrderHistory } from "@/components/trading/OrderHistory";
import { useTradingStore } from "@/lib/stores/trading.store";
import { useMarketWebSocket } from "@/lib/hooks/useWebSocket";
import { marketsApi } from "@/lib/api/markets";
import type { Timeframe } from "@/types/market";

interface Props {
  params: Promise<{ pair: string }>;
}

export default function TradePage({ params }: Props) {
  const { pair: encodedPair } = use(params);
  const pair = decodeURIComponent(encodedPair);

  const { setSelectedPair, selectedTimeframe, setSelectedTimeframe } = useTradingStore();
  const [timeframe, setTimeframe] = useState<Timeframe>(selectedTimeframe);

  // Sync pair to global store on mount / change
  useEffect(() => {
    setSelectedPair(pair);
  }, [pair, setSelectedPair]);

  // Connect WebSocket for live data
  useMarketWebSocket(pair);

  // Fetch historical OHLCV via React Query
  const { data: candles = [], isFetching } = useQuery({
    queryKey: ["ohlcv", pair, timeframe],
    queryFn: () => marketsApi.getOHLCV(pair, timeframe, 200),
    refetchInterval: 60_000, // Fallback REST poll every 60s
    staleTime: 30_000,
  });

  const handleTimeframeChange = (tf: Timeframe) => {
    setTimeframe(tf);
    setSelectedTimeframe(tf);
  };

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-bg-primary">
      {/* ── Top header bar ── */}
      <div className="flex items-center gap-3 px-4 h-14 bg-bg-secondary border-b border-border shrink-0">
        <PairSelector currentPair={pair} />
        <div className="flex-1">
          <Header />
        </div>
      </div>

      {/* ── Main content ── */}
      <div className="flex flex-1 min-h-0 overflow-hidden">
        {/* Sidebar */}
        <Sidebar />

        {/* Centre: Chart (top) + Positions/Orders (bottom) */}
        <div className="flex-1 min-w-0 flex flex-col bg-bg-secondary border-r border-border">
          {/* Chart — takes 65% of vertical space */}
          <div className="flex-[13] min-h-0">
            <CandlestickChart
              candles={candles}
              pair={pair}
              timeframe={timeframe}
              onTimeframeChange={handleTimeframeChange}
              isLoading={isFetching && candles.length === 0}
            />
          </div>
          {/* Bottom panels: Positions + Orders — 35% */}
          <div className="flex-[7] min-h-0 flex border-t border-border">
            <div className="flex-1 min-w-0 border-r border-border">
              <PositionsPanel />
            </div>
            <div className="flex-1 min-w-0">
              <OrderHistory />
            </div>
          </div>
        </div>

        {/* Right panel: Order Book + Trade Form */}
        <div className="w-72 shrink-0 flex flex-col gap-0 border-l border-border bg-bg-secondary">
          {/* Order Book — takes 60% */}
          <div className="flex-[3] min-h-0 border-b border-border">
            <OrderBook />
          </div>
          {/* Trade Panel — takes 40% */}
          <div className="flex-[2] min-h-0 overflow-y-auto">
            <TradePanel />
          </div>
        </div>
      </div>
    </div>
  );
}
