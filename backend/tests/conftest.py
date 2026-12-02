import pytest

from app.infrastructure.telegram_links import TelegramIdentity


@pytest.fixture(autouse=True)
def isolate_telegram_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    async def get_test_username(identity: TelegramIdentity, token: str) -> str:
        return "SantaTestBot"

    monkeypatch.setattr(TelegramIdentity, "_fetch", get_test_username)
