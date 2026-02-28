# CryptoMate — Coding Conventions & Standards

## General Principles

1. **Clarity over cleverness** — code is read far more than it is written
2. **Explicit over implicit** — no magic; be obvious about what code does
3. **Fail loudly** — errors must surface, never swallow exceptions silently
4. **Type everything** — no untyped code in either Python or TypeScript
5. **Test the behaviour, not the implementation**

---

## Python (Backend)

### Version & Tooling
- Python 3.12+
- `ruff` for linting AND formatting (replaces black + flake8 + isort)
- `mypy` in strict mode for type checking
- `pytest` + `pytest-asyncio` for tests
- `uv` for package management (fast, modern alternative to pip)

### ruff Configuration (`pyproject.toml`)
```toml
[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "UP", "ANN", "ASYNC", "S", "B", "A", "C4", "PT"]
ignore = ["ANN101", "ANN102"]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.mypy]
strict = true
python_version = "3.12"
```

### File Layout
```python
"""Module docstring (one-line summary of module purpose)."""
from __future__ import annotations

# Standard library imports
import asyncio
from typing import TYPE_CHECKING

# Third-party imports
from fastapi import Depends, HTTPException
from pydantic import BaseModel

# Local imports
from app.core.config import settings
from app.models.order import Order

if TYPE_CHECKING:
    from app.services.exchange.base import ExchangeAdapter
```

### Naming Conventions
| Type | Convention | Example |
|------|-----------|---------|
| Files/modules | `snake_case` | `order_manager.py` |
| Classes | `PascalCase` | `OrderManager` |
| Functions/methods | `snake_case` | `place_order()` |
| Constants | `UPPER_SNAKE` | `MAX_RETRIES` |
| Private | leading underscore | `_calculate_fee()` |
| Type vars | `PascalCase` + T suffix | `ResponseT` |

### Async Patterns
```python
# GOOD: async everywhere in FastAPI
async def get_ticker(pair: str, exchange: ExchangeAdapter = Depends(get_exchange)) -> TickerResponse:
    ticker = await exchange.get_ticker(pair)
    return TickerResponse.model_validate(ticker)

# BAD: blocking I/O in async context
async def get_ticker_bad(pair: str) -> TickerResponse:
    import requests  # NEVER do this in async code
    response = requests.get(...)  # blocks the event loop
```

### Service Pattern
```python
# Services are classes with async methods
class OrderManager:
    def __init__(self, db: AsyncSession, exchange: ExchangeAdapter, risk: RiskManager) -> None:
        self._db = db
        self._exchange = exchange
        self._risk = risk

    async def place_order(self, request: PlaceOrderRequest) -> Order:
        # 1. Risk check (always first)
        await self._risk.check(request)

        # 2. Execute (mode-aware)
        if settings.trading_mode == "live":
            result = await self._exchange.place_order(request)
        else:
            result = await self._simulate_fill(request)

        # 3. Persist
        order = Order.from_exchange_result(result)
        self._db.add(order)
        await self._db.commit()
        return order
```

### Error Handling
```python
# GOOD: specific exceptions, always logged
async def get_balance(self) -> Balance:
    try:
        raw = await self._client.get_balance()
    except KrakenAPIError as e:
        logger.error("Kraken balance fetch failed", error=str(e), code=e.code)
        raise ExchangeConnectionError(f"Balance fetch failed: {e}") from e
    return Balance.model_validate(raw)

# BAD: silent swallowing
async def get_balance_bad(self) -> Balance | None:
    try:
        raw = await self._client.get_balance()
        return Balance.model_validate(raw)
    except Exception:
        pass  # NEVER do this
        return None
```

### Pydantic v2 Schemas
```python
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal

class PlaceOrderRequest(BaseModel):
    model_config = {"str_strip_whitespace": True}

    pair: str = Field(..., pattern=r"^[A-Z]{3,10}/[A-Z]{3,10}$")
    side: Literal["buy", "sell"]
    order_type: Literal["market", "limit", "stop-limit"]
    quantity: Decimal = Field(..., gt=0)
    price: Decimal | None = Field(None, gt=0)

    @field_validator("pair")
    @classmethod
    def normalise_pair(cls, v: str) -> str:
        return v.upper()
```

### Testing Patterns
```python
# Unit test — mock all external dependencies
@pytest.mark.asyncio
async def test_place_order_paper_mode(mock_db, mock_exchange, mock_risk):
    manager = OrderManager(db=mock_db, exchange=mock_exchange, risk=mock_risk)
    request = PlaceOrderRequest(pair="XBT/USD", side="buy", order_type="market", quantity=Decimal("0.01"))

    with patch.dict(os.environ, {"TRADING_MODE": "paper"}):
        order = await manager.place_order(request)

    assert order.status == "filled"
    mock_exchange.place_order.assert_not_called()  # paper mode: never calls exchange

# Integration test — uses real test DB
@pytest.mark.integration
@pytest.mark.asyncio
async def test_ohlcv_storage(db_session):
    service = MarketDataService(db=db_session)
    candles = [Candle(time=..., open=100, high=110, low=90, close=105, volume=1000)]
    await service.store_ohlcv("kraken", "XBT/USD", "1h", candles)
    result = await service.get_ohlcv("kraken", "XBT/USD", "1h", limit=1)
    assert result[0].close == 105
```

---

