"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from bot.exceptions import ConfigurationError

load_dotenv()

BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "").strip()
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "").strip()
BINANCE_BASE_URL = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com").strip()
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))
RECV_WINDOW = int(os.getenv("RECV_WINDOW", "5000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper().strip()


def validate_config() -> None:
    if not BINANCE_API_KEY:
        raise ConfigurationError("Missing BINANCE_API_KEY in environment.")
    if not BINANCE_API_SECRET:
        raise ConfigurationError("Missing BINANCE_API_SECRET in environment.")
