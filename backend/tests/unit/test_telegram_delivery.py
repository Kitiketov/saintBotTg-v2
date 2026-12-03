from typing import Never
from uuid import uuid4

import pytest
from aiohttp import ClientSession

from app.infrastructure.observability.metrics import Metrics
from app.modules.notifications.domain.job import Delivery, Event, Job
from app.modules.notifications.infrastructure.channels.telegram import TelegramSender


@pytest.mark.asyncio
async def test_an_unknown_telegram_delivery_result_is_retryable(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    token = "synthetic-only-bot-token"

    def timeout(*args: object, **kwargs: object) -> Never:
        raise TimeoutError(token)

    monkeypatch.setattr(ClientSession, "post", timeout)
    job = Job(uuid4(), uuid4(), Event.DRAW_STARTED, 1, 1, uuid4())
    async with ClientSession() as session:
        result = await TelegramSender(token, session, Metrics()).send(job)
    assert result == Delivery("telegram_network", retryable=True)
    assert token not in caplog.text
