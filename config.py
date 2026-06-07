"""
config.py — Central configuration for Binance Trading Bot
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── API Credentials ───────────────────────────────────────────
API_KEY    = os.getenv("BINANCE_API_KEY", "")
SECRET_KEY = os.getenv("BINANCE_SECRET_KEY", "")
TRADING_ENV = os.getenv("TRADING_ENV", "testnet").lower()

# ── Base URLs ─────────────────────────────────────────────────
BASE_URLS = {
    "testnet": "https://testnet.binance.vision/api/v3",
    "live":    "https://api.binance.com/api/v3",
}
BASE_URL = BASE_URLS.get(TRADING_ENV, BASE_URLS["testnet"])

# ── Supported order types ─────────────────────────────────────
VALID_SIDES        = {"BUY", "SELL"}
VALID_ORDER_TYPES  = {"MARKET", "LIMIT"}
VALID_TIME_IN_FORCE = {"GTC", "IOC", "FOK"}

# ── Logging ───────────────────────────────────────────────────
LOG_DIR  = "logs"
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

# ── CLI Defaults ──────────────────────────────────────────────
DEFAULT_TIME_IN_FORCE = "GTC"
REQUEST_TIMEOUT       = 10   # seconds
