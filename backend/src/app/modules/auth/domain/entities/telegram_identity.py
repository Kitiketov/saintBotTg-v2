import re
from dataclasses import dataclass


def telegram_subject(value: str) -> str:
    digits = value.lstrip("0")
    if not digits or len(digits) > 16 or not digits.isascii() or not digits.isdecimal():
        raise ValueError("Invalid Telegram user ID")
    if int(digits) >= 2**52:
        raise ValueError("Invalid Telegram user ID")
    return digits


def clean_profile_text(value: str) -> str:
    return value.replace("\x00", "").encode("utf-8", "replace").decode().strip()[:256]


def public_telegram_username(value: str | None) -> str | None:
    return value if value and re.fullmatch(r"[A-Za-z0-9_]{1,32}", value) else None


@dataclass(frozen=True, slots=True)
class TelegramIdentity:
    subject: str
    display_name: str
    profile_data: dict[str, str] | None = None
