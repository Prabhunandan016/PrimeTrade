"""CLI entrypoint for placing Binance Futures Testnet orders."""

from __future__ import annotations

import logging
from typing import Any

import typer

from bot.client import BinanceFuturesClient
from bot.exceptions import APIError, ConfigurationError, NetworkError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import OrderService
from bot.validators import validate_order_inputs
from config import (
    BINANCE_API_KEY,
    BINANCE_API_SECRET,
    BINANCE_BASE_URL,
    LOG_LEVEL,
    RECV_WINDOW,
    REQUEST_TIMEOUT,
    validate_config,
)

app = typer.Typer(help="Binance Futures Testnet Trading Bot CLI")
logger = logging.getLogger("cli")


@app.callback()
def main() -> None:
    """Root command group for trading actions."""


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _extract_avg_price(response: dict[str, Any]) -> str:
    avg_price = _safe_float(response.get("avgPrice"))
    if avg_price and avg_price > 0:
        return f"{avg_price:.8f}".rstrip("0").rstrip(".")

    cum_quote = _safe_float(response.get("cumQuote"))
    executed_qty = _safe_float(response.get("executedQty"))
    if cum_quote and executed_qty and executed_qty > 0:
        computed = cum_quote / executed_qty
        return f"{computed:.8f}".rstrip("0").rstrip(".")

    return "N/A"


def _print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    typer.echo("--- ORDER SUMMARY ---")
    typer.echo(f"Symbol: {symbol}")
    typer.echo(f"Side: {side}")
    typer.echo(f"Type: {order_type}")
    typer.echo(f"Quantity: {quantity}")
    typer.echo(f"Price: {price if price is not None else 'N/A'}")
    if order_type == "STOP_LIMIT":
        typer.echo(f"Stop Price: {stop_price if stop_price is not None else 'N/A'}")


def _print_response(response: dict[str, Any]) -> None:
    typer.echo("\n--- RESPONSE ---")
    typer.echo(f"Order ID: {response.get('orderId', 'N/A')}")
    typer.echo(f"Status: {response.get('status', 'N/A')}")
    typer.echo(f"Executed Quantity: {response.get('executedQty', 'N/A')}")
    typer.echo(f"Average Price: {_extract_avg_price(response)}")


def _validate_leverage(leverage: int | None) -> int | None:
    if leverage is None:
        return None
    if leverage < 1 or leverage > 125:
        raise ValidationError("Leverage must be between 1 and 125.")
    return leverage


def _run_order_prechecks(
    client: BinanceFuturesClient,
    symbol: str,
    order_type: str,
    quantity: float,
    price: float | None,
    leverage: int | None,
) -> None:
    effective_price: float | None = price
    if order_type == "MARKET":
        effective_price = client.get_mark_price(symbol)

    if effective_price is None:
        return

    notional = quantity * effective_price
    min_notional = client.get_symbol_min_notional(symbol)
    if min_notional is not None and notional < min_notional:
        raise ValidationError(
            f"Order notional ({notional:.4f}) is below symbol minimum ({min_notional:.4f}). "
            "Increase quantity or price."
        )

    available_usdt = client.get_available_usdt_balance()
    applied_leverage = leverage or 1
    estimated_margin_required = notional / applied_leverage

    # Add a small buffer for fees and mark-price movement between checks and submission.
    if available_usdt < estimated_margin_required * 1.02:
        raise ValidationError(
            "Likely insufficient margin for this order. "
            f"Available USDT={available_usdt:.4f}, estimated required~{estimated_margin_required:.4f} "
            f"at {applied_leverage}x leverage."
        )


@app.command("place-order")
def place_order(
    symbol: str = typer.Option(..., help="Trading pair symbol, e.g. BTCUSDT"),
    side: str = typer.Option(..., help="Order side: BUY or SELL"),
    order_type: str = typer.Option(..., "--type", help="Order type: MARKET, LIMIT, STOP_LIMIT"),
    qty: float = typer.Option(..., "--qty", help="Order quantity, must be > 0"),
    price: float | None = typer.Option(None, help="Limit price. Required for LIMIT and STOP_LIMIT."),
    stop_price: float | None = typer.Option(
        None,
        "--stop-price",
        help="Stop trigger price. Required for STOP_LIMIT.",
    ),
    leverage: int | None = typer.Option(
        None,
        "--leverage",
        help="Optional leverage (1-125) to set for the symbol before placing order.",
    ),
) -> None:
    try:
        setup_logging(level=getattr(logging, LOG_LEVEL, logging.INFO))
        validate_config()

        validated = validate_order_inputs(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=qty,
            price=price,
            stop_price=stop_price,
        )
        v_symbol, v_side, v_type, v_qty, v_price, v_stop_price = validated
        v_leverage = _validate_leverage(leverage)

        _print_order_summary(v_symbol, v_side, v_type, v_qty, v_price, v_stop_price)
        logger.info(
            "Validated order input | symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
            v_symbol,
            v_side,
            v_type,
            v_qty,
            v_price,
            v_stop_price,
        )

        client = BinanceFuturesClient(
            api_key=BINANCE_API_KEY,
            api_secret=BINANCE_API_SECRET,
            base_url=BINANCE_BASE_URL,
            timeout=REQUEST_TIMEOUT,
            recv_window=RECV_WINDOW,
        )
        service = OrderService(client)

        if v_leverage is not None:
            leverage_response = client.set_leverage(symbol=v_symbol, leverage=v_leverage)
            logger.info(
                "Leverage updated | symbol=%s leverage=%s response=%s",
                v_symbol,
                v_leverage,
                leverage_response,
            )

        _run_order_prechecks(
            client=client,
            symbol=v_symbol,
            order_type=v_type,
            quantity=v_qty,
            price=v_price,
            leverage=v_leverage,
        )

        if v_type == "MARKET":
            response = service.place_market_order(v_symbol, v_side, v_qty)
        elif v_type == "LIMIT":
            response = service.place_limit_order(v_symbol, v_side, v_qty, v_price or 0)
        else:
            response = service.place_stop_limit_order(
                v_symbol,
                v_side,
                v_qty,
                v_price or 0,
                v_stop_price or 0,
            )

        _print_response(response)
        typer.echo("\nOrder placed successfully")

    except (ValidationError, ConfigurationError) as exc:
        logger.error("Validation/configuration error: %s", exc)
        typer.echo(f"Error: {exc}")
        typer.echo("Order failed")
        raise typer.Exit(code=1)
    except APIError as exc:
        logger.error("Binance API error: %s | code=%s", exc, getattr(exc, "code", None))
        typer.echo(f"API Error: {exc}")
        if getattr(exc, "code", None) == -2019:
            typer.echo(
                "Hint: Margin is insufficient. Add testnet futures balance, reduce quantity, "
                "or set higher leverage with --leverage."
            )
        typer.echo("Order failed")
        raise typer.Exit(code=1)
    except NetworkError as exc:
        logger.error("Network error: %s", exc)
        typer.echo(f"Network Error: {exc}")
        typer.echo("Order failed")
        raise typer.Exit(code=1)
    except Exception as exc:  # pragma: no cover
        logger.exception("Unexpected error")
        typer.echo(f"Unexpected Error: {exc}")
        typer.echo("Order failed")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
