import { describe, it, expect } from "vitest";
import {
  formatPrice,
  formatPct,
  formatQty,
  formatVolume,
  priceChangeClass,
} from "@/lib/utils/formatters";

describe("formatPrice", () => {
  it("formats large prices with 2 decimal places", () => {
    expect(formatPrice(45300.5)).toBe("45,300.50");
  });

  it("formats small prices with more decimals", () => {
    expect(formatPrice(0.00045)).toContain("0.000");
  });
});

describe("formatPct", () => {
  it("shows + sign for positive values", () => {
    expect(formatPct(1.25)).toBe("+1.25%");
  });

  it("shows - sign for negative values", () => {
    expect(formatPct(-0.82)).toBe("-0.82%");
  });

  it("shows + for zero", () => {
    expect(formatPct(0)).toBe("+0.00%");
  });
});

describe("formatQty", () => {
  it("trims trailing zeros", () => {
    expect(formatQty(1.5)).toBe("1.5");
  });

  it("handles whole numbers", () => {
    expect(formatQty(100)).toBe("100");
  });
});

describe("priceChangeClass", () => {
  it("returns buy class for positive change", () => {
    expect(priceChangeClass(1.5)).toBe("text-trade-buy");
  });

  it("returns sell class for negative change", () => {
    expect(priceChangeClass(-0.5)).toBe("text-trade-sell");
  });

  it("returns buy class for zero", () => {
    expect(priceChangeClass(0)).toBe("text-trade-buy");
  });
});
