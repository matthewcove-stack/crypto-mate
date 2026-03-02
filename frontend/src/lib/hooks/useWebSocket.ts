"use client";

/** WebSocket hook for real-time market data from /ws/market/{pair}. */

import { useEffect, useRef, useCallback } from "react";
import { useTradingStore } from "@/lib/stores/trading.store";
import type { WsMarketMessage } from "@/types/market";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
const MAX_RECONNECT_ATTEMPTS = 10;
const RECONNECT_BASE_DELAY_MS = 1000;

export function useMarketWebSocket(pair: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttempts = useRef(0);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const { updateFromWsMessage, setWsConnected } = useTradingStore();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const encodedPair = encodeURIComponent(pair);
    const url = `${WS_BASE}/ws/market/${encodedPair}`;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      reconnectAttempts.current = 0;
      setWsConnected(true);
    };

    ws.onmessage = (event: MessageEvent<string>) => {
      try {
        const msg = JSON.parse(event.data) as WsMarketMessage;
        updateFromWsMessage(msg);
      } catch {
        // Ignore malformed messages
      }
    };

    ws.onclose = () => {
      setWsConnected(false);
      if (reconnectAttempts.current < MAX_RECONNECT_ATTEMPTS) {
        const delay =
          RECONNECT_BASE_DELAY_MS * Math.pow(2, reconnectAttempts.current);
        reconnectAttempts.current++;
        reconnectTimer.current = setTimeout(connect, Math.min(delay, 30_000));
      }
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [pair, updateFromWsMessage, setWsConnected]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
      setWsConnected(false);
    };
  }, [connect, setWsConnected]);
}
