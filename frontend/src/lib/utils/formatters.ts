/** Price and number formatting utilities for the trading UI. */

const USD_FMT = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const COMPACT_FMT = new Intl.NumberFormat("en-US", {
  notation: "compact",
  maximumFractionDigits: 2,
});

/** Format a price with appropriate decimal places based on magnitude. */
export function formatPrice(price: number, decimals?: number): string {
  const d = decimals ?? (price >= 1000 ? 2 : price >= 1 ? 4 : 6);
  return price.toLocaleString("en-US", {
    minimumFractionDigits: d,
    maximumFractionDigits: d,
  });
}

/** Format as USD currency: $45,300.00 */
export function formatUSD(value: number): string {
  return USD_FMT.format(value);
}

/** Format a percentage change with sign: +1.25% or -0.82% */
export function formatPct(value: number): string {
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(2)}%`;
}

/** Format a large volume: 12.5K, 1.2M, etc. */
export function formatVolume(value: number): string {
  return COMPACT_FMT.format(value);
}

/** Format quantity with up to 8 decimal places, trimming trailing zeros. */
export function formatQty(value: number, decimals = 8): string {
  return value.toFixed(decimals).replace(/\.?0+$/, "");
}

/** Returns "buy" class colour if positive, "sell" if negative. */
export function priceChangeClass(change: number): string {
  return change >= 0 ? "text-trade-buy" : "text-trade-sell";
}
