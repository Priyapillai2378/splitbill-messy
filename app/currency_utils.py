from decimal import Decimal, InvalidOperation


def _to_decimal(value) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError("invalid amount")
    text = value.strip() if isinstance(value, str) else str(value)
    try:
        amount = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("invalid amount") from exc
    if not amount.is_finite():
        raise ValueError("invalid amount")
    return amount


def parse_paise(value) -> int:
    amount = _to_decimal(value)
    if amount <= 0:
        raise ValueError("amount must be positive")
    scaled = amount * 100
    if scaled != scaled.to_integral_value():
        raise ValueError("amount has too many decimal places")
    return int(scaled)


def format_paise(paise: int) -> str:
    sign = "-" if paise < 0 else ""
    rupees, cents = divmod(abs(paise), 100)
    return f"{sign}{rupees}.{cents:02d}"
