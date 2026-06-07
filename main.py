#!/usr/bin/env python3
"""
main.py — Binance Trading Bot CLI
──────────────────────────────────
Usage examples
  python main.py ping
  python main.py price BTCUSDT
  python main.py book  BTCUSDT --depth 10
  python main.py balance
  python main.py buy  BTCUSDT --type market --qty 0.001
  python main.py sell BTCUSDT --type limit  --qty 0.001 --price 50000
  python main.py orders
  python main.py history BTCUSDT --limit 20
  python main.py cancel  BTCUSDT --order-id 123456
"""

import argparse
import sys

from colorama import Fore, Style, init

import config
from trader.client import BinanceClient
from trader.orders import OrderManager
from trader.logger import get_logger

init(autoreset=True)
logger = get_logger("main")

# ── Banner ────────────────────────────────────────────────────

BANNER = f"""
{Fore.YELLOW}╔══════════════════════════════════════════════╗
║     Binance Trading Bot  ·  CLI v1.0         ║
║     Environment : {config.TRADING_ENV.upper():<26}║
╚══════════════════════════════════════════════╝{Style.RESET_ALL}
"""


# ── CLI definition ────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Testnet Trading CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ping
    sub.add_parser("ping", help="Test API connectivity")

    # price <symbol>
    p_price = sub.add_parser("price", help="Get current price + 24h stats")
    p_price.add_argument("symbol", help="Trading pair (e.g. BTCUSDT)")

    # book <symbol>
    p_book = sub.add_parser("book", help="Show order book (bids/asks)")
    p_book.add_argument("symbol")
    p_book.add_argument("--depth", type=int, default=5, help="Number of levels (default 5)")

    # balance
    sub.add_parser("balance", help="Show account balances")

    # buy <symbol>
    p_buy = sub.add_parser("buy", help="Place a BUY order")
    p_buy.add_argument("symbol")
    p_buy.add_argument("--type",  dest="order_type", choices=["market", "limit"],
                       required=True, help="Order type")
    p_buy.add_argument("--qty",   type=float, required=True, help="Quantity to buy")
    p_buy.add_argument("--price", type=float, help="Limit price (required for limit orders)")
    p_buy.add_argument("--tif",   default="GTC", help="Time-in-force: GTC/IOC/FOK (default GTC)")

    # sell <symbol>
    p_sell = sub.add_parser("sell", help="Place a SELL order")
    p_sell.add_argument("symbol")
    p_sell.add_argument("--type",  dest="order_type", choices=["market", "limit"],
                        required=True, help="Order type")
    p_sell.add_argument("--qty",   type=float, required=True, help="Quantity to sell")
    p_sell.add_argument("--price", type=float, help="Limit price (required for limit orders)")
    p_sell.add_argument("--tif",   default="GTC")

    # orders
    p_orders = sub.add_parser("orders", help="List open orders")
    p_orders.add_argument("--symbol", default=None, help="Filter by symbol (optional)")

    # history <symbol>
    p_hist = sub.add_parser("history", help="Show recent order history for a symbol")
    p_hist.add_argument("symbol")
    p_hist.add_argument("--limit", type=int, default=10, help="Number of records (default 10)")

    # cancel <symbol>
    p_cancel = sub.add_parser("cancel", help="Cancel an open order")
    p_cancel.add_argument("symbol")
    p_cancel.add_argument("--order-id", type=int, required=True, dest="order_id")

    return parser


# ── Command handlers ──────────────────────────────────────────

def cmd_ping(client: BinanceClient, _args):
    ok = client.ping()
    if ok:
        print(f"{Fore.GREEN}✓ Connected to Binance API ({config.TRADING_ENV}){Style.RESET_ALL}")
        ms = client.server_time()
        print(f"  Server time: {ms} ms")
    else:
        print(f"{Fore.RED}✗ Could not reach Binance API.{Style.RESET_ALL}")
    logger.info("Ping result: %s", "OK" if ok else "FAILED")


def cmd_price(om: OrderManager, args):
    om.show_price(args.symbol)


def cmd_book(om: OrderManager, args):
    om.show_order_book(args.symbol, args.depth)


def cmd_balance(om: OrderManager, _args):
    om.show_balances()


def cmd_buy(om: OrderManager, args):
    if args.order_type == "market":
        om.place_market_order(args.symbol, "BUY", args.qty)
    else:
        if args.price is None:
            print(f"{Fore.RED}✗ --price is required for limit orders.{Style.RESET_ALL}")
            sys.exit(1)
        om.place_limit_order(args.symbol, "BUY", args.qty, args.price, args.tif)


def cmd_sell(om: OrderManager, args):
    if args.order_type == "market":
        om.place_market_order(args.symbol, "SELL", args.qty)
    else:
        if args.price is None:
            print(f"{Fore.RED}✗ --price is required for limit orders.{Style.RESET_ALL}")
            sys.exit(1)
        om.place_limit_order(args.symbol, "SELL", args.qty, args.price, args.tif)


def cmd_orders(om: OrderManager, args):
    om.show_open_orders(args.symbol)


def cmd_history(om: OrderManager, args):
    om.show_order_history(args.symbol, args.limit)


def cmd_cancel(om: OrderManager, args):
    om.cancel_order(args.symbol, args.order_id)


# ── Entry point ───────────────────────────────────────────────

HANDLERS = {
    "ping":    (True,  cmd_ping),
    "price":   (False, cmd_price),
    "book":    (False, cmd_book),
    "balance": (False, cmd_balance),
    "buy":     (False, cmd_buy),
    "sell":    (False, cmd_sell),
    "orders":  (False, cmd_orders),
    "history": (False, cmd_history),
    "cancel":  (False, cmd_cancel),
}


def main():
    print(BANNER)
    parser = build_parser()
    args   = parser.parse_args()

    client = BinanceClient()
    om     = OrderManager(client)

    use_client, handler = HANDLERS[args.command]
    try:
        handler(client if use_client else om, args)
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Interrupted by user.{Style.RESET_ALL}")
        logger.info("Session ended by user (KeyboardInterrupt).")
        sys.exit(0)
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print(f"{Fore.RED}Unexpected error: {exc}{Style.RESET_ALL}")
        sys.exit(1)


if __name__ == "__main__":
    main()
