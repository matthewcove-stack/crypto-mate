# CryptoMate — Phased Implementation Plan

> Each phase has clear objectives, deliverables, acceptance criteria, and a verification checklist.
> A phase is ONLY complete when ALL verification items pass.
> Commit and tag after each verified phase.

---

## Phase 0 — Foundation & Planning ✅

**Goal**: Project scaffolding, documentation, guardrails, and git initialisation.

**Deliverables**:
- [x] Git repository initialised
- [x] `CLAUDE.md` agent guidance document
- [x] `docs/ARCHITECTURE.md` system design
- [x] `docs/PHASES.md` this document
- [x] `docs/CONVENTIONS.md` coding standards
- [x] Project directory structure
- [x] `.gitignore`
- [x] Docker Compose scaffold
- [x] `.env.example`

**Verification**:
- [x] Git repo initialised with initial commit
- [x] All docs render correctly (markdown valid)
- [x] `docker compose config` validates without errors

**Tag**: `v0.0.0-foundation`

---

## Phase 1 — Backend Core

**Goal**: Working FastAPI application with database connectivity, Kraken REST API integration, and basic authentication.

**Branch**: `phase/1-backend-core`

**Deliverables**:
- [ ] FastAPI app factory (`backend/app/main.py`)
- [ ] Pydantic settings from environment (`backend/app/core/config.py`)
- [ ] Database setup: PostgreSQL + TimescaleDB with Alembic migrations
- [ ] Redis connection
- [ ] SQLAlchemy async session management
- [ ] Kraken REST client (`backend/app/services/exchange/kraken/client.py`)
  - [ ] Public endpoints: ticker, OHLCV, order book
  - [ ] Private endpoints: balance, open orders, place order, cancel order
  - [ ] Rate limiter
- [ ] Exchange adapter base class + Kraken adapter
- [ ] Basic API endpoints:
  - [ ] `GET /api/v1/health` — health check
  - [ ] `GET /api/v1/markets/pairs` — list trading pairs
  - [ ] `GET /api/v1/markets/ticker/{pair}` — current price
  - [ ] `GET /api/v1/markets/ohlcv/{pair}` — candlestick data
  - [ ] `GET /api/v1/portfolio/balances` — account balances
- [ ] JWT authentication skeleton
- [ ] Structured JSON logging
- [ ] `backend/requirements.txt` and `pyproject.toml`

**Dependencies**:
```
fastapi, uvicorn[standard], sqlalchemy[asyncio], asyncpg,
alembic, redis[asyncio], pydantic-settings, httpx,
python-jose[cryptography], passlib[bcrypt], ruff, mypy, pytest-asyncio
```

**Verification**:
```bash
# Start services
docker compose up -d db redis

# Run backend
cd backend && uvicorn app.main:app --reload

# Tests
pytest backend/tests/unit/ -v
pytest backend/tests/integration/ -v --cov=app --cov-report=term-missing

# Quality
ruff check backend/
mypy backend/app/

# Manual API check
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/api/v1/markets/ticker/XBTUSD
```

**Acceptance Criteria**:
- All API endpoints return correct responses
- Kraken ticker data fetched and returned
- Unit test coverage ≥ 80% on new code
- No ruff or mypy errors
- Docker compose brings up DB + Redis cleanly

**Tag**: `v0.1.0-backend-core`

---

## Phase 2 — Market Data Pipeline

**Goal**: Real-time market data via Kraken WebSocket, stored in TimescaleDB, streamed to frontend.

**Branch**: `phase/2-market-data`

**Deliverables**:
- [ ] Kraken WebSocket client (`backend/app/services/exchange/kraken/websocket.py`)
  - [ ] Public WS: subscribe to ticker, ohlcv, trade feeds
  - [ ] Automatic reconnection with exponential backoff
  - [ ] Message parsing and validation
- [ ] OHLCV storage service (writes to TimescaleDB hypertables)
- [ ] Market data service (queries + aggregation)
- [ ] Technical indicators service:
  - [ ] RSI (14-period)
  - [ ] MACD (12/26/9)
  - [ ] Bollinger Bands (20/2)
  - [ ] EMA / SMA (configurable periods)
  - [ ] Volume profile
