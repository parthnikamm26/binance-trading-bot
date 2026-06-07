# 📈 Binance Trading Bot — CLI

A production-style trading automation project built for the **Binance Testnet**. Features end-to-end order placement via a typed CLI, HMAC-signed API requests, input validation, structured logging, and clean error handling.

> ⚠️ **Defaults to Testnet** — no real money is at risk unless you explicitly switch `TRADING_ENV=live`.

---

## ✨ Features

| Feature | Details |
|---|---|
| **CLI Trading** | `buy` / `sell` with `market` or `limit` order types |
| **Binance Testnet** | Paper-trade safely with free testnet keys |
| **HMAC-SHA256 Auth** | Every signed request is authenticated per Binance spec |
| **Input Validation** | Symbol, side, quantity, price — all validated before any API call |
| **Structured Logging** | Colour console output + full `logs/trading_bot.log` audit trail |
| **Retry Logic** | Auto-retry on transient 5xx errors with exponential back-off |
| **Order Book** | View live bids/asks before placing orders |
| **Account Balances** | Fetch and display non-zero balances |
| **Order History** | Review past orders per symbol |
| **Cancel Orders** | Cancel any open limit order by ID |

---

## 🚀 Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/binance-trading-bot.git
cd binance-trading-bot
pip install -r requirements.txt
```

### 2. Get free Testnet API keys

1. Go to **[https://testnet.binance.vision/](https://testnet.binance.vision/)**
2. Log in with GitHub
3. Click **"Generate HMAC_SHA256 Key"**
4. Copy your API Key and Secret Key

### 3. Set up credentials

```bash
cp .env.example .env
# Edit .env and paste your testnet keys
```

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_SECRET_KEY=your_testnet_secret_key_here
TRADING_ENV=testnet
```

---

## 🖥️ CLI Usage

```bash
python main.py <command> [options]
```

### Check connectivity
```bash
python main.py ping
```

### Get price & 24h stats
```bash
python main.py price BTCUSDT
```

### View order book
```bash
python main.py book BTCUSDT --depth 10
```

### Check account balance
```bash
python main.py balance
```

### Place a MARKET buy
```bash
python main.py buy BTCUSDT --type market --qty 0.001
```

### Place a LIMIT sell
```bash
python main.py sell BTCUSDT --type limit --qty 0.001 --price 100000 --tif GTC
```

### View open orders
```bash
python main.py orders
python main.py orders --symbol BTCUSDT
```

### View order history
```bash
python main.py history BTCUSDT --limit 20
```

### Cancel an order
```bash
python main.py cancel BTCUSDT --order-id 123456
```

---

## 🗂️ Project Structure

```
binance-trading-bot/
├── main.py              # CLI entry point (argparse)
├── config.py            # Centralised config & environment
├── requirements.txt
├── .env.example         # Template for credentials
├── trader/
│   ├── client.py        # Binance REST client (signing, retries, errors)
│   ├── orders.py        # High-level order management + display
│   ├── validator.py     # Input validation (pre-API guard)
│   └── logger.py        # Colour console + file logging
└── logs/
    └── trading_bot.log  # Full audit log (created at runtime)
```

---

## 🏗️ Architecture

```
CLI (main.py)
     │
     ▼
OrderManager (orders.py)          ← validates, formats, logs
     │
     ▼
BinanceClient (client.py)         ← signs, retries, raises typed errors
     │
     ▼
Binance Testnet REST API v3
```

**Data flow for a BUY order:**
1. CLI parses `buy BTCUSDT --type limit --qty 0.001 --price 50000`
2. `OrderManager.place_limit_order()` calls `validate_order_params()` — raises `ValidationError` early if anything is wrong
3. Validated params passed to `BinanceClient.place_order()`
4. Client adds UNIX timestamp + HMAC-SHA256 signature
5. POST to `https://testnet.binance.vision/api/v3/order`
6. Response printed as a formatted table; every step logged to file

---

## 🧱 Key Design Decisions

- **Validation before API** — `validator.py` catches bad input cheaply, before any network call
- **Layered errors** — `ValidationError` (user mistake) vs `BinanceAPIError` (API rejection) are distinct
- **Signed vs unsigned** — `_get(..., signed=True)` automatically appends timestamp + signature; public endpoints skip signing
- **Session-level retries** — `urllib3.Retry` handles transient 5xx without user-visible crashes
- **Env-based config** — switching from testnet → live is a single env-var change

---

## 📋 Requirements

- Python 3.10+
- `requests`, `python-dotenv`, `colorama`, `tabulate`

---

## 🔒 Security Notes

- **Never commit your `.env` file** — it's in `.gitignore`
- The bot defaults to `TRADING_ENV=testnet` — live trading requires an explicit override
- API keys are read from env vars, never hardcoded

---

## 📜 License

MIT — free to use, modify, and build on.
