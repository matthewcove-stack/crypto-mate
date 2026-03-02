"use client";

import { useQuery } from "@tanstack/react-query";
import { positionsApi } from "@/lib/api/orders";
import { formatPrice } from "@/lib/utils/formatters";
import type { Position } from "@/types/trading";

function PositionRow({ pos }: { pos: Position }) {
  const pnlNum = parseFloat(pos.unrealized_pnl);
  const pnlClass = pnlNum >= 0 ? "text-trade-buy" : "text-trade-sell";

  return (
    <tr className="border-b border-border hover:bg-bg-tertiary transition-colors">
      <td className="px-3 py-2 text-xs font-mono text-text-primary">{pos.symbol}</td>
      <td className="px-3 py-2">
        <span
          className={`text-xs font-medium px-1.5 py-0.5 rounded ${
            pos.side === "long" ? "bg-trade-buy/20 text-trade-buy" : "bg-trade-sell/20 text-trade-sell"
          }`}
        >
          {pos.side.toUpperCase()}
        </span>
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-secondary text-right">
        {parseFloat(pos.quantity).toFixed(6)}
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-secondary text-right">
        {formatPrice(parseFloat(pos.entry_price))}
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-secondary text-right">
        {formatPrice(parseFloat(pos.current_price))}
      </td>
      <td className={`px-3 py-2 text-xs font-mono text-right ${pnlClass}`}>
        {pnlNum >= 0 ? "+" : ""}${Math.abs(pnlNum).toFixed(2)}
        <span className="text-text-muted ml-1">({pos.pnl_pct}%)</span>
      </td>
    </tr>
  );
}

export function PositionsPanel() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["positions", "open"],
    queryFn: () => positionsApi.list({ status: "open" }),
    refetchInterval: 5_000,
    staleTime: 2_000,
  });

  const positions = data?.positions ?? [];
  const totalUnrealized = parseFloat(data?.total_unrealized_pnl ?? "0");
  const totalPnlClass = totalUnrealized >= 0 ? "text-trade-buy" : "text-trade-sell";

  return (
    <div className="panel flex flex-col h-full">
      <div className="panel-header flex items-center justify-between">
        <span>Open Positions</span>
        {positions.length > 0 && (
          <span className={`text-xs font-mono ${totalPnlClass}`}>
            Total P&L:{" "}
            {totalUnrealized >= 0 ? "+" : ""}${Math.abs(totalUnrealized).toFixed(2)}
          </span>
        )}
      </div>

      <div className="flex-1 overflow-auto">
        {isLoading ? (
          <div className="flex items-center justify-center h-full text-text-muted text-sm">
            Loading...
          </div>
        ) : error ? (
          <div className="flex items-center justify-center h-full text-trade-sell text-xs px-4 text-center">
            Failed to load positions
          </div>
        ) : positions.length === 0 ? (
          <div className="flex items-center justify-center h-full text-text-muted text-sm">
            No open positions
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border">
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Symbol</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Side</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">Qty</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">Entry</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">Mark</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">P&L</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((pos) => (
                <PositionRow key={pos.id} pos={pos} />
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
