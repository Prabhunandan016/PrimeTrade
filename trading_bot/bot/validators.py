"""Input validators for CLI and order placement."""

from __future__ import annotations

import re

from .exceptions import ValidationError

VALID_SIDES = {"BUY", "SELL"}
VALID_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def validate_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not normalized:
        raise ValidationError("Symbol is required.")
    if not SYMBOL_PATTERN.match(normalized):
        raise ValidationError(
            "Invalid symbol format. Example valid symbol: BTCUSDT."
        )
    return normalized


def validate_side(side: str) -> str:
    normalized = side.strip().upper()
    if normalized not in VALID_SIDES:
        raise ValidationError("Invalid side. Allowed values: BUY, SELL.")
    return normalized


def validate_order_type(order_type: str) -> str:
    normalized = order_type.strip().upper()
    if normalized not in VALID_TYPES:
        raise ValidationError(
            "Invalid order type. Allowed values: MARKET, LIMIT, STOP_LIMIT."
        )
    return normalized


def validate_quantity(quantity: float) -> float:
    if quantity is None:
        raise ValidationError("Quantity is required.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price: float | None, field_name: str = "Price") -> float:
    if price is None:
        raise ValidationError(f"{field_name} is required for this order type.")
    if price <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return price


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> tuple[str, str, str, float, float | None, float | None]:
    normalized_symbol = validate_symbol(symbol)
    normalized_side = validate_side(side)
    normalized_type = validate_order_type(order_type)
    normalized_qty = validate_quantity(quantity)

    normalized_price = None
    normalized_stop_price = None

    if normalized_type == "LIMIT":
        normalized_price = validate_price(price, field_name="Price")

    if normalized_type == "STOP_LIMIT":
        normalized_price = validate_price(price, field_name="Limit price")
        normalized_stop_price = validate_price(stop_price, field_name="Stop price")

    return (
        normalized_symbol,
        normalized_side,
        normalized_type,
        normalized_qty,
        normalized_price,
        normalized_stop_price,
    )
