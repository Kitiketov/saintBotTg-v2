import json
import os
from secrets import randbelow
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from aiogram.types import BufferedInputFile, InlineKeyboardMarkup

from bot.keyboards.actions import Action, Click, compact
from tests.support import PHOTO_BYTES, SERVICE, chat


@pytest.mark.asyncio
async def test_grafana_button_is_available_only_to_the_owner_in_private_chat() -> None:
    url = "https://dev.santa.test/grafana/"
    async with chat(httpx.MockTransport(exchange), grafana_url=url, owner_id=1001) as bot:
        await bot.message(1001, "/grafana", chat_type="group")
        assert not bot.recorded.messages
        await bot.message(1002, "/grafana")
        assert "доступна владельцу" in bot.recorded.messages[-1].text
        assert bot.recorded.messages[-1].reply_markup is None
        await bot.message(1001, "/grafana")
        markup = bot.recorded.messages[-1].reply_markup
        assert isinstance(markup, InlineKeyboardMarkup)
        assert markup.inline_keyboard[0][0].url == url


@pytest.mark.asyncio
async def test_admin_publications_keep_inline_private_and_guard_broadcast_confirmation() -> None:
    admin = 1001
    drafts: dict[str, dict[str, Any]] = {}
    confirmations: list[str] = []
    prefix = "/internal/v1/admin/"

    def api(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert path.startswith(prefix)
        if request.headers["Authorization"] != f"Bearer user-{admin}":
            return httpx.Response(403, json={"code": "forbidden", "message": "Forbidden"})
        if path.endswith("broadcast-audience"):
            return httpx.Response(200, json={"count": 12})
        if path.endswith("/confirm"):
            key = path.split("/")[-2]
            assert json.loads(request.content)["revision"] == drafts[key]["revision"]
            confirmations.append(key)
            return httpx.Response(202, json={"count": 12})
        key = path.rsplit("/", 1)[1]
        if request.method == "PUT":
            body = json.loads(request.content)
            body["id"] = key
            body["revision"] += 1
            if body["kind"] == "invite":
                body["inline_query"] = f"@ExampleBot invite_{UUID(key).hex}"
                body["bot_chat_url"] = "https://t.me/ExampleBot"
                body["content"]["button_text"] = (
                    body["content"].get("button_text") or "Открыть Тайного Санту"
                )
                body["content"]["button_url"] = "https://t.me/ExampleBot?startapp"
            else:
                body.update(inline_query=None, bot_chat_url=None)
            drafts[key] = body
            return httpx.Response(200, json=body)
        if key not in drafts:
            return httpx.Response(404, json={"code": "publication_not_found", "message": "Missing"})
        if request.method == "DELETE":
            del drafts[key]
            return httpx.Response(204)
        return httpx.Response(200, json=drafts[key])

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1002, "/invite")
        assert not drafts
        await bot.message(admin, "/admin")
        await bot.click(admin, bot.button("Кастомное приглашение"))
        await bot.photo(admin)
        photo = bot.recorded.photos[-1]
        assert isinstance(photo.reply_markup, InlineKeyboardMarkup)
        assert photo.reply_markup.inline_keyboard[0][0].url == "https://t.me/ExampleBot?startapp"
        await bot.click(admin, bot.button("Название кнопки"))
        await bot.message(admin, "К игре")
        markup = bot.recorded.messages[-1].reply_markup
        assert isinstance(markup, InlineKeyboardMarkup)
        query = markup.inline_keyboard[0][0].switch_inline_query
        assert query
        await bot.inline_query(1002, query)
        assert bot.recorded.inline[-1].results == []
        await bot.inline_query(admin, query)
        result = bot.recorded.inline[-1]
        assert result.cache_time == 0 and result.is_personal and len(result.results) == 1
        assert result.results[0].reply_markup is not None
        assert result.results[0].reply_markup.inline_keyboard[0][0].text == "К игре"
        await bot.message(admin, "/cancel")
        await bot.inline_query(admin, query)
        assert bot.recorded.inline[-1].results == []
        assert not confirmations

        await bot.message(admin, "/post")
        await bot.message(admin, "Hello", entities=[{"type": "bold", "offset": 0, "length": 5}])
        assert bot.recorded.messages[-2].entities
        assert "12" in bot.recorded.messages[-1].text
        await bot.click(admin, bot.button("Кнопка-ссылка"))
        await bot.message(admin, "Открыть\nhttps://santa.test")
        test = bot.button("Тест себе")
        review = bot.button("Отправить всем")
        await bot.click(admin, test)
        preview = bot.recorded.messages[-1]
        assert preview.chat_id == admin and preview.entities
        assert isinstance(preview.reply_markup, InlineKeyboardMarkup)
        assert preview.reply_markup.inline_keyboard[0][0].url == "https://santa.test"
        await bot.click(admin, review)
        previous = bot.button("Подтвердить рассылку")
        await bot.click(admin, review)
        current = bot.button("Подтвердить рассылку")
        await bot.click(admin, previous)
        assert not confirmations
        await bot.click(admin, current)
        await bot.click(admin, current)
        assert len(confirmations) == 1


