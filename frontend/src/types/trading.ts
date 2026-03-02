/** Order and Position types — mirrors backend trading schemas. */

export type OrderSide = "buy" | "sell";
export type OrderType = "market" | "limit" | "stop-limit";
export type OrderStatus = "pending" | "open" | "filled" | "partially_filled" | "cancelled" | "rejected";

export interface Order {
  id: string;
  exchange: string;
  symbol: string;
  side: OrderSide;
  order_type: OrderType;
  status: OrderStatus;
  trading_mode: "paper" | "live";
  quantity: string;
  price: string | null;
  stop_price: string | null;
  filled_quantity: string;
  average_fill_price: string | null;
  fee: string;
  exchange_order_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrderListResponse {
  orders: Order[];
  total: number;
}

export interface PlaceOrderRequest {
  symbol: string;
  side: OrderSide;
  type: OrderType;
  quantity: string;
  price?: string;
  stop_price?: string;
}

export type PositionSide = "long" | "short";
export type PositionStatus = "open" | "closed";

export interface Position {
  id: string;
  exchange: string;
  symbol: string;
  side: PositionSide;
  status: PositionStatus;
  trading_mode: "paper" | "live";
  quantity: string;
  entry_price: string;
  current_price: string;
  exit_price: string | null;
  unrealized_pnl: string;
  realized_pnl: string;
  fees_paid: string;
  pnl_pct: string;
  opened_at: string;
  closed_at: string | null;
  updated_at: string;
}

export interface PositionListResponse {
  positions: Position[];
  total_unrealized_pnl: string;
  total_realized_pnl: string;
}
