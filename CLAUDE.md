# CryptoMate — Agent Guidance & Project Constitution

> **This file is the single source of truth for all Claude agents working on this project.**
> Read it fully before making any changes. Follow every guardrail without exception.

---

## Project Overview

**CryptoMate** is a production-grade, AI-enabled automated crypto trading platform.

| Attribute | Value |
|---|---|
| Backend | FastAPI (Python 3.12+) |
| Frontend | Next.js 15 (App Router) + React 19 + TypeScript |
| Database | PostgreSQL 16 + TimescaleDB (time-series), Redis 7 (cache/pub-sub) |
| Exchange | Kraken (REST v2 + WebSocket v2) — initial target |
| AI Layer | Anthropic Claude API (strategy reasoning, signal analysis) |
| Deployment | Docker Compose (dev), production-ready containerisation |
| Testing | pytest (backend), Vitest + Playwright (frontend) |

---

## Critical Safety Rules — NEVER VIOLATE

1. **NO REAL TRADING BY DEFAULT** — All order execution must check `TRADING_MODE` env var. If `TRADING_MODE != "live"`, orders are simulated (paper trading). The default is `"paper"`.
2. **NO SECRETS IN CODE** — Never hardcode API keys, secrets, or credentials. Always use environment variables via `.env` (never committed). `.env.example` is committed instead.
3. **NO FORCE PUSH** — Never `git push --force` or `git reset --hard` on committed history without explicit user confirmation.
4. **NO SKIPPING TESTS** — Every phase must pass its verification suite before moving to the next phase. Do not mark a phase complete if tests fail.
5. **POSITION LIMITS** — Risk management enforces hard limits. Never bypass `RiskManager.check()` in the order execution path.
6. **EXCHANGE RATE LIMITS** — Always respect Kraken API rate limits. Use the built-in rate limiter. Never raw-loop API calls.
7. **NO SILENT FAILURES** — All exceptions must be caught, logged, and surfaced. Never `pass` in an `except` block without logging.

---

## Architecture Overview

```
crypto-mate/
├── CLAUDE.md                    ← You are here (read first)
├── docs/
│   ├── ARCHITECTURE.md          ← System design deep-dive
│   ├── PHASES.md                ← Phased implementation plan
│   ├── CONVENTIONS.md           ← Coding standards
│   └── API.md                   ← API reference
├── backend/                     ← FastAPI application
│   ├── app/
│   │   ├── api/v1/endpoints/    ← REST route handlers
│   │   ├── core/                ← Config, security, dependencies
│   │   ├── models/              ← SQLAlchemy ORM models
│   │   ├── schemas/             ← Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── exchange/        ← Exchange adapters (Kraken first)
│   │   │   ├── ai/              ← AI strategy engine (Claude API)
│   │   │   ├── trading/         ← Order execution, position management
│   │   │   ├── data/            ← Market data ingestion, OHLCV storage
│   │   │   └── risk/            ← Risk management, position sizing
│   │   ├── websocket/           ← WebSocket connection manager
│   │   └── utils/               ← Shared utilities
│   └── tests/
│       ├── unit/                ← Unit tests (mock external calls)
│       ├── integration/         ← Integration tests (test DB)
│       └── e2e/                 ← End-to-end API tests
└── frontend/                    ← Next.js application
    └── src/
        ├── app/                 ← App Router pages and layouts
        ├── components/
        │   ├── charts/          ← TradingView Lightweight Charts
        │   ├── trading/         ← Order form, position panels
        │   ├── dashboard/       ← Portfolio, P&L widgets
        │   └── common/          ← Shared UI components
        ├── lib/
        │   ├── api/             ← API client (typed fetch)
        │   ├── hooks/           ← React custom hooks
        │   ├── stores/          ← Zustand global state
        │   └── utils/           ← Helper functions
        └── types/               ← TypeScript type definitions
```

---

## Implementation Phases

See [docs/PHASES.md](docs/PHASES.md) for the full plan. Summary:

| Phase | Name | Status |
|-------|------|--------|
| 0 | Foundation & Planning | ✅ Complete |
| 1 | Backend Core (FastAPI + DB + Kraken REST) | ⬜ Pending |
| 2 | Market Data Pipeline (WebSocket + OHLCV) | ⬜ Pending |
| 3 | Frontend Core (Layout + Charts + Basic UI) | ⬜ Pending |
| 4 | Trading Engine (Orders + Positions + Risk) | ⬜ Pending |
| 5 | AI Strategy Engine (LLM integration) | ⬜ Pending |
| 6 | Strategy Configuration UI | ⬜ Pending |
| 7 | Advanced Trading UI (Pro Terminal) | ⬜ Pending |
| 8 | Backtesting & Paper Trading | ⬜ Pending |
| 9 | Production Hardening & Multi-Exchange | ⬜ Pending |

---

## Phase Completion Verification Checklist

Before committing a phase as complete, verify ALL of the following:

### Backend Phase Verification
- [ ] `pytest backend/tests/ -v` passes with ≥ 80% coverage on new code
- [ ] `ruff check backend/` returns no errors
- [ ] `mypy backend/app/` returns no type errors
- [ ] All new API endpoints return correct HTTP status codes
- [ ] `.env.example` updated with any new env vars
- [ ] No hardcoded values that should be config

### Frontend Phase Verification
- [ ] `npm run build` succeeds with no errors
- [ ] `npm run typecheck` returns no TypeScript errors
- [ ] `npm run lint` returns no errors
- [ ] `npm run test` passes (Vitest unit tests)
- [ ] Key flows manually verified in browser
- [ ] Responsive layout works at 1280px, 1440px, 1920px

