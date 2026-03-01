import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // CryptoMate dark trading terminal palette
        bg: {
          primary: "#0a0b0d",    // Main background
          secondary: "#13151a",  // Card/panel background
          tertiary: "#1a1d24",   // Elevated elements
        },
        border: {
          DEFAULT: "#1e2130",
          light: "#262a38",
        },
        accent: {
          blue: "#3b82f6",
          "blue-hover": "#2563eb",
        },
        trade: {
          buy: "#22c55e",       // Green — buy / profit / up
          "buy-dim": "#16a34a",
          sell: "#ef4444",      // Red — sell / loss / down
          "sell-dim": "#dc2626",
          neutral: "#94a3b8",
        },
        text: {
          primary: "#e2e8f0",
          secondary: "#94a3b8",
          muted: "#64748b",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      animation: {
        "price-up": "priceUp 0.3s ease-out",
        "price-down": "priceDown 0.3s ease-out",
        "pulse-green": "pulseGreen 0.5s ease-out",
        "pulse-red": "pulseRed 0.5s ease-out",
      },
      keyframes: {
        priceUp: { "0%": { color: "#22c55e" }, "100%": { color: "inherit" } },
        priceDown: { "0%": { color: "#ef4444" }, "100%": { color: "inherit" } },
        pulseGreen: { "0%, 100%": { backgroundColor: "transparent" }, "50%": { backgroundColor: "rgba(34,197,94,0.15)" } },
        pulseRed: { "0%, 100%": { backgroundColor: "transparent" }, "50%": { backgroundColor: "rgba(239,68,68,0.15)" } },
      },
    },
  },
  plugins: [],
};

export default config;
