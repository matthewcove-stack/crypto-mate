"use client";

import { useTradingStore } from "@/lib/stores/trading.store";
import { formatPrice, formatPct, priceChangeClass } from "@/lib/utils/formatters";
import { WsStatusBadge, TradingModeBadge } from "./StatusBadge";

export function Header() {
  const { ticker, selectedPair, wsConnected } = useTradingStore();

  return (
    <header className="h-14 bg-bg-secondary border-b border-border flex items-center px-4 gap-6 shrink-0">
      {/* Logo */}
      <div className="flex items-center gap-2 min-w-[140px]">
        <div className="w-6 h-6 bg-accent-blue rounded flex items-center justify-center text-white text-xs font-bold">
          C
        </div>
        <span className="font-semibold text-text-primary">CryptoMate</span>
      </div>

      {/* Selected pair + live price */}
      <div className="flex items-center gap-4 flex-1">
        <span className="font-mono font-medium text-text-primary text-sm">
          {selectedPair}
        </span>
        {ticker ? (
          <>
            <span className="font-mono font-medium text-text-primary">
              {formatPrice(ticker.last)}
            </span>
            <span className={`font-mono text-sm ${priceChangeClass(ticker.change_24h_pct)}`}>
              {formatPct(ticker.change_24h_pct)}
            </span>
            <span className="text-text-muted text-xs hidden lg:block">
              H: <span className="text-text-secondary">{formatPrice(ticker.high_24h)}</span>
              {" "}L: <span className="text-text-secondary">{formatPrice(ticker.low_24h)}</span>
            </span>
          </>
        ) : (
          <span className="text-text-muted text-sm animate-pulse">Loading…</span>
        )}
      </div>

      {/* Status indicators */}
      <div className="flex items-center gap-3">
        <TradingModeBadge mode="paper" />
        <WsStatusBadge connected={wsConnected} />
      </div>
    </header>
  );
}
