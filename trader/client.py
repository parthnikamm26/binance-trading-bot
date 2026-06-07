"""
trader/client.py — Authenticated Binance REST client (Testnet + Live)

Handles:
  • HMAC-SHA256 request signing
  • Retries with exponential back-off
  • Unified error parsing from Binance JSON responses
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import config
from trader.logger import get_logger

logger = get_logger("client")


class BinanceAPIError(Exception):
    """Wraps Binance API error responses."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


def _build_session() -> requests.Session:
    """Session with automatic retries on transient network errors."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET", "POST", "DELETE"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    return session


class BinanceClient:
    """Low-level wrapper around Binance REST API v3."""

    def __init__(self):
        if not config.API_KEY or not config.SECRET_KEY:
            logger.warning(
                "API_KEY / SECRET_KEY not set. "
                "Only public endpoints will work. "
                "Copy .env.example → .env and fill in your testnet keys."
            )
        self._session = _build_session()
        self._base = config.BASE_URL
        self._api_key = config.API_KEY
        self._secret = config.SECRET_KEY.encode()
        logger.debug("BinanceClient initialised (env=%s, base=%s)", config.TRADING_ENV, self._base)

    # ── Internal helpers ──────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        """Append server timestamp + HMAC signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(self._secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _headers(self) -> dict:
        return {"X-MBX-APIKEY": self._api_key}

    def _raise_for_binance_error(self, data: dict):
        """Translate Binance error JSON into BinanceAPIError."""
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

    def _get(self, endpoint: str, params: dict | None = None, signed: bool = False) -> dict | list:
        params = params or {}
        if signed:
            params = self._sign(params)
        url = f"{self._base}/{endpoint}"
        logger.debug("GET %s params=%s", url, params)
        try:
            resp = self._session.get(
                url, params=params,
                headers=self._headers(),
                timeout=config.REQUEST_TIMEOUT,
            )
        except requests.exceptions.ConnectionError:
            raise BinanceAPIError(-1, "Network error — check your internet connection or VPN.")
        except requests.exceptions.Timeout:
            raise BinanceAPIError(-2, f"Request timed out after {config.REQUEST_TIMEOUT}s.")

        # Parse JSON safely — some endpoints (e.g. /ping) return empty body {}
        try:
            data = resp.json()
        except requests.exceptions.JSONDecodeError:
            if not resp.ok:
                raise BinanceAPIError(resp.status_code, f"HTTP {resp.status_code}: {resp.text[:200]}")
            data = {}

        if not resp.ok:
            self._raise_for_binance_error(data)
            raise BinanceAPIError(resp.status_code, resp.text[:200])

        self._raise_for_binance_error(data)
        return data

    def _post(self, endpoint: str, params: dict | None = None) -> dict:
        params = self._sign(params or {})
        url = f"{self._base}/{endpoint}"
        logger.debug("POST %s params=%s", url, params)
        try:
            resp = self._session.post(
                url, params=params,
                headers=self._headers(),
                timeout=config.REQUEST_TIMEOUT,
            )
        except requests.exceptions.ConnectionError:
            raise BinanceAPIError(-1, "Network error — check your internet connection or VPN.")
        except requests.exceptions.Timeout:
            raise BinanceAPIError(-2, f"Request timed out after {config.REQUEST_TIMEOUT}s.")

        try:
            data = resp.json()
        except requests.exceptions.JSONDecodeError:
            raise BinanceAPIError(resp.status_code, f"HTTP {resp.status_code}: {resp.text[:200]}")

        if not resp.ok:
            self._raise_for_binance_error(data)
            raise BinanceAPIError(resp.status_code, resp.text[:200])

        self._raise_for_binance_error(data)
        return data

    def _delete(self, endpoint: str, params: dict | None = None) -> dict:
        params = self._sign(params or {})
        url = f"{self._base}/{endpoint}"
        logger.debug("DELETE %s params=%s", url, params)
        try:
            resp = self._session.delete(
                url, params=params,
                headers=self._headers(),
                timeout=config.REQUEST_TIMEOUT,
            )
        except requests.exceptions.ConnectionError:
            raise BinanceAPIError(-1, "Network error.")
        except requests.exceptions.Timeout:
            raise BinanceAPIError(-2, f"Request timed out after {config.REQUEST_TIMEOUT}s.")

        try:
            data = resp.json()
        except requests.exceptions.JSONDecodeError:
            raise BinanceAPIError(resp.status_code, f"HTTP {resp.status_code}: {resp.text[:200]}")

        if not resp.ok:
            self._raise_for_binance_error(data)
            raise BinanceAPIError(resp.status_code, resp.text[:200])

        self._raise_for_binance_error(data)
        return data

    # ── Public API ────────────────────────────────────────────

    def ping(self) -> bool:
        """Test connectivity to Binance API."""
        try:
            self._get("ping")
            return True
        except (BinanceAPIError, Exception):
            return False

    def server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._get("time")
        return data["serverTime"]

    def get_price(self, symbol: str) -> float:
        """Latest price for a symbol."""
        data = self._get("ticker/price", {"symbol": symbol})
        return float(data["price"])

    def get_ticker_24h(self, symbol: str) -> dict:
        """24-hour rolling window stats."""
        return self._get("ticker/24hr", {"symbol": symbol})

    def get_account(self) -> dict:
        """Fetch account info (balances, permissions)."""
        return self._get("account", signed=True)

    def get_open_orders(self, symbol: str | None = None) -> list:
        """Fetch all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._get("openOrders", params, signed=True)

    def get_order_history(self, symbol: str, limit: int = 10) -> list:
        """Fetch recent completed/cancelled orders for a symbol."""
        return self._get("allOrders", {"symbol": symbol, "limit": limit}, signed=True)

    def place_order(self, **kwargs) -> dict:
        """Place a new order. kwargs map directly to Binance API params."""
        return self._post("order", kwargs)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order by ID."""
        return self._delete("order", {"symbol": symbol, "orderId": order_id})

    def get_order_book(self, symbol: str, limit: int = 5) -> dict:
        """Fetch top-N bids and asks."""
        return self._get("depth", {"symbol": symbol, "limit": limit})