ROOM_ID = uuid4()
MEDIA_ID = uuid4()
CODE = "A5EA7C2D"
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
async def test_navigation_commands_do_not_get_consumed_as_create_or_join_input() -> None:
    scopes: list[str] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == "/api/v1/rooms"
        assert request.method == "GET"
        scopes.append(request.url.params["scope"])
        return httpx.Response(200, json=[])

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, "/new")
        await bot.message(1001, "/rooms")
        assert "Активные комнаты" in bot.recorded.messages[-1].text
        await bot.message(1001, "Другая комната")
        assert bot.button("Участвовать")

        await bot.message(1001, "/join")
        await bot.message(1001, "/history")
        assert "История комнат" in bot.recorded.messages[-1].text
        await bot.message(1001, "/cancel")
        await bot.message(1001, CODE)
        assert "Откройте /menu" in bot.recorded.messages[-1].text
        assert scopes == ["active", "history"]


@pytest.mark.asyncio
async def test_create_recovers_from_validation_error_and_rejects_old_confirmation() -> None:
    attempts: list[dict[str, object]] = []
    creation_keys: list[str] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == "/api/v1/rooms" and request.method == "POST"
        attempts.append(json.loads(request.content)["settings"])
        creation_keys.append(request.headers["Idempotency-Key"])
        if len(attempts) == 1:
            return httpx.Response(422, json={"detail": [{"msg": "invalid budget"}]})
        if len(attempts) == 2:
            raise httpx.ReadTimeout("Synthetic lost create response")
        return httpx.Response(201, json=room())

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, "/new")
        await bot.message(1001, "x" * 16)
        assert "от 1 до 15" in bot.recorded.messages[-1].text
        await bot.message(1001, "П" * 15)
        await bot.click(1001, bot.button("Участвовать"))
        await bot.message(1001, "NaN")
        assert "неотрицательное" in bot.recorded.messages[-1].text
        await bot.message(1001, "9")
        await bot.message(1001, "0")
        assert "Максимальный бюджет должен быть не меньше минимального" in (
            bot.recorded.messages[-1].text
        )
        assert not attempts
        await bot.message(1001, "9")
        assert "код валюты" in bot.recorded.messages[-1].text
        await bot.message(1001, "12")
        assert "трёх латинских" in bot.recorded.messages[-1].text
        await bot.message(1001, "rub")
        await bot.message(1001, "31.02.2027")
        assert "существующую дату" in bot.recorded.messages[-1].text
        await bot.message(1001, "20.01.2027")
        await bot.click(1001, bot.button("Подложить подарок"))
        old_button = bot.button("Подтвердить создание")
        await bot.click(1001, old_button)
        assert "минимальный бюджет заново" in bot.recorded.messages[-1].text
        assert attempts[0]["budget_min"] == attempts[0]["budget_max"] == 9
        for value in ("10,5", "20", "rub", "20.01.2027"):
            await bot.message(1001, value)
        await bot.click(1001, bot.button("Подложить подарок"))
        new_button = bot.button("Подтвердить создание")
        await bot.click(1001, old_button)
        assert len(attempts) == 1
        assert "устарела" in bot.recorded.messages[-1].text
        await bot.click(1001, new_button)
        await bot.click(1001, new_button)
        assert len(creation_keys) == 3
        assert creation_keys[0] != creation_keys[1] == creation_keys[2]
        assert attempts[-1] == {
            **SETTINGS,
            "budget_min": 10.5,
            "budget_max": 20.0,
            "exchange_date": "2027-01-20",
        }


