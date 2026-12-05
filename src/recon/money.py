"""Exact money handling. Amounts are Decimal; floats are refused."""
from decimal import Decimal, ROUND_HALF_UP

MINOR_UNITS = {"USD": 2, "CAD": 2, "EUR": 2, "JPY": 0, "KWD": 3}


def money(value: str | int | Decimal, currency: str) -> Decimal:
    if isinstance(value, float):
        raise TypeError("floats are not accepted for money; pass a string or Decimal")
    if currency not in MINOR_UNITS:
        raise ValueError(f"unknown currency {currency}")
    d = Decimal(value)
    q = Decimal(1).scaleb(-MINOR_UNITS[currency])
    if d != d.quantize(q, rounding=ROUND_HALF_UP):
        raise ValueError(f"{value} has more decimals than {currency} allows")
    return d.quantize(q)
