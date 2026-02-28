# CryptoMate — System Architecture

## Overview

CryptoMate is a full-stack, AI-enabled crypto trading platform built for reliability, extensibility, and professional-grade UX. It processes real-time market data, applies configurable trading strategies (including AI-driven strategies), and executes orders across exchanges.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Browser / UI                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Next.js 15 App (React 19, TypeScript, Tailwind CSS)     │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │ Dashboard│ │  Charts  │ │ Trading  │ │Strategies│  │   │
│  │  │ Portfolio│ │(TV Light)│ │  Panel   │ │  Config  │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  │              Zustand + React Query                       │   │
│  └────────────────────┬───────────────────────┬────────────┘   │
└───────────────────────┼───────────────────────┼────────────────┘
                   REST/HTTP               WebSocket
                        │                       │
┌───────────────────────▼───────────────────────▼────────────────┐
│                   FastAPI Backend (Python 3.12)                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  API Layer (v1/endpoints)                                 │  │
│  │  /markets  /orders  /positions  /strategies  /portfolio   │  │
│  └──────────────────────┬───────────────────────────────────┘  │
│  ┌───────────────────────▼───────────────────────────────────┐  │
│  │  Service Layer                                             │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────────┐ │  │
│  │  │Exchange  │ │  Data    │ │ Trading  │ │     AI      │ │  │
│  │  │ Service  │ │ Service  │ │ Engine   │ │   Engine    │ │  │
│  │  │(Kraken)  │ │(OHLCV)   │ │(Orders)  │ │  (Claude)   │ │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────┬──────┘ │  │
│  │       │            │            │               │         │  │
│  │  ┌────▼────────────▼────────────▼───────────────▼──────┐ │  │
│  │  │               Risk Manager                           │ │  │
│  │  └──────────────────────────────────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  WebSocket Manager (connection pool + pub/sub)            │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────┬──────────────────────────┬───────────────────────────┘
           │                          │
    ┌──────▼──────┐           ┌───────▼────────┐
    │  PostgreSQL  │           │     Redis       │
    │ +TimescaleDB │           │  (cache/pubsub) │
    │  (primary)   │           │   (real-time)   │
    └─────────────┘           └────────────────┘
           │
    ┌──────▼──────┐
    │   Kraken    │
    │  Exchange   │
    │REST+WS API  │
    └─────────────┘
```

---

## Backend Architecture

### FastAPI Application Structure

```
backend/app/
├── main.py                    ← App factory, middleware, lifespan
├── core/
│   ├── config.py              ← Settings (Pydantic BaseSettings)
│   ├── security.py            ← JWT auth, API key validation
│   ├── dependencies.py        ← FastAPI dependency providers
│   └── logging.py             ← Structured logging setup
├── api/
│   └── v1/
│       ├── router.py          ← Main v1 router
│       └── endpoints/
│           ├── markets.py     ← Market data endpoints
│           ├── orders.py      ← Order management
│           ├── positions.py   ← Position tracking
│           ├── portfolio.py   ← Portfolio & P&L
│           ├── strategies.py  ← Strategy CRUD + execution
│           └── ai.py          ← AI analysis endpoints
├── models/
│   ├── base.py                ← SQLAlchemy declarative base
│   ├── market.py              ← OHLCV, Ticker models
│   ├── order.py               ← Order, Trade models
│   ├── position.py            ← Position models
│   ├── strategy.py            ← Strategy config models
│   └── portfolio.py           ← Portfolio, Balance models
├── schemas/                   ← Pydantic v2 schemas (request/response)
│   ├── market.py
│   ├── order.py
│   ├── position.py
│   ├── strategy.py
│   └── common.py
├── services/
│   ├── exchange/
│   │   ├── base.py            ← ExchangeAdapter ABC
│   │   ├── kraken/
│   │   │   ├── client.py      ← Kraken REST client
│   │   │   ├── websocket.py   ← Kraken WS client
│   │   │   ├── mapper.py      ← Kraken → internal model mapper
│   │   │   └── rate_limiter.py
│   │   └── factory.py         ← Exchange adapter factory
│   ├── data/
│   │   ├── market_data.py     ← OHLCV ingestion + querying
│   │   ├── ticker.py          ← Real-time ticker management
│   │   └── indicators.py      ← Technical indicator calculations
│   ├── trading/
│   │   ├── order_manager.py   ← Order lifecycle management
│   │   ├── position_manager.py ← Position tracking
│   │   └── execution.py       ← Order execution engine
│   ├── risk/
│   │   ├── risk_manager.py    ← Pre-trade risk checks
│   │   └── sizing.py          ← Position sizing algorithms
│   └── ai/
│       ├── context_builder.py ← Builds market context for LLM
│       ├── strategy_engine.py ← AI strategy execution
│       └── claude_client.py   ← Anthropic API wrapper
└── websocket/
    ├── manager.py             ← Client connection pool
    └── handlers.py            ← WS event handlers
