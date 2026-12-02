import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.infrastructure.telegram_links import TelegramIdentity


@pytest.mark.asyncio
async def test_links_use_current_token_and_refresh_after_ttl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = 0.0
    seen = []

    def now() -> float:
        return clock

    async def get_me(identity: TelegramIdentity, token: str) -> str:
        seen.append(token)
        if token == "dev":
            return "DevSantaBot" if clock < 300 else "RenamedBot"
        return "ProdSantaBot"

    monkeypatch.setattr("app.infrastructure.telegram_links.monotonic", now)
    monkeypatch.setattr(TelegramIdentity, "_fetch", get_me)
    db = SecretStr("postgresql+asyncpg://schema:unused@localhost/schema")
    dev = TelegramIdentity(
        Settings(
            database_url=db, telegram_bot_token=SecretStr("dev"), web_origin="https://dev.test"
        )
    )
    prod = TelegramIdentity(
        Settings(
            database_url=db,
            telegram_bot_token=SecretStr("prod"),
            web_origin="https://prod.test",
            telegram_mini_app_short_name="santa",
        )
    )
    links = await dev.get()
    assert links.chat == "https://t.me/DevSantaBot"
    assert links.app("A5EA7C2D") == "https://t.me/DevSantaBot?startapp=A5EA7C2D"
    assert links.app() == "https://t.me/DevSantaBot?startapp"
    assert links.inline("abc") == "@DevSantaBot invite_abc"
    assert (await prod.get()).app("A5EA7C2D") == "https://t.me/ProdSantaBot/santa?startapp=A5EA7C2D"
    clock = 299
    assert await dev.get() is links
    clock = 300
    assert (await dev.get()).username == "RenamedBot"
    assert seen == ["dev", "prod", "dev"]
