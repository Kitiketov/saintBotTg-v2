import hmac
import json
import re
from datetime import datetime
from urllib.parse import parse_qsl

from app.modules.auth.application.errors import (
    AuthUnavailable,
    ExpiredTelegramLaunch,
    InvalidCredentials,
)
from app.modules.auth.application.ports.telegram_verifier import TelegramVerifier
from app.modules.auth.domain.entities.telegram_identity import (
    TelegramIdentity,
    clean_profile_text,
    telegram_subject,
)


class TelegramInitDataVerifier(TelegramVerifier):
    def __init__(self, bot_token: str | None, max_age_seconds: int) -> None:
        self._key = hmac.digest(b"WebAppData", bot_token.encode(), "sha256") if bot_token else None
        self._max_age_seconds = max_age_seconds

    def verify(self, init_data: str, now: datetime) -> TelegramIdentity:
        if self._key is None:
            raise AuthUnavailable
        if len(init_data) > 16_384:
            raise InvalidCredentials
        try:
            pairs = parse_qsl(
                init_data,
                keep_blank_values=True,
                strict_parsing=True,
                errors="strict",
                max_num_fields=64,
            )
            fields = dict(pairs)
            if len(fields) != len(pairs) or any(
                not re.fullmatch(r"[a-zA-Z0-9_]+", key) or "\n" in value or "\r" in value
                for key, value in pairs
            ):
                raise InvalidCredentials
            received_hash = fields.pop("hash")
            check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
            expected_hash = hmac.digest(self._key, check_string.encode(), "sha256").hex()
            if not re.fullmatch(r"[a-f0-9]{64}", received_hash) or not hmac.compare_digest(
                expected_hash, received_hash
            ):
                raise InvalidCredentials

            auth_date = fields["auth_date"]
            if not re.fullmatch(r"[0-9]{1,12}", auth_date):
                raise InvalidCredentials
            age = int(now.timestamp()) - int(auth_date)
            if age < -30:
                raise InvalidCredentials

            user = json.loads(fields["user"])
            if not isinstance(user, dict) or type(user.get("id")) is not int:
                raise InvalidCredentials
            subject = telegram_subject(str(user["id"]))
            if age > self._max_age_seconds:
                raise ExpiredTelegramLaunch(subject)
            profile = {
                key: clean_profile_text(user[key])
                for key in ("first_name", "last_name", "username")
                if isinstance(user.get(key), str)
            }
            profile.setdefault("username", "")
            display_name = clean_profile_text(
                f"{profile.get('first_name', '')} {profile.get('last_name', '')}"
            )
            return TelegramIdentity(subject, display_name, profile)
        except (ValueError, KeyError, RecursionError):
            raise InvalidCredentials from None
