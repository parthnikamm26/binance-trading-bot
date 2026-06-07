"""
trader/validator.py — Input validation before any API call is made
"""

from config import VALID_SIDES, VALID_ORDER_TYPES, VALID_TIME_IN_FORCE


class ValidationError(ValueError):
    """Raised when user-supplied trading parameters fail validation."""


def validate_symbol(symbol: str) -> str:
    """Ensure symbol is non-empty and uppercase (e.g. BTCUSDT)."""
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")
    cleaned = symbol.strip().upper()
    if not cleaned.isalpha():
        raise ValidationError(
            f"Symbol '{cleaned}' must contain only letters (e.g. BTCUSDT)."
        )
    if len(cleaned) < 5 or len(cleaned) > 12:
        raise ValidationError(
            f"Symbol '{cleaned}' length looks wrong. Expected something like BTCUSDT."
        )
    return cleaned


def validate_side(side: str) -> str:
    """Ensure order side is BUY or SELL."""
    upper = side.strip().upper()
    if upper not in VALID_SIDES:
        raise ValidationError(
            f"Side '{side}' is invalid. Choose from: {', '.join(VALID_SIDES)}."
        )
    return upper


def validate_order_type(order_type: str) -> str:
    """Ensure order type is MARKET or LIMIT."""
    upper = order_type.strip().upper()
    if upper not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type '{order_type}' is invalid. Choose from: {', '.join(VALID_ORDER_TYPES)}."
        )
    return upper


def validate_quantity(quantity: str | float) -> float:
    """Ensure quantity is a positive number."""
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {qty}.")
    return qty


def validate_price(price: str | float) -> float:
    """Ensure price is a positive number (required for LIMIT orders)."""
    try:
        p = float(price)
    except (ValueError, TypeError):
        raise ValidationError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValidationError(f"Price must be greater than 0, got {p}.")
    return p


def validate_time_in_force(tif: str) -> str:
    upper = tif.strip().upper()
    if upper not in VALID_TIME_IN_FORCE:
        raise ValidationError(
            f"Time-in-force '{tif}' is invalid. Choose from: {', '.join(VALID_TIME_IN_FORCE)}."
        )
    return upper


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    time_in_force: str | None = None,
) -> dict:
    """
    Run all validations and return a clean params dict ready for the API.
    Raises ValidationError on the first problem found.
    """
    params: dict = {
        "symbol":    validate_symbol(symbol),
        "side":      validate_side(side),
        "type":      validate_order_type(order_type),
        "quantity":  validate_quantity(quantity),
    }

    if params["type"] == "LIMIT":
        if price is None:
            raise ValidationError("A price is required for LIMIT orders.")
        params["price"] = validate_price(price)
        params["timeInForce"] = (
            validate_time_in_force(time_in_force)
            if time_in_force
            else "GTC"
        )

    return params
