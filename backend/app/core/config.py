"""Application configuration via environment variables."""
from __future__ import annotations

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── Application ──────────────────────────────────────
    app_env: str = Field(default="development", alias="APP_ENV")
    # CRITICAL: never default to "live" — real orders will be placed
    trading_mode: str = Field(default="paper", alias="TRADING_MODE")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    app_name: str = "CryptoMate"
    app_version: str = "0.1.0"

    # ── Database ─────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://cryptomate:cryptomate_dev@localhost:5432/cryptomate",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379", alias="REDIS_URL")

    # ── Kraken Exchange ──────────────────────────────────
    kraken_api_key: str = Field(default="", alias="KRAKEN_API_KEY")
    kraken_api_secret: str = Field(default="", alias="KRAKEN_API_SECRET")
    kraken_sandbox: bool = Field(default=True, alias="KRAKEN_SANDBOX")

    # ── AI / Anthropic ───────────────────────────────────
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    ai_model: str = Field(default="claude-sonnet-4-6", alias="AI_MODEL")
    ai_max_tokens: int = Field(default=4096, alias="AI_MAX_TOKENS")
    ai_daily_token_budget: int = Field(default=100_000, alias="AI_DAILY_TOKEN_BUDGET")

    # ── JWT ──────────────────────────────────────────────
    jwt_secret_key: str = Field(default="CHANGE_ME_IN_PRODUCTION_MIN_32_CHARS", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(default=30, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")

    # ── Risk Defaults ────────────────────────────────────
    risk_max_position_size_usd: float = Field(default=10_000.0, alias="RISK_MAX_POSITION_SIZE_USD")
    risk_max_daily_loss_usd: float = Field(default=500.0, alias="RISK_MAX_DAILY_LOSS_USD")
    risk_max_open_positions: int = Field(default=10, alias="RISK_MAX_OPEN_POSITIONS")

    @field_validator("trading_mode")
    @classmethod
    def validate_trading_mode(cls, v: str) -> str:
        allowed = {"paper", "live"}
        if v not in allowed:
            raise ValueError(f"TRADING_MODE must be one of {allowed}, got: {v!r}")
        return v

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_live_trading(self) -> bool:
        return self.trading_mode == "live"


settings = Settings()