- [ ] FastAPI WebSocket endpoint (`/ws`) for frontend connection
- [ ] WebSocket connection manager (multi-client pub/sub)
- [ ] Redis pub/sub bridge (Kraken WS → Redis → Frontend WS)
- [ ] New API endpoints:
  - [ ] `GET /api/v1/markets/ohlcv/{pair}?timeframe=1h&limit=200`
  - [ ] `GET /api/v1/markets/orderbook/{pair}`
  - [ ] `GET /api/v1/markets/indicators/{pair}`
  - [ ] `WS /ws/market/{pair}` — subscribe to live updates

**Verification**:
```bash
# Unit tests for indicators
pytest backend/tests/unit/test_indicators.py -v

# Integration test: data flows from mock WS → DB
pytest backend/tests/integration/test_data_pipeline.py -v

# Manual: connect to WS endpoint and see live ticks
wscat -c ws://localhost:8000/ws/market/XBTUSD
```

**Acceptance Criteria**:
- Live ticker data updates every 1-5 seconds via WebSocket
- OHLCV data correctly stored and queryable by timeframe
- Indicator calculations verified against known values
- WS connection survives 10-minute idle period (heartbeat)
- Reconnection tested by simulating WS drop

**Tag**: `v0.2.0-market-data`

---

## Phase 3 — Frontend Core

**Goal**: Professional trading terminal layout with live charts, order book, and real-time price feeds.

**Branch**: `phase/3-frontend-core`

