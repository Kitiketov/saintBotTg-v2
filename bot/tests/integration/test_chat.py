import json
import os
from secrets import randbelow
from uuid import UUID, uuid4

import httpx
import pytest
from aiogram.types import BufferedInputFile

from bot.keyboards.actions import Action, Click, compact
from tests.support import SERVICE, chat

ROOM_ID = uuid4()
MEDIA_ID = uuid4()
CODE = "ABCDEFGHIJKLMNOP"
SETTINGS = {
    "budget_min": None,
    "budget_max": None,
    "currency": "RUB",
    "exchange_date": None,
    "exchange_type": "secret",
}


def room(*, assignment: dict[str, bool] | None = None) -> dict[str, object]:
    caps = dict.fromkeys(
        (
            "start_draw",
            "edit_settings",
            "manage_members",
            "manage_admins",
            "edit_wishlist",
            "reveal_recipient",
            "mark_gift_ready",
            "leave_room",
            "rotate_invitation",
            "complete_room",
            "send_reminder",
        ),
        False,
    )
    caps["rotate_invitation"] = True
    caps["reveal_recipient"] = assignment is not None and not assignment["revealed"]
    return {
        "id": str(ROOM_ID),
        "name": "Праздник",
        "status": "registration",
        "settings": SETTINGS,
        "my_membership": {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "display_name": "Test",
            "role": "admin",
            "participates": False,
            "status": "active",
            "wishlist_filled": False,
        },
        "stats": {"participants": 0, "wishlists_filled": 0, "gifts_ready": 0},
        "assignment": assignment,
        "capabilities": caps,
    }


def exchange(request: httpx.Request) -> httpx.Response:
    assert request.headers["Authorization"] == f"Bearer {SERVICE}"
    UUID(request.headers["X-Request-ID"])
    subject = json.loads(request.content)["telegram_user_id"]
    return httpx.Response(
        200,
        json={
            "access_token": f"user-{subject}",
            "token_type": "bearer",
            "expires_in": 300,
            "user": {"id": str(uuid4()), "display_name": "Test"},
        },
    )


@pytest.mark.asyncio
async def test_room_creation_and_custom_photo_invitation() -> None:
    created: list[dict[str, object]] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.headers["Authorization"] == "Bearer user-1001"
        if request.url.path == "/api/v1/rooms" and request.method == "POST":
            created.append(json.loads(request.content))
            return httpx.Response(201, json=room())
        if request.url.path == f"/api/v1/rooms/{ROOM_ID}/invitation":
            return httpx.Response(
                200,
                json={
                    "code": CODE,
                    "share_url": f"https://t.me/SantaTestBot?start={CODE}",
                    "expires_at": None,
                },
            )
        raise AssertionError(f"Unexpected API path {request.url.path}")

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, "/new")
        await bot.message(1001, "Праздник")
        await bot.click(1001, bot.button("Только управлять"))
        for value in ("-", "-", "rub", "-"):
            await bot.message(1001, value)
        await bot.click(1001, bot.button("Тайно"))
        confirm = bot.button("Подтвердить создание")
        await bot.click(1001, confirm)
        assert created == [{"name": "Праздник", "participates": False, "settings": SETTINGS}]

        await bot.click(1001, bot.button("Приглашение"))
        await bot.click(1001, bot.button("Свой текст и фото"))
        await bot.message(1001, "Приглашаю на обмен подарками!")
        await bot.photo(1001)
        sent = bot.recorded.photos[-1]
        assert sent.photo == "synthetic-photo"
        assert sent.caption and CODE in sent.caption and "подарками" in sent.caption
        await bot.click(1001, confirm)
        assert len(created) == 1
        assert "устарела" in bot.recorded.messages[-1].text