@pytest.mark.asyncio
async def test_room_pagination_uses_correct_scope_and_hides_extra_room() -> None:
    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == "/api/v1/rooms"
        assert request.url.params["scope"] == "history"
        assert request.url.params["limit"] == "9"
        offset = int(request.url.params["offset"])
        return httpx.Response(
            200,
            json=[
                {**room(), "name": f"Room {number}", "id": str(uuid4())}
                for number in range(offset, min(offset + 9, 10))
            ],
        )

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, "/history")
        assert bot.button("Room 7")
        with pytest.raises(AssertionError, match="Missing button"):
            bot.button("Room 8")
        await bot.click(1001, bot.button("Дальше"))
        assert bot.button("Room 8") and bot.button("Room 9")
        with pytest.raises(AssertionError, match="Missing button"):
            bot.button("Дальше")
        await bot.click(1001, bot.button("Назад"))
        assert bot.button("Room 0")


@pytest.mark.asyncio
async def test_revoked_invitation_can_be_rotated_and_shared_again() -> None:
    path = f"/api/v1/rooms/{ROOM_ID}/invitation"
    calls: list[tuple[str, str]] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        calls.append((request.method, request.url.path))
        if request.method == "GET":
            return httpx.Response(404, json={"code": "invitation_not_found", "message": "expired"})
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(
            200,
            json={
                "code": CODE,
                "share_url": f"https://t.me/SantaTestBot?start={CODE}",
                "expires_at": None,
            },
        )

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.INVITATION, key=compact(ROOM_ID)).pack())
        await bot.click(1001, bot.button("Создать новый код"))
        assert CODE in bot.recorded.messages[-1].text
        markup = bot.recorded.messages[-1].reply_markup
        assert isinstance(markup, InlineKeyboardMarkup)
        share_url = markup.inline_keyboard[0][0].url
        assert share_url and share_url.startswith("https://t.me/share/url?")
        await bot.click(1001, bot.button("Отозвать"))
        assert calls == [("GET", path), ("POST", f"{path}/rotate"), ("DELETE", path)]


@pytest.mark.asyncio
async def test_group_and_invalid_callbacks_do_not_reach_backend() -> None:
    def api(request: httpx.Request) -> httpx.Response:
        pytest.fail(f"Unexpected API request: {request.method} {request.url.path}")

    async with chat(httpx.MockTransport(api)) as bot:
        reveal = Click(action=Action.REVEAL, key=compact(ROOM_ID)).pack()
        await bot.click(1001, reveal, chat_type="group")
        assert not bot.recorded.messages
        await bot.click(1001, Click(action=Action.ROOM, key="invalid").pack())
        assert "устарела" in bot.recorded.messages[-1].text
        assert len(bot.recorded.acknowledgements) == 1


@pytest.mark.asyncio
async def test_photo_denial_produces_no_telegram_upload() -> None:
    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == f"/api/v1/media/{MEDIA_ID}/content"
        return httpx.Response(404, json={"code": "media_not_found", "message": "internal details"})

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.PHOTO, key=compact(MEDIA_ID)).pack())
        assert not bot.recorded.photos
        assert "недоступны" in bot.recorded.messages[-1].text
        assert "internal details" not in bot.recorded.messages[-1].text


