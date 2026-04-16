"""Binance Futures Testnet HTTP client."""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .exceptions import APIError, NetworkError


class BinanceFuturesClient:
    """Simple signed client for Binance USDT-M Futures Testnet."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str,
        timeout: int = 10,
        recv_window: int = 5000,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window
        self.logger = logging.getLogger(self.__class__.__name__)
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign_params(self, params: dict[str, Any]) -> str:
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return f"{query_string}&signature={signature}"

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        params = params.copy() if params else {}
        url = f"{self.base_url}{endpoint}"

        try:
            if signed:
                params["timestamp"] = int(time.time() * 1000)
                params["recvWindow"] = self.recv_window
                signed_query = self._sign_params(params)
                final_url = f"{url}?{signed_query}"
                self.logger.info("API request %s %s", method.upper(), endpoint)
                response = self.session.request(
                    method=method.upper(),
                    url=final_url,
                    timeout=self.timeout,
                )
            else:
                self.logger.info("API request %s %s", method.upper(), endpoint)
                response = self.session.request(
                    method=method.upper(),
                    url=url,
                    params=params,
                    timeout=self.timeout,
                )
        except requests.exceptions.RequestException as exc:
            self.logger.exception("Network error while calling Binance API")
            raise NetworkError(f"Network error: {exc}") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            self.logger.error(
                "Non-JSON response | status=%s | body=%s",
                response.status_code,
                response.text,
            )
            raise APIError("Received non-JSON response from Binance API.") from exc

        if isinstance(payload, dict):
            preview = {
                "keys": list(payload.keys())[:10],
                "code": payload.get("code"),
                "msg": payload.get("msg"),
            }
        elif isinstance(payload, list):
            preview = {
                "type": "list",
                "length": len(payload),
                "first_item_keys": list(payload[0].keys())[:10] if payload else [],
            }
        else:
            preview = {"type": type(payload).__name__}

        self.logger.info(
            "API response | status=%s | preview=%s",
            response.status_code,
            preview,
        )

        if response.status_code >= 400:
            raise APIError(
                message=payload.get("msg", "Unknown Binance API error"),
                code=payload.get("code"),
            )

        return payload

    def place_order(self, params: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            method="POST",
            endpoint="/fapi/v1/order",
            params=params,
            signed=True,
        )

    def set_leverage(self, symbol: str, leverage: int) -> dict[str, Any]:
        return self._request(
            method="POST",
            endpoint="/fapi/v1/leverage",
            params={"symbol": symbol, "leverage": leverage},
            signed=True,
        )

    def get_mark_price(self, symbol: str) -> float:
        payload = self._request(
            method="GET",
            endpoint="/fapi/v1/premiumIndex",
            params={"symbol": symbol},
            signed=False,
        )
        return float(payload["markPrice"])

    def get_account_balances(self) -> list[dict[str, Any]]:
        payload = self._request(
            method="GET",
            endpoint="/fapi/v2/balance",
            signed=True,
        )
        if not isinstance(payload, list):
            raise APIError("Unexpected account balance response format.")
        return payload

    def get_available_usdt_balance(self) -> float:
        balances = self.get_account_balances()
        for item in balances:
            if item.get("asset") == "USDT":
                return float(item.get("availableBalance", 0.0))
        return 0.0

    def get_symbol_min_notional(self, symbol: str) -> float | None:
        payload = self._request(
            method="GET",
            endpoint="/fapi/v1/exchangeInfo",
            params={"symbol": symbol},
            signed=False,
        )
        symbols = payload.get("symbols", [])
        if not symbols:
            return None

        normalized_symbol = symbol.upper()
        symbol_info = next(
            (
                item
                for item in symbols
                if isinstance(item, dict) and item.get("symbol") == normalized_symbol
            ),
            None,
        )
        if not symbol_info:
            return None

        filters = symbol_info.get("filters", [])
        for f in filters:
            if f.get("filterType") == "MIN_NOTIONAL":
                raw = f.get("notional") or f.get("minNotional")
                if raw is not None:
                    return float(raw)
        return None
