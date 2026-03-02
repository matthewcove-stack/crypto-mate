"""Paper Trading Engine — simulates order fills without touching the exchange.

Paper fills use the live market price fetched from Redis cache (or exchange
REST as fallback). They produce the same Order/Position DB records as live
trades, enabling identical backtesting calibration.

Fee model: Kraken taker 0.40% (all paper fills assumed to be taker).
"""
from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

from app.core.logging import get_logger
from app.core.redis import get_redis
from app.models.order import Order
from app.schemas.order import PlaceOrderRequest

logger = get_logger(__name__)

# Kraken taker fee
_TAKER_FEE_PCT = Decimal("0.004")  # 0.40%


class PaperTradingEngine:
    """
    Simulates order fills for paper trading mode.
    Returns a fully-filled Order object — caller persists it.
    """

    async def fill(
        self,
        request: PlaceOrderRequest,
        exchange: str = "kraken",
    ) -> Order:
        """
        Simulate an immediate fill at the current market price.

        For limit orders: fills at the requested limit price (optimistic —
        assumes the market is liquid enough to fill at that price).
        For market orders: fills at the last cached price.
        """
        fill_price = await self._get_fill_price(request)
        fee = (fill_price * request.quantity * _TAKER_FEE_PCT).quantize(
            Decimal("0.00000001"), rounding=ROUND_DOWN
        )

        order = Order(
            exchange=exchange,
            symbol=request.symbol,
            side=request.side,
            order_type=request.order_type,
            status="filled",
            trading_mode="paper",
            quantity=request.quantity,
            price=request.price,
            stop_price=request.stop_price,
            filled_quantity=request.quantity,
            average_fill_price=fill_price,
            fee=fee,
            exchange_order_id=None,  # No exchange ID for paper trades
        )

        logger.info(
            "Paper fill simulated",
            symbol=request.symbol,
            side=request.side,
            quantity=float(request.quantity),
            fill_price=float(fill_price),
            fee=float(fee),
        )
        return order

    async def _get_fill_price(self, request: PlaceOrderRequest) -> Decimal:
        """
        Determine the fill price:
        - limit/stop-limit: use the specified price
        - market: fetch last price from Redis cache
        """
        if request.order_type != "market" and request.price is not None:
            return request.price

        # Market order — use Redis cached price
        try:
            redis = await get_redis()
            cached = await redis.get(f"price:{request.symbol}")
            if cached:
                return Decimal(cached)
        except Exception as e:
            logger.warning("Redis price fetch failed, using 0", error=str(e))

        # Fallback: this should not happen in production; surface clearly
        raise ValueError(
            f"Cannot determine fill price for market order on {request.symbol}: "
            "no cached price available. Ensure the WebSocket feed is running."
        )
