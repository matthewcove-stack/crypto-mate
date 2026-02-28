"""Domain exceptions for CryptoMate."""
from __future__ import annotations


class CryptoMateError(Exception):
    """Base exception for all CryptoMate errors."""


class ExchangeAPIError(CryptoMateError):
    """Raised when an exchange API call fails."""


class RateLimitError(ExchangeAPIError):
    """Raised when the exchange rate limit is exceeded."""


class AuthenticationError(CryptoMateError):
    """Raised when authentication fails."""


class RiskViolationError(CryptoMateError):
    """Raised when a trade would violate a risk limit."""

    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        super().__init__(f"Risk check failed: {', '.join(violations)}")


class InsufficientFundsError(CryptoMateError):
    """Raised when account balance is insufficient for the trade."""


class PairNotFoundError(CryptoMateError):
    """Raised when a trading pair is not found on the exchange."""
