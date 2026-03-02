/** Orders and positions API client. */

import { apiFetch } from "./client";
import type {
  Order,
  OrderListResponse,
  PlaceOrderRequest,
  PositionListResponse,
} from "@/types/trading";

export const ordersApi = {
  place: (request: PlaceOrderRequest): Promise<Order> =>
    apiFetch<Order>("/api/v1/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    }),

  list: (params?: { symbol?: string; status?: string; limit?: number }): Promise<OrderListResponse> => {
    const qs = new URLSearchParams();
    if (params?.symbol) qs.set("symbol", params.symbol);
    if (params?.status) qs.set("status", params.status);
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<OrderListResponse>(`/api/v1/orders${query}`);
  },

  cancel: (orderId: string): Promise<Order> =>
    apiFetch<Order>(`/api/v1/orders/${orderId}`, { method: "DELETE" }),
};

export const positionsApi = {
  list: (params?: { status?: string; symbol?: string }): Promise<PositionListResponse> => {
    const qs = new URLSearchParams();
    if (params?.status !== undefined) qs.set("status", params.status);
    if (params?.symbol) qs.set("symbol", params.symbol);
    const query = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<PositionListResponse>(`/api/v1/positions${query}`);
  },
};

export const tradingApi = {
  killSwitch: (): Promise<{ cancelled_orders: number }> =>
    apiFetch<{ cancelled_orders: number }>("/api/v1/trading/kill-switch", { method: "POST" }),

  status: (): Promise<{ trading_mode: string; is_live: string; exchange: string }> =>
    apiFetch("/api/v1/trading/status"),
};
