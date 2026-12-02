import re
from asyncio import Lock
from dataclasses import dataclass
from time import monotonic

from aiohttp import ClientError, ClientSession, ClientTimeout

from app.core.config import Settings
from app.modules.rooms.domain.errors import InvitationUnavailable


@dataclass(frozen=True, slots=True)
class TelegramLinks:
    username: str
    short_name: str | None = None

    @property
    def chat(self) -> str:
        return f"https://t.me/{self.username}"

    def app(self, code: str | None = None) -> str:
        base = f"{self.chat}/{self.short_name}" if self.short_name else self.chat
        return f"{base}?startapp={code}" if code else f"{base}?startapp"

    def room(self, code: str) -> str:
        return f"{self.chat}?start={code}"

    def inline(self, publication: str) -> str:
        return f"@{self.username} invite_{publication}"


class TelegramIdentity:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = Lock()
        self._cached: TelegramLinks | None = None
        self._expires = 0.0

    async def get(self) -> TelegramLinks:
        async with self._lock:
            if self._cached is not None and monotonic() < self._expires:
                return self._cached
            token = self._settings.telegram_bot_token
            username = (
                await self._fetch(token.get_secret_value())
                if token
                else self._settings.telegram_bot_username
            )
            if not username:
                raise InvitationUnavailable
            self._cached = TelegramLinks(username, self._settings.telegram_mini_app_short_name)
            self._expires = monotonic() + 300
            return self._cached

    async def _fetch(self, token: str) -> str:
        try:
            async with (
                ClientSession(timeout=ClientTimeout(total=5)) as session,
                session.post(
                    f"https://api.telegram.org/bot{token}/getMe", allow_redirects=False
                ) as response,
            ):
                if response.status == 200:
                    data = await response.json(content_type=None)
                    result = (
                        data.get("result")
                        if isinstance(data, dict) and data.get("ok") is True
                        else None
                    )
                    username = result.get("username") if isinstance(result, dict) else None
                    if isinstance(username, str) and re.fullmatch(r"[A-Za-z0-9_]{5,32}", username):
                        return username
        except (ClientError, TimeoutError, ValueError, OSError):
            pass
        raise InvitationUnavailable