@pytest.mark.asyncio
async def test_deep_link_previews_before_join_and_photo_uses_authorized_api() -> None:
    calls: list[tuple[str, str]] = []

    def api(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls.append((request.method, path))
        if path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.headers["Authorization"] == "Bearer user-1002"
        if path == f"/api/v1/invitations/{CODE}/preview":
            return httpx.Response(
                200, json={"name": "Праздник", "settings": SETTINGS, "can_join": True}
            )
        if path == "/api/v1/rooms/join":
            return httpx.Response(
                200, json=room(assignment={"revealed": False, "gift_ready": False})
            )
        if path.endswith("/assignment/reveal"):
            return httpx.Response(
                200,
                json={
                    "recipient": {"id": str(uuid4()), "display_name": "Получатель"},
                    "gift_ready": False,
                    "revealed_at": "2026-12-02T10:00:00Z",
                    "wishlist": {
                        "comment": None,
                        "items": [
                            {
                                "id": str(uuid4()),
                                "title": "Книга",
                                "comment": None,
                                "url": None,
                                "position": 0,
                                "media": [
                                    {
                                        "id": str(MEDIA_ID),
                                        "url": "https://untrusted.invalid/image",
                                        "mime_type": "image/jpeg",
                                        "size_bytes": 4,
                                    }
                                ],
                            }
                        ],
                    },
                },
            )
        if path == f"/api/v1/media/{MEDIA_ID}/content":
            return httpx.Response(200, content=b"\xff\xd8xx")
        if path.endswith("/draw"):
            return httpx.Response(403, json={"code": "forbidden", "message": "sensitive details"})
        raise AssertionError(f"Unexpected API path {path}")

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1002, f"/start {CODE}", chat_type="group")
        assert not calls and not bot.recorded.messages
        await bot.message(1002, f"/start {CODE}")
        assert ("POST", "/api/v1/rooms/join") not in calls
        await bot.click(1002, bot.button("Подтвердить вступление"))
        await bot.click(1002, bot.button("Открыть конверт"))
        assert "Получатель" in bot.recorded.messages[-1].text
        assert bot.recorded.messages[-1].protect_content is True
        await bot.click(1002, bot.button("Фото 1"))
        assert isinstance(bot.recorded.photos[-1].photo, BufferedInputFile)
        assert bot.recorded.photos[-1].protect_content is True
        assert ("GET", f"/api/v1/media/{MEDIA_ID}/content") in calls

        stale = Click(action=Action.DRAW_CONFIRM, key=compact(ROOM_ID)).pack()
        await bot.click(1002, stale)
        assert "нет доступа" in bot.recorded.messages[-1].text
        assert "sensitive details" not in bot.recorded.messages[-1].text


@pytest.mark.asyncio
async def test_chat_real_backend_create_join_draw_and_reveal() -> None:
    url = os.getenv("SANTA_TEST_BOT_BACKEND")
    service = os.getenv("SANTA_TEST_BOT_SERVICE_TOKEN")
    if not url or not service:
        pytest.skip("SANTA_TEST_BOT_BACKEND and SANTA_TEST_BOT_SERVICE_TOKEN are required")

    owner, guest = (randbelow(2**51) + 2**51 for _ in range(2))
    async with chat(backend_url=url, service=service) as bot:
        await bot.message(owner, "/new")
        await bot.message(owner, "Compose chat smoke")
        await bot.click(owner, bot.button("Участвовать"))
        for value in ("-", "-", "RUB", "-"):
            await bot.message(owner, value)
        await bot.click(owner, bot.button("Вместе"))
        await bot.click(owner, bot.button("Подтвердить создание"))
        room_key = Click.unpack(bot.button("Правила")).key
        owner_room = Click(action=Action.ROOM, key=room_key).pack()
        invite = bot.button("Приглашение")
        await bot.click(owner, invite)
        code = bot.recorded.messages[-1].text.splitlines()[0].split()[-1]
        await bot.message(guest, f"/start {code}")
        await bot.click(guest, bot.button("Подтвердить вступление"))
        assert "Участвуют — 2" in bot.recorded.messages[-1].text
        await bot.click(owner, owner_room)
        await bot.click(owner, bot.button("Провести жеребьёвку"))
        await bot.click(owner, bot.button("Подтвердить"))
        await bot.click(owner, bot.button("Открыть конверт"))
        assert f"User {guest}" in bot.recorded.messages[-1].text
        await bot.click(owner, bot.button("К комнате"))
        await bot.click(owner, bot.button("Подарок готов"))
        assert "Подарки готовы — 1" in bot.recorded.messages[-1].text
        await bot.click(owner, bot.button("Снять готовность"))
        assert "Подарки готовы — 0" in bot.recorded.messages[-1].text
        await bot.click(owner, bot.button("Напомнить участникам"))
        assert "поставлены в очередь" in bot.recorded.messages[-1].text
        await bot.click(owner, bot.button("К комнате"))
        await bot.click(owner, bot.button("Завершить комнату"))
        await bot.click(owner, bot.button("Подтвердить"))
        await bot.message(owner, "/history")
        await bot.click(owner, bot.button("Compose chat smoke"))
        await bot.click(owner, bot.button("Мой получатель"))
        assert f"User {guest}" in bot.recorded.messages[-1].text
        await bot.message(owner, "/status")
        assert "нет доступа" in bot.recorded.messages[-1].text
