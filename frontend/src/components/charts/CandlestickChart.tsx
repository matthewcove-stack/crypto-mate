"use client";

/**
 * TradingView Lightweight Charts candlestick chart.
 * Initialised in useEffect (client-only — chart DOM manipulation).
 *
 * Receives historical OHLCV as props and subscribes to the Zustand store
 * for live candle updates via WebSocket.
 */

import { useEffect, useRef, useCallback } from "react";
import type { IChartApi, ISeriesApi, CandlestickData, Time } from "lightweight-charts";
import type { OHLCVCandle, Timeframe } from "@/types/market";
import { TIMEFRAME_LABELS } from "@/types/market";
import { useTradingStore } from "@/lib/stores/trading.store";

interface CandlestickChartProps {
  candles: OHLCVCandle[];
  pair: string;
  timeframe: Timeframe;
  onTimeframeChange: (tf: Timeframe) => void;
  isLoading?: boolean;
}

const TIMEFRAMES: Timeframe[] = [1, 5, 15, 30, 60, 240, 1440];

function toChartCandle(c: OHLCVCandle): CandlestickData {
  return {
    time: (new Date(c.time).getTime() / 1000) as Time,
    open: c.open,
    high: c.high,
    low: c.low,
    close: c.close,
  };
}

export function CandlestickChart({
  candles,
  pair,
  timeframe,
  onTimeframeChange,
  isLoading = false,
}: CandlestickChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const { ticker } = useTradingStore();

  // Initialise chart once on mount
  useEffect(() => {
    if (!containerRef.current) return;

    let chart: IChartApi;
    let series: ISeriesApi<"Candlestick">;

    // Dynamic import keeps the module out of the SSR bundle
    import("lightweight-charts").then(({ createChart, ColorType }) => {
      if (!containerRef.current) return;

      chart = createChart(containerRef.current, {
        layout: {
          background: { type: ColorType.Solid, color: "#13151a" },
          textColor: "#94a3b8",
        },
        grid: {
          vertLines: { color: "#1e2130" },
          horzLines: { color: "#1e2130" },
        },
        crosshair: {
          vertLine: { color: "#3b82f6", labelBackgroundColor: "#1e2130" },
          horzLine: { color: "#3b82f6", labelBackgroundColor: "#1e2130" },
        },
        rightPriceScale: { borderColor: "#1e2130" },
        timeScale: { borderColor: "#1e2130", timeVisible: true },
        width: containerRef.current.clientWidth,
        height: containerRef.current.clientHeight,
      });

      series = chart.addCandlestickSeries({
        upColor: "#22c55e",
        downColor: "#ef4444",
        borderUpColor: "#22c55e",
        borderDownColor: "#ef4444",
        wickUpColor: "#22c55e",
        wickDownColor: "#ef4444",
      });

      chartRef.current = chart;
      seriesRef.current = series;

      // Responsive resize
      const ro = new ResizeObserver(() => {
        if (containerRef.current) {
          chart.applyOptions({ width: containerRef.current.clientWidth });
        }
      });
      ro.observe(containerRef.current);

      return () => ro.disconnect();
    });

    return () => {
      chart?.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []); // Only once on mount

  // Update chart data when candles change
  useEffect(() => {
    if (!seriesRef.current || candles.length === 0) return;
    const data = candles.map(toChartCandle).sort((a, b) => (a.time as number) - (b.time as number));
    seriesRef.current.setData(data);
    chartRef.current?.timeScale().scrollToRealTime();
  }, [candles]);

  // Push live tick updates from WebSocket (last candle update)
  useEffect(() => {
    if (!seriesRef.current || !ticker || candles.length === 0) return;
    const last = candles[candles.length - 1];
    if (!last) return;

    // Update the close of the last candle with the live price
    seriesRef.current.update({
      time: (new Date(last.time).getTime() / 1000) as Time,
      open: last.open,
      high: Math.max(last.high, ticker.last),
      low: Math.min(last.low, ticker.last),
      close: ticker.last,
    });
  }, [ticker?.last, candles]);

  return (
    <div className="flex flex-col h-full">
      {/* Timeframe selector */}
      <div className="flex items-center gap-1 px-3 py-2 border-b border-border">
        {TIMEFRAMES.map((tf) => (
          <button
            key={tf}
            onClick={() => onTimeframeChange(tf)}
            className={`px-2 py-1 text-xs rounded font-mono transition-colors ${
              tf === timeframe
                ? "bg-accent-blue/20 text-accent-blue"
                : "text-text-muted hover:text-text-secondary hover:bg-bg-tertiary"
            }`}
          >
            {TIMEFRAME_LABELS[tf]}
          </button>
        ))}
        <span className="ml-auto text-xs text-text-muted font-mono">{pair}</span>
      </div>

      {/* Chart area */}
      <div className="relative flex-1 min-h-0">
        {isLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-bg-secondary/80 z-10">
            <div className="w-6 h-6 border-2 border-accent-blue border-t-transparent rounded-full animate-spin" />
          </div>
        )}
        <div ref={containerRef} className="w-full h-full" />
      </div>
    </div>
  );
}
