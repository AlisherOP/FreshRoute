"""Prices are stored as plain decimals and always shown in Kyrgyz som."""
from decimal import Decimal, InvalidOperation

CURRENCY = "сом"


def format_som(value):
    """1250 -> "1 250 сом", 99.5 -> "99.50 сом"."""
    try:
        amount = Decimal(str(value if value is not None else 0))
    except (InvalidOperation, ValueError):
        return f"{value} {CURRENCY}"
    if amount == amount.to_integral_value():
        number = f"{int(amount):,}"
    else:
        number = f"{amount:,.2f}"
    return f"{number.replace(',', ' ')} {CURRENCY}"