```

### Database Design

#### TimescaleDB Hypertables (time-series)
```sql
-- OHLCV candlestick data (partitioned by time)
CREATE TABLE ohlcv (
    time        TIMESTAMPTZ NOT NULL,
    exchange    TEXT NOT NULL,
    pair        TEXT NOT NULL,
    timeframe   TEXT NOT NULL,   -- '1m', '5m', '1h', '1d'
    open        NUMERIC(20, 8),
    high        NUMERIC(20, 8),
    low         NUMERIC(20, 8),
    close       NUMERIC(20, 8),
    volume      NUMERIC(20, 8),
    PRIMARY KEY (time, exchange, pair, timeframe)
);
SELECT create_hypertable('ohlcv', 'time');

-- Trade executions log
CREATE TABLE trades (
    time        TIMESTAMPTZ NOT NULL,
    trade_id    UUID PRIMARY KEY,
    exchange    TEXT,
    pair        TEXT,
    side        TEXT,
    price       NUMERIC(20, 8),
    quantity    NUMERIC(20, 8),
    fee         NUMERIC(20, 8),
    order_id    UUID
);
```

#### Standard PostgreSQL Tables
```sql
-- Order management
orders (id, exchange, pair, type, side, status, price, quantity, ...)

-- Positions
positions (id, exchange, pair, side, entry_price, quantity, pnl, ...)

-- Strategy configurations
strategies (id, name, type, config_json, active, ...)

-- Portfolio snapshots
portfolio_snapshots (time, exchange, total_value_usd, ...)
```

### Redis Usage
- `ticker:{exchange}:{pair}` — Real-time price cache (5s TTL)
- `orderbook:{exchange}:{pair}` — Order book cache
- `strategy:signals` — Pub/sub channel for strategy signals
- `websocket:broadcasts` — Pub/sub for broadcasting to frontend WS clients
- `rate_limit:{exchange}:{key}` — Rate limiting counters

---

## Frontend Architecture

### Next.js App Router Structure

```
frontend/src/
├── app/
│   ├── layout.tsx             ← Root layout (providers, fonts)
│   ├── page.tsx               ← Dashboard (redirect to /trade)
│   ├── trade/
│   │   └── [pair]/
│   │       └── page.tsx       ← Trading terminal
│   ├── portfolio/
│   │   └── page.tsx           ← Portfolio overview
│   ├── strategies/
│   │   ├── page.tsx           ← Strategy list
│   │   └── [id]/
│   │       └── page.tsx       ← Strategy detail/config
│   ├── ai/
│   │   └── page.tsx           ← AI analysis panel
│   └── settings/
│       └── page.tsx           ← Exchange API keys, preferences
├── components/
│   ├── charts/
│   │   ├── CandlestickChart.tsx   ← TradingView Lightweight Charts
│   │   ├── VolumeChart.tsx
│   │   ├── IndicatorOverlay.tsx   ← RSI, MACD, BB overlay
│   │   └── PriceAlert.tsx
│   ├── trading/
│   │   ├── OrderForm.tsx          ← Buy/sell form (market/limit/stop)
│   │   ├── OrderBook.tsx          ← Live bid/ask depth
│   │   ├── TradeHistory.tsx       ← Recent trades
│   │   ├── PositionsList.tsx      ← Open positions
│   │   └── PairSelector.tsx       ← Trading pair selector
│   ├── dashboard/
│   │   ├── PortfolioValue.tsx     ← Total value + chart
│   │   ├── PnLCard.tsx            ← Daily/total P&L
│   │   ├── MarketOverview.tsx     ← Top pairs ticker grid
│   │   └── RecentTrades.tsx
│   └── common/
│       ├── Sidebar.tsx
│       ├── Header.tsx
│       ├── ThemeToggle.tsx        ← Dark/light mode
│       └── StatusIndicator.tsx    ← Exchange connection status
├── lib/
│   ├── api/
│   │   ├── client.ts              ← Base typed fetch client
│   │   ├── markets.ts             ← Market data API calls
│   │   ├── orders.ts              ← Order API calls
│   │   └── strategies.ts          ← Strategy API calls
│   ├── hooks/
│   │   ├── useWebSocket.ts        ← WS connection hook
│   │   ├── useTicker.ts           ← Real-time price hook
│   │   ├── useOrderBook.ts        ← Live order book
│   │   └── usePortfolio.ts        ← Portfolio data hook
│   ├── stores/
│   │   ├── trading.store.ts       ← Selected pair, order form state
│   │   ├── portfolio.store.ts     ← Balances, positions
│   │   └── settings.store.ts      ← User preferences
│   └── utils/
│       ├── formatters.ts          ← Price, percentage, currency formatting
│       └── calculations.ts        ← P&L, risk calculations
└── types/
    ├── market.ts                  ← Market data types
    ├── order.ts                   ← Order types
    ├── strategy.ts                ← Strategy types
    └── api.ts                     ← API response envelope types
