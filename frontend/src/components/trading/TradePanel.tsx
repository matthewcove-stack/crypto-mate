"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTradingStore } from "@/lib/stores/trading.store";
import { formatPrice } from "@/lib/utils/formatters";
import { ordersApi } from "@/lib/api/orders";

type OrderType = "market" | "limit" | "stop-limit";

export function TradePanel() {
  const queryClient = useQueryClient();
  const { selectedSide, setSelectedSide, selectedPair, ticker } = useTradingStore();
  const [orderType, setOrderType] = useState<OrderType>("limit");
  const [price, setPrice] = useState("");
  const [stopPrice, setStopPrice] = useState("");
  const [quantity, setQuantity] = useState("");
  const [error, setError] = useState<string | null>(null);

  const currentPrice = ticker?.last;
  const isBuy = selectedSide === "buy";

  const mutation = useMutation({
    mutationFn: ordersApi.place,
    onSuccess: () => {
      setQuantity("");
      setPrice("");
      setStopPrice("");
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["orders"] });
      void queryClient.invalidateQueries({ queryKey: ["positions"] });
    },
    onError: (err: Error) => {
      setError(err.message);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const symbol = selectedPair ?? "BTC/USD";
    mutation.mutate({
      symbol,
      side: selectedSide,
      type: orderType,
      quantity,
      ...(orderType !== "market" && price ? { price } : {}),
      ...(orderType === "stop-limit" && stopPrice ? { stop_price: stopPrice } : {}),
    });
  };

  return (
    <div className="panel flex flex-col h-full">
      <div className="panel-header">Place Order</div>

      <div className="p-3 flex flex-col gap-3">
        {/* Buy / Sell toggle */}
        <div className="flex rounded-lg overflow-hidden border border-border">
          <button
            onClick={() => setSelectedSide("buy")}
            className={`flex-1 py-2 text-sm font-medium transition-colors ${
              isBuy
                ? "bg-trade-buy text-white"
                : "bg-bg-tertiary text-text-muted hover:text-text-secondary"
            }`}
          >
            Buy
          </button>
          <button
            onClick={() => setSelectedSide("sell")}
            className={`flex-1 py-2 text-sm font-medium transition-colors ${
              !isBuy
                ? "bg-trade-sell text-white"
                : "bg-bg-tertiary text-text-muted hover:text-text-secondary"
            }`}
          >
            Sell
          </button>
        </div>

        {/* Order type */}
        <div className="flex gap-1">
          {(["market", "limit", "stop-limit"] as OrderType[]).map((t) => (
            <button
              key={t}
              onClick={() => setOrderType(t)}
              className={`flex-1 py-1 text-xs rounded capitalize transition-colors ${
                orderType === t
                  ? "bg-bg-tertiary text-text-primary border border-border-light"
                  : "text-text-muted hover:text-text-secondary"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-2">
          {/* Price input (hidden for market orders) */}
          {orderType !== "market" && (
            <div className="flex flex-col gap-1">
              <label className="text-xs text-text-muted">Price (USD)</label>
              <div className="flex items-center gap-2 px-3 py-2 bg-bg-tertiary rounded border border-border focus-within:border-accent-blue">
                <input
                  type="number"
                  step="any"
                  required
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                  placeholder={currentPrice ? formatPrice(currentPrice) : "0.00"}
                  className="flex-1 bg-transparent text-sm font-mono text-text-primary outline-none"
                />
                <span className="text-xs text-text-muted">USD</span>
              </div>
            </div>
          )}

          {/* Stop price (stop-limit only) */}
          {orderType === "stop-limit" && (
            <div className="flex flex-col gap-1">
              <label className="text-xs text-text-muted">Stop Price (USD)</label>
              <div className="flex items-center gap-2 px-3 py-2 bg-bg-tertiary rounded border border-border focus-within:border-accent-blue">
                <input
                  type="number"
                  step="any"
                  required
                  value={stopPrice}
                  onChange={(e) => setStopPrice(e.target.value)}
                  placeholder="Stop trigger price"
                  className="flex-1 bg-transparent text-sm font-mono text-text-primary outline-none"
                />
                <span className="text-xs text-text-muted">USD</span>
              </div>
            </div>
          )}

          {/* Quantity input */}
          <div className="flex flex-col gap-1">
            <label className="text-xs text-text-muted">Amount</label>
            <div className="flex items-center gap-2 px-3 py-2 bg-bg-tertiary rounded border border-border focus-within:border-accent-blue">
              <input
                type="number"
                step="any"
                required
                min="0"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                placeholder="0.001"
                className="flex-1 bg-transparent text-sm font-mono text-text-primary outline-none"
              />
              <span className="text-xs text-text-muted">
                {(selectedPair ?? "BTC/USD").split("/")[0]}
              </span>
            </div>
          </div>

          {/* Order total */}
          {quantity && (price || orderType === "market") && (
            <div className="flex justify-between text-xs text-text-muted px-1">
              <span>Total</span>
              <span className="font-mono text-text-secondary">
                {orderType === "market" && currentPrice
                  ? `≈ $${(parseFloat(quantity) * currentPrice).toFixed(2)}`
                  : price
                  ? `$${(parseFloat(quantity) * parseFloat(price)).toFixed(2)}`
                  : "—"}
              </span>
            </div>
          )}

          {/* Error display */}
          {error && (
            <p className="text-xs text-trade-sell px-1 break-words">{error}</p>
          )}

          <button
            type="submit"
            disabled={mutation.isPending}
            className={`w-full py-2.5 rounded-lg text-sm font-medium transition-colors mt-1 disabled:opacity-50 disabled:cursor-not-allowed ${
              isBuy
                ? "bg-trade-buy hover:bg-trade-buy-dim text-white"
                : "bg-trade-sell hover:bg-trade-sell-dim text-white"
            }`}
          >
            {mutation.isPending
              ? "Placing..."
              : `${isBuy ? "Buy" : "Sell"} ${
                  orderType === "market" ? "at Market" : orderType === "limit" ? "Limit" : "Stop-Limit"
                }`}
          </button>
        </form>

        {/* Paper mode notice */}
        <p className="text-xs text-text-muted text-center">
          Paper trading — no real orders placed
        </p>
      </div>
    </div>
  );
}
