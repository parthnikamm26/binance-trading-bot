"""
trader/orders.py — High-level order management on top of BinanceClient

This layer:
  • Calls the validator before touching the API
  • Formats API responses into human-readable tables
  • Logs every action with enough detail to audit later
"""

from tabulate import tabulate
from colorama import Fore, Style

from trader.client import BinanceClient, BinanceAPIError
from trader.validator import validate_order_params, ValidationError
from trader.logger import get_logger

logger = get_logger("orders")


def _fmt_balance(asset: str, free: str, locked: str) -> list:
    return [asset, float(free), float(locked), float(free) + float(locked)]


def _status_colour(status: str) -> str:
    colours = {
        "FILLED":            Fore.GREEN,
        "NEW":               Fore.CYAN,
        "CANCELED":          Fore.YELLOW,
        "PARTIALLY_FILLED":  Fore.BLUE,
        "REJECTED":          Fore.RED,
    }
    return colours.get(status, "") + status + Style.RESET_ALL


class OrderManager:
    """Provides clean order-management operations with validation + logging."""

    def __init__(self, client: BinanceClient):
        self.client = client

    # ── Market data ───────────────────────────────────────────

    def show_price(self, symbol: str):
        """Print the current price and 24-h stats for a symbol."""
        try:
            ticker = self.client.get_ticker_24h(symbol.upper())
        except BinanceAPIError as exc:
            logger.error("Failed to fetch price for %s: %s", symbol, exc)
            return

        rows = [
            ["Symbol",          ticker["symbol"]],
            ["Last Price",      f"{float(ticker['lastPrice']):,.4f} USDT"],
            ["24h Change",      f"{ticker['priceChangePercent']}%"],
            ["24h High",        f"{float(ticker['highPrice']):,.4f}"],
            ["24h Low",         f"{float(ticker['lowPrice']):,.4f}"],
            ["24h Volume",      f"{float(ticker['volume']):,.2f}"],
        ]
        print(f"\n{Fore.CYAN}{'─' * 40}{Style.RESET_ALL}")
        print(tabulate(rows, tablefmt="rounded_outline"))
        logger.info("Price fetched for %s: %s", symbol, ticker["lastPrice"])

    def show_order_book(self, symbol: str, depth: int = 5):
        """Print top bids and asks."""
        try:
            book = self.client.get_order_book(symbol.upper(), depth)
        except BinanceAPIError as exc:
            logger.error("Order book error: %s", exc)
            return

        bids = [[f"{float(p):,.4f}", float(q)] for p, q in book["bids"]]
        asks = [[f"{float(p):,.4f}", float(q)] for p, q in book["asks"]]

        print(f"\n{Fore.GREEN}  BIDS (buyers){Style.RESET_ALL}")
        print(tabulate(bids, headers=["Price", "Qty"], tablefmt="rounded_outline"))
        print(f"\n{Fore.RED}  ASKS (sellers){Style.RESET_ALL}")
        print(tabulate(asks, headers=["Price", "Qty"], tablefmt="rounded_outline"))

    # ── Account ───────────────────────────────────────────────

    def show_balances(self, hide_zero: bool = True):
        """Print account balances, optionally hiding zero balances."""
        try:
            account = self.client.get_account()
        except BinanceAPIError as exc:
            logger.error("Account fetch failed: %s", exc)
            return

        balances = account.get("balances", [])
        rows = [
            _fmt_balance(b["asset"], b["free"], b["locked"])
            for b in balances
            if not hide_zero or float(b["free"]) + float(b["locked"]) > 0
        ]

        if not rows:
            print(f"{Fore.YELLOW}No non-zero balances found.{Style.RESET_ALL}")
            return

        print(f"\n{Fore.CYAN}Account Balances{Style.RESET_ALL}")
        print(tabulate(rows, headers=["Asset", "Free", "Locked", "Total"],
                       tablefmt="rounded_outline", floatfmt=".6f"))
        logger.info("Balances displayed (%d assets)", len(rows))

    # ── Orders ────────────────────────────────────────────────

    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict | None:
        """Validate and place a MARKET order."""
        try:
            params = validate_order_params(symbol, side, "MARKET", quantity)
        except ValidationError as exc:
            logger.error("Validation failed: %s", exc)
            print(f"{Fore.RED}✗ {exc}{Style.RESET_ALL}")
            return None

        logger.info("Placing MARKET %s %s qty=%s", params["side"], params["symbol"], params["quantity"])
        try:
            result = self.client.place_order(**params)
        except BinanceAPIError as exc:
            logger.error("Order rejected by Binance: %s", exc)
            print(f"{Fore.RED}✗ Binance rejected the order: {exc}{Style.RESET_ALL}")
            return None

        self._print_order_result(result)
        return result

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC",
    ) -> dict | None:
        """Validate and place a LIMIT order."""
        try:
            params = validate_order_params(symbol, side, "LIMIT", quantity, price, time_in_force)
        except ValidationError as exc:
            logger.error("Validation failed: %s", exc)
            print(f"{Fore.RED}✗ {exc}{Style.RESET_ALL}")
            return None

        logger.info(
            "Placing LIMIT %s %s qty=%s price=%s tif=%s",
            params["side"], params["symbol"], params["quantity"],
            params["price"], params["timeInForce"],
        )
        try:
            result = self.client.place_order(**params)
        except BinanceAPIError as exc:
            logger.error("Order rejected by Binance: %s", exc)
            print(f"{Fore.RED}✗ Binance rejected the order: {exc}{Style.RESET_ALL}")
            return None

        self._print_order_result(result)
        return result

    def cancel_order(self, symbol: str, order_id: int):
        """Cancel an open order by ID."""
        try:
            result = self.client.cancel_order(symbol.upper(), order_id)
            print(f"{Fore.YELLOW}✓ Order {order_id} cancelled.{Style.RESET_ALL}")
            logger.info("Cancelled order %s for %s", order_id, symbol)
            return result
        except BinanceAPIError as exc:
            logger.error("Cancel failed: %s", exc)
            print(f"{Fore.RED}✗ Cancel failed: {exc}{Style.RESET_ALL}")

    def show_open_orders(self, symbol: str | None = None):
        """List all open orders."""
        try:
            orders = self.client.get_open_orders(symbol)
        except BinanceAPIError as exc:
            logger.error("Failed to fetch open orders: %s", exc)
            return

        if not orders:
            print(f"{Fore.YELLOW}No open orders.{Style.RESET_ALL}")
            return

        rows = [
            [
                o["orderId"],
                o["symbol"],
                o["side"],
                o["type"],
                float(o["origQty"]),
                float(o["price"]),
                _status_colour(o["status"]),
            ]
            for o in orders
        ]
        headers = ["ID", "Symbol", "Side", "Type", "Qty", "Price", "Status"]
        print(f"\n{Fore.CYAN}Open Orders{Style.RESET_ALL}")
        print(tabulate(rows, headers=headers, tablefmt="rounded_outline"))

    def show_order_history(self, symbol: str, limit: int = 10):
        """Show recent order history for a symbol."""
        try:
            orders = self.client.get_order_history(symbol.upper(), limit)
        except BinanceAPIError as exc:
            logger.error("History fetch failed: %s", exc)
            return

        if not orders:
            print(f"{Fore.YELLOW}No order history for {symbol}.{Style.RESET_ALL}")
            return

        rows = [
            [
                o["orderId"],
                o["side"],
                o["type"],
                float(o["origQty"]),
                float(o["price"]) if o["price"] != "0.00000000" else "MARKET",
                float(o["executedQty"]),
                _status_colour(o["status"]),
            ]
            for o in orders
        ]
        headers = ["ID", "Side", "Type", "Qty", "Price", "Filled", "Status"]
        print(f"\n{Fore.CYAN}Order History — {symbol}{Style.RESET_ALL}")
        print(tabulate(rows, headers=headers, tablefmt="rounded_outline"))

    # ── Helpers ───────────────────────────────────────────────

    def _print_order_result(self, result: dict):
        colour = Fore.GREEN if result.get("status") == "FILLED" else Fore.CYAN
        rows = [
            ["Order ID",   result.get("orderId")],
            ["Symbol",     result.get("symbol")],
            ["Side",       result.get("side")],
            ["Type",       result.get("type")],
            ["Qty",        result.get("origQty")],
            ["Price",      result.get("price", "MARKET")],
            ["Status",     _status_colour(result.get("status", ""))],
        ]
        print(f"\n{colour}✓ Order placed successfully!{Style.RESET_ALL}")
        print(tabulate(rows, tablefmt="rounded_outline"))
        logger.info(
            "Order result: id=%s symbol=%s side=%s status=%s",
            result.get("orderId"), result.get("symbol"),
            result.get("side"), result.get("status"),
        )
