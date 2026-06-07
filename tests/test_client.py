"""
tests/test_client.py — Unit tests for BinanceClient using mocked HTTP

No real API keys or network access needed.
Run with:  python -m pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import patch, MagicMock
import pytest

from trader.client import BinanceClient, BinanceAPIError


def _mock_response(json_data, status_code=200):
    """Build a fake requests.Response object."""
    mock = MagicMock()
    mock.status_code = status_code
    mock.ok = (status_code < 400)
    mock.json.return_value = json_data
    mock.text = str(json_data)
    return mock


@pytest.fixture
def client():
    """BinanceClient with dummy credentials (no real calls)."""
    with patch.dict(os.environ, {
        "BINANCE_API_KEY": "test_key",
        "BINANCE_SECRET_KEY": "test_secret",
        "TRADING_ENV": "testnet",
    }):
        return BinanceClient()


# ── ping ──────────────────────────────────────────────────────

class TestPing:
    def test_ping_success(self, client):
        with patch.object(client._session, "get",
                          return_value=_mock_response({})):
            assert client.ping() is True

    def test_ping_failure(self, client):
        with patch.object(client._session, "get", side_effect=Exception("timeout")):
            assert client.ping() is False


# ── get_price ─────────────────────────────────────────────────

class TestGetPrice:
    def test_returns_float(self, client):
        with patch.object(client._session, "get",
                          return_value=_mock_response({"symbol": "BTCUSDT", "price": "65432.10"})):
            price = client.get_price("BTCUSDT")
            assert isinstance(price, float)
            assert price == pytest.approx(65432.10)

    def test_api_error_propagates(self, client):
        error_payload = {"code": -1121, "msg": "Invalid symbol."}
        with patch.object(client._session, "get",
                          return_value=_mock_response(error_payload, status_code=400)):
            with pytest.raises(BinanceAPIError) as exc_info:
                client.get_price("INVALID")
            assert exc_info.value.code == -1121


# ── get_account ───────────────────────────────────────────────

class TestGetAccount:
    def test_returns_balances(self, client):
        fake_account = {
            "balances": [
                {"asset": "BTC",  "free": "0.5",  "locked": "0.0"},
                {"asset": "USDT", "free": "1000", "locked": "0.0"},
            ]
        }
        with patch.object(client._session, "get",
                          return_value=_mock_response(fake_account)):
            result = client.get_account()
            assert len(result["balances"]) == 2
            assert result["balances"][0]["asset"] == "BTC"


# ── place_order ───────────────────────────────────────────────

class TestPlaceOrder:
    def test_market_order_success(self, client):
        fake_result = {
            "orderId": 99,
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "origQty": "0.001",
            "price": "0.00000000",
            "status": "FILLED",
        }
        with patch.object(client._session, "post",
                          return_value=_mock_response(fake_result)):
            result = client.place_order(
                symbol="BTCUSDT", side="BUY",
                type="MARKET", quantity=0.001,
            )
            assert result["orderId"] == 99
            assert result["status"] == "FILLED"

    def test_insufficient_balance_raises(self, client):
        error_payload = {"code": -2010, "msg": "Account has insufficient balance."}
        with patch.object(client._session, "post",
                          return_value=_mock_response(error_payload, status_code=400)):
            with pytest.raises(BinanceAPIError) as exc_info:
                client.place_order(
                    symbol="BTCUSDT", side="BUY",
                    type="MARKET", quantity=999999,
                )
            assert exc_info.value.code == -2010


# ── cancel_order ──────────────────────────────────────────────

class TestCancelOrder:
    def test_cancel_success(self, client):
        fake_result = {
            "orderId": 42,
            "symbol": "BTCUSDT",
            "status": "CANCELED",
        }
        with patch.object(client._session, "delete",
                          return_value=_mock_response(fake_result)):
            result = client.cancel_order("BTCUSDT", 42)
            assert result["status"] == "CANCELED"
