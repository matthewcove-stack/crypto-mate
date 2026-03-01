"use client";

import { useMemo } from "react";
import { useTradingStore } from "@/lib/stores/trading.store";
import { formatPrice, formatQty } from "@/lib/utils/formatters";
import type { OrderBookLevel } from "@/types/market";

const MAX_LEVELS = 15;

interface BookRowProps {
  level: OrderBookLevel;
  side: "bid" | "ask";
  maxQuantity: number;
}

function BookRow({ level, side, maxQuantity }: BookRowProps) {
  const depthPct = maxQuantity > 0 ? (level.quantity / maxQuantity) * 100 : 0;
  const isBid = side === "bid";

  return (
    <div className="relative flex items-center justify-between px-3 py-[2px] text-xs font-mono hover:bg-bg-tertiary">
      {/* Depth visualisation bar */}
      <div
        className={`absolute inset-y-0 ${isBid ? "right-0" : "left-0"} ${
          isBid ? "depth-bar-buy" : "depth-bar-sell"
        }`}
        style={{ width: `${depthPct}%` }}
      />
      <span className={isBid ? "text-trade-buy" : "text-trade-sell"}>
        {formatPrice(level.price)}
      </span>
      <span className="text-text-secondary">{formatQty(level.quantity, 4)}</span>
    </div>
  );
}

export function OrderBook() {
  const { orderBook } = useTradingStore();

  const { asks, bids, spread, spreadPct } = useMemo(() => {
    if (!orderBook) return { asks: [], bids: [], spread: 0, spreadPct: 0 };

    const asks = [...orderBook.asks]
      .sort((a, b) => a.price - b.price)
      .slice(0, MAX_LEVELS);
    const bids = [...orderBook.bids]
      .sort((a, b) => b.price - a.price)
      .slice(0, MAX_LEVELS);

    const bestAsk = asks[0]?.price ?? 0;
    const bestBid = bids[0]?.price ?? 0;
    const spread = bestAsk - bestBid;
    const spreadPct = bestBid > 0 ? (spread / bestBid) * 100 : 0;

    return { asks, bids, spread, spreadPct };
  }, [orderBook]);

  const maxAskQty = Math.max(...asks.map((a) => a.quantity), 0);
  const maxBidQty = Math.max(...bids.map((b) => b.quantity), 0);

  return (
    <div className="panel flex flex-col h-full">
      <div className="panel-header">
        <span>Order Book</span>
        {orderBook && (
          <span className="text-text-muted text-xs normal-case">
            Spread: <span className="font-mono">{spread.toFixed(2)}</span>
            {" "}({spreadPct.toFixed(3)}%)
          </span>
        )}
      </div>

      {/* Column headers */}
      <div className="flex justify-between px-3 py-1 text-xs text-text-muted border-b border-border">
        <span>Price (USD)</span>
        <span>Size</span>
      </div>

      {/* Asks (sell) — shown top to bottom, lowest ask at bottom */}
      <div className="flex-1 overflow-hidden flex flex-col-reverse min-h-0">
        {asks.map((level) => (
          <BookRow key={`ask-${level.price}`} level={level} side="ask" maxQuantity={maxAskQty} />
        ))}
      </div>

      {/* Spread indicator */}
      <div className="flex items-center justify-center py-1 bg-bg-tertiary border-y border-border">
        <span className="text-xs font-mono text-text-muted">
          {bids[0] ? formatPrice(bids[0].price) : "—"}
        </span>
      </div>

      {/* Bids (buy) */}
      <div className="flex-1 overflow-hidden min-h-0">
        {bids.map((level) => (
          <BookRow key={`bid-${level.price}`} level={level} side="bid" maxQuantity={maxBidQty} />
        ))}
      </div>
    </div>
  );
}
