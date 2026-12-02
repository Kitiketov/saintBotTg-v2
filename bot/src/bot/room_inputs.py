import re
from datetime import date, datetime
from math import isfinite

SKIP = {"-", "—"}


def parse_name(raw: str) -> str:
    value = raw.strip()
    if not value or len(value) > 15 or "\x00" in value:
        raise ValueError("Введите название от 1 до 15 символов.")
    return value


def parse_budget(raw: str) -> float | None:
    value = raw.strip().replace(",", ".")
    if value in SKIP:
        return None
    try:
        amount = float(value)
    except ValueError:
        amount = -1
    if not isfinite(amount) or amount < 0:
        raise ValueError("Введите неотрицательное число или прочерк.")
    return amount


def validate_budget_range(minimum: float | None, maximum: float | None) -> None:
    if minimum is not None and maximum is not None and maximum < minimum:
        raise ValueError("Максимальный бюджет должен быть не меньше минимального.")


def parse_currency(raw: str) -> str:
    value = raw.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", value):
        raise ValueError("Введите код из трёх латинских букв.")
    return value


def parse_exchange_date(raw: str) -> date | None:
    value = raw.strip()
    if value in SKIP:
        return None
    try:
        return datetime.strptime(value, "%d.%m.%Y").date()
    except ValueError:
        raise ValueError("Введите существующую дату, например 31.12.2026, или прочерк.") from None