### Cross-Phase Verification
- [ ] Docker Compose stack starts cleanly: `docker compose up`
- [ ] No console errors in browser
- [ ] No unhandled promise rejections
- [ ] API contract between frontend/backend is consistent
- [ ] git commit created with descriptive message

---

## Coding Standards (Quick Reference)

Full details in [docs/CONVENTIONS.md](docs/CONVENTIONS.md).

### Python (Backend)
- Python 3.12+, type hints on all functions
- Pydantic v2 for all schemas
- SQLAlchemy 2.0 async ORM
- Dependency injection via FastAPI `Depends()`
- Async everywhere — no blocking I/O in route handlers
- Services are classes; dependency-injected into routes
- `ruff` for linting + formatting (replaces black/flake8/isort)
- `mypy` with strict mode

### TypeScript (Frontend)
- TypeScript strict mode — no `any`
- React Server Components by default; client components only when necessary
- Zustand for global state (trading data, portfolio)
- React Query (TanStack Query) for server state/caching
- Tailwind CSS for styling
- shadcn/ui for base components
- TradingView Lightweight Charts for OHLCV charting
- All API calls go through `src/lib/api/` typed client

---

## Working with Exchanges

### Kraken Specifics
- REST API base: `https://api.kraken.com/0/` — NOTE: despite "v2" branding, the REST path is `/0/` (legacy)
- WebSocket API v2: `wss://ws.kraken.com/v2` (public), `wss://ws-auth.kraken.com/v2` (private)
- Rate limits: REST — 15 req/min Starter, 20 req/min Intermediate+; use token-bucket rate limiter
- **PAIR NAMING CRITICAL**: REST API uses `XBT/USD` (legacy), WebSocket v2 uses `BTC/USD` (readable). The `KrakenPairMapper` must translate between these formats.
- **WS Authentication**: Call REST `POST /0/private/GetWebSocketsToken` FIRST to get a one-time token. Include `"token": "<token>"` in all private WS channel subscriptions. Tokens expire after 15 min of inactivity — implement re-auth on reconnect.
- **Paper trading via `validate: True`**: Adding `"validate": True` to REST `AddOrder` validates without executing. However, use the in-process `PaperTradingEngine` instead — it's safer (no network calls).
- Library: use `python-kraken-sdk` (not krakenex) — actively maintained, async-native, WS v2 support

### Adding New Exchanges
- Create a new adapter in `backend/app/services/exchange/`
- Implement the `ExchangeAdapter` abstract base class
- Register in the exchange factory
- Add exchange-specific env vars to `.env.example`

---

## AI Integration Guidelines

- AI models receive market context (OHLCV, indicators, positions, portfolio) as structured JSON
- **Never dump raw OHLCV arrays** into the LLM — pre-compute indicators and send summaries
- AI strategy calls are async and non-blocking
- AI suggestions are RECOMMENDATIONS — they produce a `TradingSignal` that still goes through `RiskManager.check()` before execution
- Require multi-timeframe agreement before acting on AI signals (e.g. 1h + 4h both agree)
- Keep AI context windows focused — summarise history, don't dump raw data
- Implement token budget limits to control costs (`AI_DAILY_TOKEN_BUDGET` env var)
- Log all AI interactions for auditing (prompt tokens, completion tokens, signal generated)

---

## Environment Variables Reference

```bash
# Application
APP_ENV=development          # development | staging | production
TRADING_MODE=paper           # paper | live  (DEFAULT: paper — NEVER change lightly)
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/cryptomate
REDIS_URL=redis://localhost:6379

# Kraken Exchange
KRAKEN_API_KEY=              # Never commit real values
KRAKEN_API_SECRET=           # Never commit real values
KRAKEN_SANDBOX=true          # Use Kraken demo environment when true

# AI
ANTHROPIC_API_KEY=           # Claude API key
AI_MODEL=claude-sonnet-4-6
AI_MAX_TOKENS=4096

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

## Git Workflow

- Branch naming: `phase/N-description`, `feature/short-name`, `fix/issue-description`
- Commit format: `feat(scope): description` (Conventional Commits)
- Each phase gets its own branch and is merged to `main` after verification
- Tag releases: `v0.N.0` per phase

---

## Do NOT

- Do not modify `CLAUDE.md` without explicit user instruction
- Do not skip the phase verification checklist
- Do not create new files without checking if an existing file should be extended
- Do not add dependencies without noting them in the phase plan
- Do not implement features from future phases in an earlier phase
- Do not use `time.sleep()` in async code — use `asyncio.sleep()`
- Do not store OHLCV data in PostgreSQL plain tables — use TimescaleDB hypertables
- Do not use `any` TypeScript type without a `// TODO: fix type` comment

---

## Questions & Decisions Log

Document significant architectural decisions here as they are made:

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-02-28 | FastAPI over Django/Flask | Async-native, excellent OpenAPI support, high performance |
| 2026-02-28 | TimescaleDB over InfluxDB | PostgreSQL compatibility, SQL familiarity, mature ecosystem |
| 2026-02-28 | Zustand over Redux | Simpler API, less boilerplate, sufficient for trading state |
| 2026-02-28 | TradingView Lightweight Charts | Industry standard, performant, free OSS version sufficient |
| 2026-02-28 | Kraken first | Solid API v2, good documentation, WebSocket support |
