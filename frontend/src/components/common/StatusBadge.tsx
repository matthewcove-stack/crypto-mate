/** Connection and trading mode status indicators. */

interface StatusBadgeProps {
  connected: boolean;
}

export function WsStatusBadge({ connected }: StatusBadgeProps) {
  return (
    <div className="flex items-center gap-1.5">
      <div
        className={`w-1.5 h-1.5 rounded-full ${
          connected ? "bg-trade-buy animate-pulse" : "bg-trade-sell"
        }`}
      />
      <span className="text-xs text-text-muted">
        {connected ? "Live" : "Offline"}
      </span>
    </div>
  );
}

interface TradingModeBadgeProps {
  mode: "paper" | "live";
}

export function TradingModeBadge({ mode }: TradingModeBadgeProps) {
  return (
    <span
      className={`px-2 py-0.5 rounded text-xs font-medium font-mono uppercase tracking-wider ${
        mode === "live"
          ? "bg-trade-sell/20 text-trade-sell border border-trade-sell/30"
          : "bg-accent-blue/20 text-accent-blue border border-accent-blue/30"
      }`}
    >
      {mode === "live" ? "⚠ LIVE" : "PAPER"}
    </span>
  );
}