@pytest.mark.asyncio
async def test_member_removal_requires_confirmation_and_uses_selected_membership() -> None:
    room_path = f"/api/v1/rooms/{ROOM_ID}"
    target_id = uuid4()
    removed: list[str] = []
    details = room()
    owner = details["my_membership"]
    caps = details["capabilities"]
    assert isinstance(owner, dict) and isinstance(caps, dict)
    caps["manage_members"] = True
    member = {
        **owner,
        "id": str(target_id),
        "display_name": "Guest",
        "role": "member",
        "telegram_username": "guest_example",
    }

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        if request.url.path == room_path:
            return httpx.Response(200, json=details)
        if request.url.path == f"{room_path}/members":
            return httpx.Response(200, json=[owner, member])
        assert request.method == "DELETE"
        removed.append(request.url.path)
        return httpx.Response(204)

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.MEMBERS, key=compact(ROOM_ID)).pack())
        listing = bot.recorded.messages[-1]
        assert "@guest_example" in listing.text
        assert listing.entities and listing.entities[0].url == "https://t.me/guest_example?profile"
        await bot.click(1001, bot.button("Удалить участника"))
        with pytest.raises(AssertionError, match="Missing button"):
            bot.button("Test")
        await bot.click(1001, bot.button("Guest"))
        assert not removed
        await bot.click(1001, bot.button("Подтвердить"))
        assert removed == [f"{room_path}/members/{target_id}"]
        assert "Участник удалён" in bot.recorded.messages[-1].text


@pytest.mark.asyncio
@pytest.mark.parametrize("can_manage", [True, False])
async def test_room_buttons_and_mini_app_links_follow_server_capabilities(can_manage: bool) -> None:
    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == f"/api/v1/rooms/{ROOM_ID}"
        payload = room()
        caps = payload["capabilities"]
        assert isinstance(caps, dict)
        caps.update(start_draw=can_manage, edit_settings=can_manage, manage_admins=can_manage)
        return httpx.Response(200, json=payload)

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.ROOM, key=compact(ROOM_ID)).pack())
        markup = bot.recorded.messages[-1].reply_markup
        assert isinstance(markup, InlineKeyboardMarkup)
        buttons = {button.text: button for row in markup.inline_keyboard for button in row}
        assert ("🎲 Провести жеребьёвку" in buttons) is can_manage
        assert ("⚙️ Настройки комнаты" in buttons) is can_manage
        assert ("👥 Администраторы" in buttons) is can_manage
        assert "📄 Участники" in buttons
        link = buttons["📱 Открыть комнату в Mini App"].web_app
        assert link is not None
        assert link.url == f"https://santa.test/?room_id={ROOM_ID}"


@pytest.mark.asyncio
async def test_chat_edits_room_settings_without_the_mini_app() -> None:
    details = room()
    caps = details["capabilities"]
    assert isinstance(caps, dict)
    caps["edit_settings"] = True
    details["settings"] = {**SETTINGS, "exchange_type": "together"}
    writes: list[dict[str, Any]] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == f"/api/v1/rooms/{ROOM_ID}"
        if request.method == "PATCH":
            body = json.loads(request.content)
            writes.append(body)
            details.update(body)
        return httpx.Response(200, json=details)

    async with chat(httpx.MockTransport(api), web_origin=None) as bot:
        await bot.click(1001, Click(action=Action.ROOM, key=compact(ROOM_ID)).pack())
        await bot.click(1001, bot.button("Настройки комнаты"))
        await bot.click(1001, bot.button("Название"))
        await bot.message(1001, "Очень длинное название")
        assert not writes
        await bot.message(1001, "Моя комната")
        assert writes == [{"name": "Моя комната"}]
        assert "Настройки комнаты «Моя комната»" in bot.recorded.messages[-1].text

        await bot.click(1001, bot.button("Бюджет"))
        await bot.message(1001, "9 0")
        assert len(writes) == 1
        assert "не меньше минимального" in bot.recorded.messages[-1].text
        details["settings"] = {**SETTINGS, "currency": "EUR"}
        await bot.message(1001, "- 100,50")
        assert writes[-1] == {
            "settings": {**SETTINGS, "budget_min": None, "budget_max": 100.5, "currency": "EUR"}
        }

        await bot.click(1001, bot.button("Дата обмена"))
        await bot.message(1001, "31.11.2026")
        assert len(writes) == 2
        await bot.message(1001, "31.12.2026")
        assert writes[-1]["settings"]["exchange_date"] == "2026-12-31"

        await bot.click(1001, bot.button("Валюта"))
        await bot.message(1001, "rub")
        assert writes[-1]["settings"]["currency"] == "RUB"

        await bot.click(1001, bot.button("Способ вручения"))
        previous_choice = bot.button("Вручить на встрече")
        await bot.click(1001, bot.button("Подложить подарок"))
        assert writes[-1]["settings"]["exchange_type"] == "secret"
        assert "Изменения сохранены" in bot.recorded.messages[-1].text
        await bot.click(1001, previous_choice)
        assert len(writes) == 5

        await bot.click(
            1001, Click(action=Action.SETTING_EDIT, key=compact(ROOM_ID), extra="name").pack()
        )
        await bot.message(1001, "/cancel")
        await bot.message(1001, "Случайный текст")
        assert len(writes) == 5


