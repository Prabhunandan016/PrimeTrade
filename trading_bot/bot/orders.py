"""Order services for market, limit, and stop-limit orders."""

from __future__ import annotations

from typing import Any

from .client import BinanceFuturesClient


class OrderService:
    """High-level order placement methods."""

    def __init__(self, client: BinanceFuturesClient) -> None:
        self.client = client

    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
            "newOrderRespType": "RESULT",
        }
        return self.client.place_order(params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
            "newOrderRespType": "RESULT",
        }
        return self.client.place_order(params)

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
            "workingType": "MARK_PRICE",
            "newOrderRespType": "RESULT",
        }
        return self.client.place_order(params)
