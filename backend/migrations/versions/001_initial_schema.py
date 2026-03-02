"""Initial schema — OHLCV hypertable and TimescaleDB setup.

Revision ID: 001
Revises:
Create Date: 2026-02-28
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # ── Enable TimescaleDB extension ──────────────────────────────────────────
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # ── OHLCV base table ─────────────────────────────────────────────────────
    op.create_table(
        "ohlcv",
        sa.Column("time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("interval", sa.Integer(), nullable=False),
        sa.Column("exchange", sa.String(20), nullable=False, server_default="kraken"),
        sa.Column("open", sa.Double(), nullable=False),
        sa.Column("high", sa.Double(), nullable=False),
        sa.Column("low", sa.Double(), nullable=False),
        sa.Column("close", sa.Double(), nullable=False),
        sa.Column("volume", sa.Double(), nullable=False),
        sa.Column("vwap", sa.Double(), nullable=True),
        sa.Column("trade_count", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("time", "symbol", "interval"),
    )
    op.create_index("idx_ohlcv_symbol_interval_time", "ohlcv", ["symbol", "interval", "time"])

    # Convert to TimescaleDB hypertable partitioned by time (1 day chunks)
    op.execute(
        "SELECT create_hypertable('ohlcv', 'time', "
        "chunk_time_interval => INTERVAL '1 day', "
        "if_not_exists => TRUE)"
    )

    # Data retention: keep raw 1m data for 30 days
    op.execute(
        "SELECT add_retention_policy('ohlcv', INTERVAL '30 days', if_not_exists => TRUE)"
    )


def downgrade() -> None:
    op.drop_index("idx_ohlcv_symbol_interval_time", table_name="ohlcv")
    op.drop_table("ohlcv")