@pytest.mark.asyncio
async def test_chat_changes_admin_roles_only_on_confirmation() -> None:
    room_path = f"/api/v1/rooms/{ROOM_ID}"
    target_id = uuid4()
    details = room()
    owner = details["my_membership"]
    caps = details["capabilities"]
    assert isinstance(owner, dict) and isinstance(caps, dict)
    caps["manage_admins"] = True
    member = {**owner, "id": str(target_id), "display_name": "Guest", "role": "member"}
    changes: list[str] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        if request.url.path == room_path:
            return httpx.Response(200, json=details)
        if request.url.path == f"{room_path}/members":
            return httpx.Response(200, json=[owner, member])
        assert request.url.path == f"{room_path}/admins/{target_id}"
        changes.append(request.method)
        if not caps["manage_admins"]:
            return httpx.Response(403, json={"code": "forbidden", "message": "protected"})
        member["role"] = "admin" if request.method == "PUT" else "member"
        return httpx.Response(200, json=member)

    async with chat(httpx.MockTransport(api), web_origin=None) as bot:
        await bot.click(1001, Click(action=Action.ROOM, key=compact(ROOM_ID)).pack())
        await bot.click(1001, bot.button("Администраторы"))
        await bot.click(1001, bot.button("Guest · участник"))
        assert not changes
        assert "Назначить «Guest»" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Подтвердить"))
        assert changes == ["PUT"]
        await bot.click(1001, bot.button("Администраторы"))
        await bot.click(1001, bot.button("Guest · админ"))
        assert changes == ["PUT"]
        remove_role = bot.button("Подтвердить")
        await bot.click(1001, remove_role)
        assert changes == ["PUT", "DELETE"]
        assert "Права администратора сняты" in bot.recorded.messages[-1].text

        caps["manage_admins"] = False
        await bot.click(1001, remove_role)
        assert member["role"] == "member"
        assert "Права администратора сняты" not in bot.recorded.messages[-1].text


