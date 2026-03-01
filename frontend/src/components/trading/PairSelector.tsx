"use client";

import { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, ChevronDown, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { marketsApi } from "@/lib/api/markets";
import type { TradingPair } from "@/types/market";

interface PairSelectorProps {
  currentPair: string;
}

export function PairSelector({ currentPair }: PairSelectorProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const router = useRouter();

  const { data: pairs = [] } = useQuery({
    queryKey: ["trading-pairs"],
    queryFn: marketsApi.getPairs,
    staleTime: 5 * 60_000, // 5 min
  });

  const filtered = useMemo(() => {
    const q = query.toLowerCase();
    return pairs
      .filter((p) => p.symbol.toLowerCase().includes(q) || p.base.toLowerCase().includes(q))
      .slice(0, 20);
  }, [pairs, query]);

  const select = (pair: TradingPair) => {
    setOpen(false);
    setQuery("");
    router.push(`/trade/${encodeURIComponent(pair.symbol)}`);
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary rounded-lg border border-border hover:border-border-light transition-colors"
      >
        <span className="font-mono text-sm text-text-primary font-medium">{currentPair}</span>
        <ChevronDown size={14} className="text-text-muted" />
      </button>

      {open && (
        <>
          {/* Backdrop */}
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          {/* Dropdown */}
          <div className="absolute top-full mt-1 left-0 z-50 w-64 bg-bg-secondary border border-border rounded-lg shadow-xl">
            <div className="flex items-center gap-2 px-3 py-2 border-b border-border">
              <Search size={14} className="text-text-muted" />
              <input
                autoFocus
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search pairs…"
                className="flex-1 bg-transparent text-sm text-text-primary placeholder:text-text-muted outline-none"
              />
              {query && (
                <button onClick={() => setQuery("")}>
                  <X size={12} className="text-text-muted hover:text-text-secondary" />
                </button>
              )}
            </div>
            <div className="max-h-64 overflow-y-auto">
              {filtered.length === 0 ? (
                <div className="px-3 py-4 text-center text-sm text-text-muted">
                  No pairs found
                </div>
              ) : (
                filtered.map((pair) => (
                  <button
                    key={pair.symbol}
                    onClick={() => select(pair)}
                    className={`w-full flex items-center justify-between px-3 py-2 text-sm hover:bg-bg-tertiary transition-colors ${
                      pair.symbol === currentPair ? "text-accent-blue" : "text-text-primary"
                    }`}
                  >
                    <span className="font-mono">{pair.symbol}</span>
                    <span className="text-xs text-text-muted">{pair.exchange}</span>
                  </button>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