## TypeScript (Frontend)

### Version & Tooling
- TypeScript 5.x, strict mode
- ESLint with `@typescript-eslint` plugin
- Prettier for formatting
- Vitest for unit tests
- Playwright for E2E tests

### tsconfig.json (key settings)
```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitReturns": true,
    "exactOptionalPropertyTypes": true
  }
}
```

### Naming Conventions
| Type | Convention | Example |
|------|-----------|---------|
| Files (components) | `PascalCase.tsx` | `OrderForm.tsx` |
| Files (utils/hooks) | `camelCase.ts` | `useWebSocket.ts` |
| Components | `PascalCase` | `OrderForm` |
| Hooks | `use` + PascalCase | `useWebSocket` |
| Types/Interfaces | `PascalCase` | `OrderRequest` |
| Constants | `UPPER_SNAKE` | `MAX_RECONNECT_ATTEMPTS` |
| Zustand stores | `use` + Name + `Store` | `useTradingStore` |

### Component Pattern
```tsx
// Prefer Server Components (no 'use client') unless you need:
// - useState/useEffect
// - Event handlers
// - Browser APIs
// - WebSocket/real-time

// Client component example
'use client'

import { type FC } from 'react'
import { useTradingStore } from '@/lib/stores/trading.store'

interface OrderFormProps {
  pair: string
  onOrderPlaced?: (orderId: string) => void
}

export const OrderForm: FC<OrderFormProps> = ({ pair, onOrderPlaced }) => {
  const { selectedSide, setSelectedSide } = useTradingStore()

  return (
    <div className="...">
      {/* Implementation */}
    </div>
  )
}
```

### Typed API Client Pattern
```typescript
// src/lib/api/client.ts
const API_BASE = process.env.NEXT_PUBLIC_API_URL

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!response.ok) {
    throw new ApiError(response.status, await response.json())
  }
  return response.json() as Promise<T>
}

// src/lib/api/markets.ts
import type { Ticker, OHLCVCandle } from '@/types/market'

export const marketsApi = {
  getTicker: (pair: string) => apiFetch<Ticker>(`/api/v1/markets/ticker/${pair}`),
  getOHLCV: (pair: string, timeframe: string, limit: number) =>
    apiFetch<OHLCVCandle[]>(`/api/v1/markets/ohlcv/${pair}?timeframe=${timeframe}&limit=${limit}`),
}
```

### Zustand Store Pattern
```typescript
// src/lib/stores/trading.store.ts
import { create } from 'zustand'
import { devtools } from 'zustand/middleware'

interface TradingState {
  selectedPair: string
  selectedSide: 'buy' | 'sell'
  setSelectedPair: (pair: string) => void
  setSelectedSide: (side: 'buy' | 'sell') => void
}

export const useTradingStore = create<TradingState>()(
  devtools(
    (set) => ({
      selectedPair: 'XBT/USD',
      selectedSide: 'buy',
      setSelectedPair: (pair) => set({ selectedPair: pair }),
      setSelectedSide: (side) => set({ selectedSide: side }),
    }),
    { name: 'trading-store' }
  )
)
```

### No `any`
```typescript
// NEVER
const data: any = response.json()

// ALWAYS type everything
const data: TickerResponse = await marketsApi.getTicker(pair)

// If you must defer typing (very rare):
const data = response.json() as unknown  // 'unknown' forces type narrowing
```

---

## Git Conventions

### Branch Naming
```
phase/N-short-description     → phase/1-backend-core
feature/short-name            → feature/order-book-ui
fix/issue-description         → fix/ws-reconnection-bug
chore/description             → chore/update-dependencies
```

### Commit Message Format (Conventional Commits)
```
<type>(<scope>): <short description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`

Examples:
```
feat(exchange): add Kraken WebSocket ticker subscription
fix(risk): prevent duplicate order submission
docs(phases): update Phase 2 verification checklist
test(trading): add unit tests for paper trading fill simulation
chore(deps): upgrade FastAPI to 0.115.0
```

### Commit Checklist
Before every commit:
- [ ] Tests pass
- [ ] No linting errors
- [ ] No TypeScript errors
- [ ] `.env` not staged (check `git status`)
- [ ] No `console.log` or `print()` debug statements committed
- [ ] PR/branch name matches phase

---

## Environment & Configuration

### Backend Settings Pattern (`core/config.py`)
```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_env: str = Field("development", alias="APP_ENV")
    trading_mode: str = Field("paper", alias="TRADING_MODE")  # NEVER default to "live"
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    # Database
    database_url: str = Field(..., alias="DATABASE_URL")
    redis_url: str = Field("redis://localhost:6379", alias="REDIS_URL")

    # Kraken
    kraken_api_key: str = Field("", alias="KRAKEN_API_KEY")
    kraken_api_secret: str = Field("", alias="KRAKEN_API_SECRET")
    kraken_sandbox: bool = Field(True, alias="KRAKEN_SANDBOX")

    # AI
    anthropic_api_key: str = Field("", alias="ANTHROPIC_API_KEY")
    ai_model: str = Field("claude-sonnet-4-6", alias="AI_MODEL")

settings = Settings()
```

---

## Docker Conventions

- Each service has its own `Dockerfile`
- Use multi-stage builds for production images
- Never run as root in production containers
- Health checks required on all services
- Secrets via environment variables (not baked into images)