@pytest.mark.asyncio
@pytest.mark.parametrize("concurrent_role_change", [False, True])
async def test_last_admin_can_choose_a_successor_before_leaving(
    concurrent_role_change: bool,
) -> None:
    room_path = f"/api/v1/rooms/{ROOM_ID}"
    target_id = uuid4()
    details = room()
    owner = details["my_membership"]
    caps = details["capabilities"]
    assert isinstance(owner, dict) and isinstance(caps, dict)
    caps.update(manage_admins=True, leave_room=concurrent_role_change)
    member = {**owner, "id": str(target_id), "display_name": "Guest", "role": "member"}
    writes: list[str] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        if request.url.path == room_path:
            return httpx.Response(200, json=details)
        if request.url.path == f"{room_path}/members":
            return httpx.Response(200, json=[owner, member])
        if request.url.path == f"{room_path}/admins/{target_id}":
            assert request.method == "PUT"
            writes.append("promoted")
            member["role"] = "admin"
            caps["leave_room"] = True
            return httpx.Response(200, json=member)
        assert request.url.path == f"{room_path}/leave" and request.method == "POST"
        if not caps["leave_room"]:
            return httpx.Response(409, json={"code": "last_admin", "message": "protected"})
        writes.append("left")
        return httpx.Response(204)

    async with chat(httpx.MockTransport(api), web_origin=None) as bot:
        await bot.click(1001, Click(action=Action.ROOM, key=compact(ROOM_ID)).pack())
        await bot.click(1001, bot.button("Выйти"))
        if concurrent_role_change:
            caps["leave_room"] = False
            await bot.click(1001, bot.button("Подтвердить выход"))
        assert "единственный администратор" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Выбрать участника"))
        with pytest.raises(AssertionError, match="Missing button"):
            bot.button("Test")
        await bot.click(1001, bot.button("Guest"))
        assert "Передать управление участнику «Guest»?" in bot.recorded.messages[-1].text
        assert not writes
        await bot.click(1001, bot.button("Подтвердить"))
        assert writes == ["promoted"]
        assert "«Guest» теперь администратор" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Подтвердить выход"))
        assert writes == ["promoted", "left"]
        assert "Вы вышли из комнаты" in bot.recorded.messages[-1].text


