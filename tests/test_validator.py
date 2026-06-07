"""
tests/test_validator.py — Unit tests for the validation layer

Run with:  python -m pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from trader.validator import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_order_params,
    ValidationError,
)


# ── Symbol ────────────────────────────────────────────────────

class TestValidateSymbol:
    def test_valid_symbol(self):
        assert validate_symbol("btcusdt") == "BTCUSDT"

    def test_strips_whitespace(self):
        assert validate_symbol("  ETHUSDT  ") == "ETHUSDT"

    def test_empty_raises(self):
        with pytest.raises(ValidationError):
            validate_symbol("")

    def test_numeric_raises(self):
        with pytest.raises(ValidationError):
            validate_symbol("BTC123")

    def test_too_short_raises(self):
        with pytest.raises(ValidationError):
            validate_symbol("BTC")


# ── Side ──────────────────────────────────────────────────────

class TestValidateSide:
    def test_buy(self):
        assert validate_side("buy") == "BUY"

    def test_sell(self):
        assert validate_side("SELL") == "SELL"

    def test_invalid_raises(self):
        with pytest.raises(ValidationError):
            validate_side("HOLD")


# ── Order type ────────────────────────────────────────────────

class TestValidateOrderType:
    def test_market(self):
        assert validate_order_type("market") == "MARKET"

    def test_limit(self):
        assert validate_order_type("LIMIT") == "LIMIT"

    def test_stop_loss_raises(self):
        with pytest.raises(ValidationError):
            validate_order_type("STOP_LOSS")


# ── Quantity ──────────────────────────────────────────────────

class TestValidateQuantity:
    def test_valid_float(self):
        assert validate_quantity(0.001) == pytest.approx(0.001)

    def test_valid_string(self):
        assert validate_quantity("1.5") == pytest.approx(1.5)

    def test_zero_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity(0)

    def test_negative_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity(-1)

    def test_non_numeric_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity("lots")


# ── Price ─────────────────────────────────────────────────────

class TestValidatePrice:
    def test_valid(self):
        assert validate_price(50000.0) == pytest.approx(50000.0)

    def test_zero_raises(self):
        with pytest.raises(ValidationError):
            validate_price(0)

    def test_negative_raises(self):
        with pytest.raises(ValidationError):
            validate_price(-100)


# ── Full param validation ─────────────────────────────────────

class TestValidateOrderParams:
    def test_market_order(self):
        params = validate_order_params("BTCUSDT", "buy", "market", 0.001)
        assert params["type"] == "MARKET"
        assert "price" not in params

    def test_limit_order(self):
        params = validate_order_params("ETHUSDT", "sell", "limit", 1.0, price=2000, time_in_force="GTC")
        assert params["type"] == "LIMIT"
        assert params["price"] == pytest.approx(2000.0)
        assert params["timeInForce"] == "GTC"

    def test_limit_without_price_raises(self):
        with pytest.raises(ValidationError, match="price"):
            validate_order_params("BTCUSDT", "buy", "limit", 0.001)

    def test_default_time_in_force(self):
        params = validate_order_params("BTCUSDT", "buy", "limit", 0.001, price=50000)
        assert params["timeInForce"] == "GTC"
