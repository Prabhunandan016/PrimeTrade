"""Custom exceptions used by the trading bot."""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""


class ConfigurationError(TradingBotError):
    """Raised when required configuration is missing or invalid."""


class ValidationError(TradingBotError):
    """Raised when user input fails validation."""


class APIError(TradingBotError):
    """Raised for Binance API-level errors."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


class NetworkError(TradingBotError):
    """Raised for network or timeout related issues."""