**Deliverables**:
- [ ] Next.js 15 project setup with TypeScript strict mode
- [ ] Tailwind CSS + shadcn/ui configured
- [ ] Dark theme as default (professional trading aesthetic: #0a0b0d background)
- [ ] Layout: sidebar navigation + main content area
- [ ] Page: Trading Terminal (`/trade/[pair]`)
  - [ ] TradingView Lightweight Charts (candlestick + volume)
  - [ ] Timeframe selector (1m, 5m, 15m, 1h, 4h, 1d)
  - [ ] Indicator overlay toggles (RSI, MACD, BB)
  - [ ] Live price ticker in header
- [ ] Component: OrderBook (live bid/ask with depth visualisation)
- [ ] Component: RecentTrades (live trade feed)
- [ ] Component: PairSelector (search + select trading pair)
- [ ] Page: Dashboard (`/`) — portfolio overview
- [ ] WebSocket hook (`useWebSocket`) for real-time updates
- [ ] Typed API client (`src/lib/api/`)
- [ ] Zustand store for trading state
- [ ] React Query for server state
- [ ] Responsive layout (min 1280px optimised for 1440px+)

**UI Standards**:
- Colors: dark bg `#0a0b0d`, card bg `#13151a`, borders `#1e2130`
- Accent: `#3b82f6` (blue), green `#22c55e`, red `#ef4444`
- Font: `Inter` for UI, monospace for prices
- Price animations: green flash on up-tick, red flash on down-tick

**Verification**:
```bash
cd frontend
npm run typecheck
npm run lint
npm run test
npm run build  # must succeed with no errors

# Manual browser checks:
# - Chart loads and shows candles
# - Price updates in real-time
# - Order book shows bid/ask levels
# - Pair selector search works
# - Responsive at 1280px, 1440px, 1920px
```

**Tag**: `v0.3.0-frontend-core`

---

## Phase 4 — Trading Engine

**Goal**: Full order lifecycle management with risk controls. Paper trading by default.

**Branch**: `phase/4-trading-engine`

**Deliverables**:
- [ ] Order manager service (create, cancel, modify, track)
- [ ] Position manager service (open, close, track P&L)
- [ ] Risk manager service:
  - [ ] Max position size check
  - [ ] Max daily loss check
  - [ ] Duplicate order prevention
  - [ ] Balance sufficiency check
- [ ] Position sizing algorithms:
  - [ ] Fixed amount
  - [ ] Fixed percentage of portfolio
  - [ ] Kelly criterion
  - [ ] Volatility-adjusted (ATR-based)
- [ ] Paper trading engine (simulates fills from live price data)
- [ ] New API endpoints:
  - [ ] `POST /api/v1/orders` — place order
  - [ ] `DELETE /api/v1/orders/{id}` — cancel order
  - [ ] `GET /api/v1/orders` — list orders
  - [ ] `GET /api/v1/positions` — list positions
  - [ ] `GET /api/v1/portfolio` — portfolio summary
- [ ] Frontend: Order Form component (market/limit/stop-limit)
- [ ] Frontend: Positions panel with live P&L
- [ ] Frontend: Order history table
- [ ] Frontend: Trade confirmation modal (show risk metrics before submit)

**Safety Requirements**:
- TRADING_MODE env var MUST be checked before any exchange order is sent
- All orders go through `RiskManager.check()` — this is BLOCKING
- Paper fills log to DB same as live fills (for backtesting calibration)
- Kill switch: `POST /api/v1/trading/kill-switch` — cancels all orders, holds positions

**Verification**:
```bash
pytest backend/tests/unit/test_risk_manager.py -v
pytest backend/tests/unit/test_order_manager.py -v
pytest backend/tests/integration/test_paper_trading.py -v

# Manual: place paper trade, verify it appears in positions
# Manual: trigger risk limit, verify order is rejected with clear message
```

**Tag**: `v0.4.0-trading-engine`

---

## Phase 5 — AI Strategy Engine

**Goal**: AI-powered trading strategy analysis using Claude API. Context-aware signal generation.

**Branch**: `phase/5-ai-strategy`

**Deliverables**:
- [ ] Claude API client wrapper (`backend/app/services/ai/claude_client.py`)
- [ ] Market context builder (structured JSON from market data + indicators)
- [ ] AI strategy engine:
  - [ ] Strategy analysis endpoint (async)
  - [ ] Signal generation (buy/sell/hold + confidence)
  - [ ] Position sizing recommendations
  - [ ] Stop-loss / take-profit suggestions
- [ ] Strategy types:
  - [ ] `AI_ANALYSIS` — AI analyses market, returns structured signal
  - [ ] `AI_CONFIRM` — rule triggers, AI confirms with reasoning
- [ ] AI interaction logging (all prompts + responses stored)
- [ ] Token budget management (per-strategy, per-day limits)
- [ ] New API endpoints:
  - [ ] `POST /api/v1/ai/analyze/{pair}` — one-shot AI analysis
  - [ ] `GET /api/v1/ai/history` — AI interaction log
- [ ] Frontend: AI Analysis panel
  - [ ] "Get AI Analysis" button
  - [ ] AI reasoning display (formatted markdown)
  - [ ] Signal indicator (buy/sell/hold with confidence bar)
  - [ ] One-click "Execute AI Signal" (goes through risk checks)

**AI Context Structure**:
```json
{
  "system_prompt": "You are an expert crypto trader...",
  "market_context": { ... },
  "strategy_rules": { ... },
  "portfolio_context": { ... },
  "response_format": "structured_json"
}
```

**Verification**:
```bash
pytest backend/tests/unit/test_ai_context_builder.py -v
pytest backend/tests/unit/test_ai_strategy_engine.py -v

# Manual: trigger AI analysis, verify structured JSON response
# Manual: verify AI log recorded in DB
# Manual: verify token usage tracked
```

**Tag**: `v0.5.0-ai-strategy`

---

## Phase 6 — Strategy Configuration

**Goal**: UI and API for creating, configuring, and managing trading strategies (rule-based + AI-assisted).

**Branch**: `phase/6-strategy-config`

**Strategy Interface Pattern** (Freqtrade-inspired): Every strategy implements `IStrategy` ABC with `populate_indicators()`, `populate_entry_signal()`, `populate_exit_signal()`. All methods operate on pandas DataFrames. Backtesting and live trading use the same strategy code.

**Deliverables**:
- [ ] `IStrategy` abstract base class (`backend/app/services/trading/strategy.py`)
- [ ] Strategy CRUD API endpoints
- [ ] Strategy configuration schema (rule-based + AI + hybrid), stored as JSONB in PostgreSQL
- [ ] Strategy execution engine (evaluates rules, triggers AI, places orders via `OrderManager`)
- [ ] Strategy scheduler (run on interval or candle close)
- [ ] Frontend: Strategy Builder UI
  - [ ] Visual rule builder (if/then logic for indicators)
  - [ ] AI augmentation toggle
  - [ ] Risk parameters panel
  - [ ] Strategy activation toggle
  - [ ] Strategy performance metrics
- [ ] Frontend: Strategy list with live status

**Built-in Strategy Templates**:
- `RSI Oversold/Overbought` — buy on RSI < 30, sell on RSI > 70
- `MACD Crossover` — buy on MACD line crosses signal, sell on reverse
- `AI Momentum` — AI analyses momentum indicators and signals
- `Trend Following` — EMA crossover with AI confirmation

**Tag**: `v0.6.0-strategy-config`

---

## Phase 7 — Advanced Trading UI

**Goal**: Bring the UI to professional exchange quality. Rival Binance/Bybit/TradingView UX.

**Branch**: `phase/7-advanced-ui`

**Deliverables**:
- [ ] Resizable panel layout (drag to resize chart/orderbook/trades)
- [ ] Multiple chart layouts (1 pair, 2x2 grid, custom)
- [ ] Advanced order types UI (OCO, trailing stop)
- [ ] Depth chart (visualise order book as mountain chart)
- [ ] PnL chart overlay on price chart
- [ ] Trade annotations on chart (entry/exit markers)
- [ ] Portfolio heatmap (asset allocation)
- [ ] Notification system (order fills, risk alerts, AI signals)
- [ ] Keyboard shortcuts for power users
- [ ] Mobile-responsive breakpoints (tablet-friendly)

**Tag**: `v0.7.0-advanced-ui`

---

## Phase 8 — Backtesting & Paper Trading Analytics

**Goal**: Backtest strategies against historical data. Analyse paper trading performance.

**Branch**: `phase/8-backtesting`

**Engine**: [VectorBT](https://vectorbt.dev/) — Numba-accelerated, runs 1M orders in ~100ms. Operates on pandas DataFrames natively, portfolio-level simulation, built-in performance statistics.

**Deliverables**:
- [ ] Backtesting engine (`backend/app/services/backtest/engine.py`) using VectorBT
  - [ ] `run(strategy, symbol, start, end, initial_capital)` → `BacktestResult`
  - [ ] Fees: Kraken maker 0.26%, taker 0.40%
  - [ ] Slippage: 0.1% assumption
- [ ] Performance metrics: Sharpe ratio, max drawdown, win rate, profit factor, CAGR
- [ ] Backtest results API + DB storage
- [ ] Frontend: Backtesting panel
  - [ ] Date range selector
  - [ ] Strategy selector
  - [ ] Equity curve chart
  - [ ] Trade list with annotations on price chart
  - [ ] Performance statistics table (vs buy-and-hold benchmark)

**Tag**: `v0.8.0-backtesting`

---

## Phase 9 — Production Hardening & Multi-Exchange

**Goal**: Production-ready hardening, monitoring, and framework for additional exchanges.

**Branch**: `phase/9-production`

**Deliverables**:
- [ ] Multi-exchange adapter framework (clean abstraction)
- [ ] Second exchange adapter (e.g. Coinbase or Binance) as validation
- [ ] Prometheus metrics endpoint
- [ ] Grafana dashboard config
- [ ] Sentry error tracking integration
- [ ] Production Docker Compose with nginx
- [ ] Database backup strategy
- [ ] Rate limit hardening
- [ ] Comprehensive E2E test suite (Playwright)
- [ ] Load testing (locust)
- [ ] Security audit checklist

**Tag**: `v0.9.0-production`

---

## Phase Dependency Graph

```
Phase 0 (Foundation)
    └── Phase 1 (Backend Core)
            ├── Phase 2 (Market Data)
            │       └── Phase 3 (Frontend Core)
            │               └── Phase 4 (Trading Engine)
            │                       ├── Phase 5 (AI Strategy)
            │                       │       └── Phase 6 (Strategy Config)
            │                       └── Phase 7 (Advanced UI)
            │                               └── Phase 8 (Backtesting)
            └── Phase 9 (Production) ← depends on all phases complete
```

---

## Time Estimates (Rough)

| Phase | Complexity | Estimated Sessions |
|-------|-----------|-------------------|
| 0 | Low | 1 |
| 1 | Medium | 2-3 |
| 2 | Medium-High | 2-3 |
| 3 | High | 3-4 |
| 4 | High | 3-4 |
| 5 | Medium | 2 |
| 6 | High | 3-4 |
| 7 | High | 3-4 |
| 8 | Medium | 2 |
| 9 | Medium | 2 |
