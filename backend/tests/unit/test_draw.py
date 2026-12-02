from uuid import UUID, uuid4

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from app.infrastructure.observability.metrics import Metrics
from app.modules.notifications.domain.job import Event, Job
from app.modules.notifications.infrastructure.channels.telegram import (
    TelegramSender,
    classify,
    telegram_payload,
)
from app.modules.rooms.domain.services.draw import draw_pairs


@pytest.mark.parametrize("size", [2, 3, 1000])
def test_draw_is_a_derangement(size: int) -> None:
    members = tuple(uuid4() for _ in range(size))
    pairs = draw_pairs(members)
    assert {giver for giver, _ in pairs} == {recipient for _, recipient in pairs} == set(members)
    assert len(pairs) == size
    assert all(giver != recipient for giver, recipient in pairs)


def test_telegram_retry_after_and_terminal_failures_are_distinguished() -> None:
    retry = classify(429, {"parameters": {"retry_after": 73}})
    assert retry.retryable and retry.retry_after == 73
    assert classify(503, {}).retryable
    assert not classify(403, {}).retryable
    assert classify(200, {"ok": True}).error is None


@pytest.mark.parametrize(
    ("event", "bot_label", "action"),
    [
        (Event.DRAW_STARTED, "Открыть конверт в боте", "re"),
        (Event.REMINDER, "Открыть комнату в боте", "r"),
        (Event.WISHLIST_CHANGED, "Посмотреть пожелания в боте", "rec"),
        (Event.ADMIN_PROMOTED, "Открыть комнату в боте", "r"),
        (Event.ADMIN_DEMOTED, "Открыть комнату в боте", "r"),
        (Event.MEMBER_LEFT, "Открыть комнату в боте", "r"),
        (Event.MEMBER_REMOVED, None, None),
    ],
)
def test_room_notifications_have_a_room_name_and_available_actions(
    event: Event, bot_label: str | None, action: str | None
) -> None:
    room_id = UUID(int=1)
    job = Job(uuid4(), uuid4(), event, 12345, 1, uuid4(), room_id=room_id, room_name="Друзья")

    method, payload = telegram_payload(job, "https://dev.santa.test")

    assert method == "sendMessage"
    assert payload["text"].startswith("Комната «Друзья»\n\n")
    if action is None:
        assert set(payload) == {"text"}
        return
    assert set(payload) == {"text", "reply_markup"}
    assert payload["reply_markup"]["inline_keyboard"] == [
        [
            {
                "text": "Открыть Mini App",
                "web_app": {"url": f"https://dev.santa.test/?room_id={room_id}"},
            }
        ],
        [{"text": bot_label, "callback_data": f"s:{action}:AAAAAAAAAAAAAAAAAAAAAQ:"}],
    ]


@pytest.mark.asyncio
async def test_sender_posts_safe_message_and_honors_telegram_retry_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = web.Application()

    async def send_message(request: web.Request) -> web.Response:
        body = await request.json()
        assert body["chat_id"] == 12345
        assert "Mini App" in body["text"]
        assert set(body) == {"chat_id", "text"}
        return web.json_response({"parameters": {"retry_after": 73}}, status=429)

    app.router.add_post("/sendMessage", send_message)
    async with TestServer(app) as server, ClientSession() as session:
        metrics = Metrics()
        sender = TelegramSender("synthetic-token", session, metrics)
        monkeypatch.setattr(sender, "_endpoint", str(server.make_url("/")).rstrip("/"))
        job = Job(uuid4(), uuid4(), Event.WISHLIST_CHANGED, 12345, 1, uuid4())
        result = await sender.send(job)
        assert result.retry_after == 73 and result.retryable
