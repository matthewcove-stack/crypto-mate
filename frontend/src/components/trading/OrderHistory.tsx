"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ordersApi } from "@/lib/api/orders";
import { formatPrice } from "@/lib/utils/formatters";
import type { Order, OrderStatus } from "@/types/trading";

const STATUS_COLORS: Record<OrderStatus, string> = {
  pending: "text-yellow-400",
  open: "text-accent-blue",
  filled: "text-trade-buy",
  partially_filled: "text-yellow-400",
  cancelled: "text-text-muted",
  rejected: "text-trade-sell",
};

function OrderRow({
  order,
  onCancel,
}: {
  order: Order;
  onCancel: (id: string) => void;
}) {
  const canCancel = order.status === "pending" || order.status === "open";
  const fillPrice = order.average_fill_price
    ? formatPrice(parseFloat(order.average_fill_price))
    : order.price
    ? formatPrice(parseFloat(order.price))
    : "—";

  return (
    <tr className="border-b border-border hover:bg-bg-tertiary transition-colors">
      <td className="px-3 py-2 text-xs font-mono text-text-primary">{order.symbol}</td>
      <td className="px-3 py-2">
        <span
          className={`text-xs font-medium ${
            order.side === "buy" ? "text-trade-buy" : "text-trade-sell"
          }`}
        >
          {order.side.toUpperCase()}
        </span>
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-muted capitalize">
        {order.order_type}
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-secondary text-right">
        {parseFloat(order.quantity).toFixed(6)}
      </td>
      <td className="px-3 py-2 text-xs font-mono text-text-secondary text-right">
        {fillPrice}
      </td>
      <td className={`px-3 py-2 text-xs font-medium capitalize ${STATUS_COLORS[order.status]}`}>
        {order.status.replace("_", " ")}
      </td>
      <td className="px-3 py-2 text-right">
        {canCancel && (
          <button
            onClick={() => onCancel(order.id)}
            className="text-xs text-text-muted hover:text-trade-sell transition-colors px-2 py-0.5 rounded border border-border hover:border-trade-sell"
          >
            Cancel
          </button>
        )}
      </td>
    </tr>
  );
}

export function OrderHistory() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<"all" | "open" | "filled" | "cancelled">("all");

  const { data, isLoading } = useQuery({
    queryKey: ["orders", filter],
    queryFn: () =>
      ordersApi.list({ status: filter === "all" ? undefined : filter, limit: 50 }),
    refetchInterval: 5_000,
    staleTime: 2_000,
  });

  const cancelMutation = useMutation({
    mutationFn: ordersApi.cancel,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["orders"] });
      void queryClient.invalidateQueries({ queryKey: ["positions"] });
    },
  });

  const orders = data?.orders ?? [];

  return (
    <div className="panel flex flex-col h-full">
      <div className="panel-header flex items-center justify-between">
        <span>Order History</span>
        <div className="flex gap-1">
          {(["all", "open", "filled", "cancelled"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`text-xs px-2 py-0.5 rounded capitalize transition-colors ${
                filter === f
                  ? "bg-bg-tertiary text-text-primary border border-border-light"
                  : "text-text-muted hover:text-text-secondary"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-auto">
        {isLoading ? (
          <div className="flex items-center justify-center h-full text-text-muted text-sm">
            Loading...
          </div>
        ) : orders.length === 0 ? (
          <div className="flex items-center justify-center h-full text-text-muted text-sm">
            No orders
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border">
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Symbol</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Side</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Type</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">Qty</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right">Price</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium">Status</th>
                <th className="px-3 py-2 text-xs text-text-muted font-medium text-right"></th>
              </tr>
            </thead>
            <tbody>
              {orders.map((order) => (
                <OrderRow
                  key={order.id}
                  order={order}
                  onCancel={(id) => cancelMutation.mutate(id)}
                />
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