```

### Real-Time Data Flow

```
Kraken WS API
     │
     ▼
Backend WS Client (asyncio)
     │ receives ticker/ohlcv/orderbook
     ▼
Redis Pub/Sub (broadcasts)
     │
     ▼
FastAPI WebSocket Manager
     │ fans out to all connected frontend clients
     ▼
Frontend useWebSocket() hook
     │ dispatches to Zustand store
     ▼
React components (re-render on state change)
```

---

## AI Integration Architecture

### Context Building
```python
# Context sent to Claude for strategy analysis
{
  "market": {
    "pair": "XBT/USD",
    "current_price": 65420.50,
    "ohlcv_1h": [...],       # Last 100 candles
    "ohlcv_15m": [...],      # Last 50 candles
    "rsi_14": 58.3,
    "macd": {"line": 145.2, "signal": 98.1, "histogram": 47.1},
    "bb": {"upper": 66100, "middle": 65200, "lower": 64300},
    "volume_24h": 12453.4
  },
  "portfolio": {
    "total_value_usd": 50000,
    "available_usd": 15000,
    "positions": [...]
  },
  "strategy_config": {
    "name": "Momentum Swing",
    "risk_per_trade_pct": 2.0,
    "max_positions": 3,
    "rules": [...]
  }
}
```

### Strategy Types
1. **Rule-Based** — Pure technical indicator rules (no AI)
2. **AI-Assisted** — AI confirms/rejects rule-based signals
3. **AI-Driven** — AI generates signals from context (highest risk, requires careful config)
4. **Hybrid** — Rules trigger, AI sizes position and sets stops

---

## Security Architecture

- **API Authentication**: JWT tokens (access + refresh) for frontend
- **Exchange Keys**: Encrypted at rest using Fernet symmetric encryption
- **Rate Limiting**: Per-user and per-exchange limits via Redis
- **Input Validation**: Pydantic schemas on all API inputs
- **CORS**: Strict origin allowlist (no wildcard in production)
- **Audit Log**: All order actions logged with timestamp + user

---

## Performance Targets

| Metric | Target |
|--------|--------|
| API response time (p99) | < 200ms |
| WebSocket message latency | < 50ms |
| Chart data load (100 candles) | < 500ms |
| Order submission round-trip | < 1s |
| Dashboard initial load | < 2s LCP |
