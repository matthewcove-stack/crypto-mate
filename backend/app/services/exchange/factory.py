"""Exchange adapter factory — returns the configured exchange."""
from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger
from app.services.exchange.base import ExchangeAdapter

logger = get_logger(__name__)

_ADAPTERS: dict[str, type[ExchangeAdapter]] = {}


def register_adapter(exchange_id: str) -> object:
    """Decorator to register an exchange adapter class."""
    def decorator(cls: type[ExchangeAdapter]) -> type[ExchangeAdapter]:
        _ADAPTERS[exchange_id] = cls
        return cls
    return decorator


@lru_cache(maxsize=1)
def _get_kraken_adapter() -> ExchangeAdapter:
    from app.services.exchange.kraken.adapter import KrakenAdapter
    logger.info("Initialising Kraken exchange adapter")
    return KrakenAdapter()


def get_exchange_adapter(exchange_id: str = "kraken") -> ExchangeAdapter:
    """FastAPI dependency: returns the exchange adapter for the given exchange."""
    if exchange_id == "kraken":
        return _get_kraken_adapter()
    raise ValueError(f"Unknown exchange: {exchange_id!r}. Supported: {list(_ADAPTERS.keys())}")