@pytest.mark.asyncio
async def test_chat_shows_organizers_their_participation_and_how_to_return() -> None:
    room_path = f"/api/v1/rooms/{ROOM_ID}"
    details = room()
    owner = details["my_membership"]
    caps = details["capabilities"]
    assert isinstance(owner, dict) and isinstance(caps, dict)
    caps["set_participation"] = True
    owner["participates"] = True
    changes: list[bool] = []

    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        if request.url.path == room_path:
            return httpx.Response(200, json=details)
        assert request.url.path == f"{room_path}/participation" and request.method == "PATCH"
        participates = json.loads(request.content)["participates"]
        changes.append(participates)
        owner["participates"] = participates
        return httpx.Response(200, json=owner)

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.ROOM, key=compact(ROOM_ID)).pack())
        assert "Вы участвуете в обмене" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Приостановить участие"))
        assert "Можно вернуться в обмен до жеребьёвки" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Участвовать в обмене"))
        assert "Вы участвуете в обмене" in bot.recorded.messages[-1].text
        assert changes == [False, True]


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["status", "test"])
@pytest.mark.parametrize("allowed", [True, False])
async def test_system_commands_check_backend_authorization(command: str, allowed: bool) -> None:
    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == "/internal/v1/stats"
        assert request.headers["Authorization"] == "Bearer user-1001"
        if not allowed:
            return httpx.Response(403, json={"code": "forbidden", "message": "private"})
        return httpx.Response(
            200,
            json={
                "users": 7,
                "participants": 6,
                "rooms": 5,
                "started_games": 4,
            },
        )

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, f"/{command}")
        assert len(bot.recorded.messages) == 1
        expected = (
            "нет доступа"
            if not allowed
            else "Пользователей — 7"
            if command == "status"
            else "Тестовое сообщение доставлено"
        )
        assert expected in bot.recorded.messages[-1].text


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
        await bot.click(1001, bot.button("Подложить подарок"))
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
    gift_url = "https://example.com/product/123?tracking=" + "a" * 900 + "&variant=2"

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
                    "recipient": {"id": str(uuid4()), "display_name": "🎁 Получатель №7_⭐"},
                    "recipient_telegram_username": "recipient_7_example",
                    "gift_ready": False,
                    "revealed_at": "2026-12-02T10:00:00Z",
                    "wishlist": {
                        "comment": None,
                        "items": [
                            {
                                "id": str(uuid4()),
                                "title": "Книга",
                                "comment": None,
                                "url": gift_url,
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
        await bot.message(1002, f"/join https://t.me/SantaTestBot?startapp={CODE}")
        assert bot.button("Подтвердить вступление")
        assert ("POST", "/api/v1/rooms/join") not in calls
        await bot.click(1002, bot.button("Подтвердить вступление"))
        notification_callback = f"s:re:{compact(ROOM_ID)}:"
        assert bot.button("Открыть конверт") == notification_callback
        await bot.click(1002, notification_callback)
        assert "Получатель" in bot.recorded.messages[-1].text
        assert bot.recorded.sent[-1].protect_content is True
        markup = bot.recorded.messages[-1].reply_markup
        assert markup is not None
        assert any(button.url == gift_url for row in markup.inline_keyboard for button in row)
        entities = bot.recorded.messages[-1].entities
        assert entities and entities[0].type == "spoiler"
        encoded = bot.recorded.messages[-1].text.encode("utf-16-le")
        start = entities[0].offset * 2
        end = start + entities[0].length * 2
        assert encoded[start:end].decode("utf-16-le") == "🎁 Получатель №7_⭐"
        assert entities[1].url == "https://t.me/recipient_7_example?profile"
        assert entities[2].type == "spoiler"
        assert (entities[2].offset, entities[2].length) == (entities[1].offset, entities[1].length)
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
        await bot.message(owner, "Compose smoke")
        await bot.click(owner, bot.button("Участвовать"))
        for value in ("-", "-", "RUB", "-"):
            await bot.message(owner, value)
        await bot.click(owner, bot.button("Вручить на встрече"))
        await bot.click(owner, bot.button("Подтвердить создание"))
        room_key = Click.unpack(bot.button("Правила")).key
        owner_room = Click(action=Action.ROOM, key=room_key).pack()
        invite = bot.button("Приглашение")
        await bot.click(owner, invite)
        code = bot.recorded.messages[-1].text.splitlines()[0].split()[-1]
        await bot.message(guest, f"/start {code}")
        await bot.click(guest, bot.button("Подтвердить вступление"))
        assert "Участвуют — 2" in bot.recorded.messages[-1].text
        await bot.click(guest, bot.button("Мой вишлист"))
        await bot.click(guest, bot.button("Изменить комментарий"))
        await bot.message(guest, "🎁" * 401)
        assert "до 400 символов" in bot.recorded.messages[-1].text
        await bot.message(guest, "🎁" * 400)
        await bot.click(guest, bot.button("Добавить подарок"))
        await bot.message(guest, "Книга")
        await bot.click(guest, bot.button("Название"))
        await bot.message(guest, "Книга в переплёте")
        await bot.click(guest, bot.button("Описание"))
        await bot.message(guest, "Издание с иллюстрациями")
        await bot.click(guest, bot.button("Ссылка"))
        await bot.message(guest, "https://example.com/gift")
        await bot.click(guest, bot.button("К вишлисту"))
        assert "🎁" * 400 in bot.recorded.messages[-1].text
        assert "Книга в переплёте" in bot.recorded.messages[-1].text
        assert "Издание с иллюстрациями" in bot.recorded.messages[-1].text
        markup = bot.recorded.messages[-1].reply_markup
        assert markup is not None
        assert any(
            button.url == "https://example.com/gift"
            for row in markup.inline_keyboard
            for button in row
        )
        await bot.click(guest, bot.button("Добавить подарок"))
        await bot.message(guest, "Лишний подарок")
        await bot.click(guest, bot.button("Удалить подарок"))
        await bot.click(guest, bot.button("Удалить"))
        assert "1 из 1" in bot.recorded.messages[-1].text
        await bot.click(owner, owner_room)
        await bot.click(owner, bot.button("Провести жеребьёвку"))
        await bot.click(owner, bot.button("Подтвердить"))
        await bot.click(owner, bot.button("Открыть конверт"))
        assert f"User {guest}" in bot.recorded.messages[-1].text
        assert "Книга в переплёте" in bot.recorded.messages[-1].text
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
        await bot.click(owner, bot.button("Compose smoke"))
        await bot.click(owner, bot.button("Мой получатель"))
        assert f"User {guest}" in bot.recorded.messages[-1].text
        await bot.message(owner, "/status")
        assert "нет доступа" in bot.recorded.messages[-1].text


@pytest.mark.asyncio
async def test_menu_navigation_edits_and_closes_the_same_message() -> None:
    def api(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/v1/auth/telegram":
            return exchange(request)
        assert request.url.path == "/api/v1/rooms"
        return httpx.Response(200, json=[])

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.message(1001, "/menu")
        menu = bot.recorded.last_message[1001]
        assert menu.reply_markup is not None
        assert menu.reply_markup.inline_keyboard[-1][0].text == "🚫 Закрыть"
        await bot.click(1001, bot.button("Мои комнаты"))
        assert bot.recorded.edits[-1].message_id == menu.message_id
        assert bot.recorded.edits[-1].text == "Активные комнаты\nЗдесь пока нет комнат."
        await bot.click(1001, bot.button("В меню"))
        assert bot.recorded.edits[-1].message_id == menu.message_id
        assert len(bot.recorded.sent) == 1
        await bot.click(1001, bot.button("Закрыть"))
        assert bot.recorded.deleted[-1].message_id == menu.message_id


@pytest.mark.asyncio
@pytest.mark.parametrize("editable", [True, False])
async def test_edit_wishlist_photos_only_when_backend_allows_editing(editable: bool) -> None:
    item_id = uuid4()
    media = {
        "id": str(MEDIA_ID),
        "url": "https://santa.test/photo",
        "mime_type": "image/jpeg",
        "size_bytes": 64,
    }
    item: dict[str, Any] = {
        "id": str(item_id),
        "title": "Книга",
        "comment": None,
        "url": None,
        "position": 0,
        "media": [],
    }
    patches: list[dict[str, Any]] = []

    def api(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/internal/v1/auth/telegram":
            return exchange(request)
        if path == f"/api/v1/rooms/{ROOM_ID}":
            payload = room()
            caps = payload["capabilities"]
            assert isinstance(caps, dict)
            caps["edit_wishlist"] = editable
            return httpx.Response(200, json=payload)
        if path == f"/api/v1/rooms/{ROOM_ID}/wishlist/me":
            return httpx.Response(200, json={"items": [item], "comment": None})
        assert editable
        if path == "/api/v1/media":
            assert request.method == "POST"
            assert PHOTO_BYTES in request.read()
            return httpx.Response(201, json=media)
        assert path == f"/api/v1/wishlist/items/{item_id}"
        assert request.method == "PATCH"
        body = json.loads(request.content)
        patches.append(body)
        item["media"] = [media] if body["media_ids"] else []
        return httpx.Response(200, json=item)

    async with chat(httpx.MockTransport(api)) as bot:
        await bot.click(1001, Click(action=Action.WISHLIST, key=compact(ROOM_ID)).pack())
        if not editable:
            with pytest.raises(AssertionError, match="Missing button"):
                bot.button("Редактировать подарок")
            forged = Click(action=Action.GIFT_PHOTO, key=compact(ROOM_ID), extra=compact(item_id))
            await bot.click(1001, forged.pack())
            assert "нет доступа" in bot.recorded.messages[-1].text
            return
        await bot.click(1001, bot.button("Редактировать подарок"))
        await bot.click(1001, bot.button("Добавить фото"))
        await bot.photo(1001)
        assert "Фото — 1" in bot.recorded.messages[-1].text
        await bot.click(1001, bot.button("Убрать фото"))
        await bot.message(1001, "2")
        assert "Введите номера фото" in bot.recorded.messages[-1].text
        await bot.message(1001, "1")
        assert "Фото — 1" not in bot.recorded.messages[-1].text
        assert patches == [{"media_ids": [str(MEDIA_ID)]}, {"media_ids": []}]
