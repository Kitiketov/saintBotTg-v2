from urllib.parse import urlencode
from uuid import UUID

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from bot.api_client.generated.models import RoomDetail
from bot.keyboards.actions import Action, button, keyboard


def mini_app(
    origin: str, text: str, room_id: UUID | None = None, screen: str = ""
) -> InlineKeyboardButton:
    if room_id is None:
        url = f"{origin}/"
    else:
        params = {"room_id": str(room_id)}
        if screen:
            params["screen"] = screen
        url = f"{origin}/?{urlencode(params)}"
    return InlineKeyboardButton(text=f"📱 {text}", web_app=WebAppInfo(url=url))


def menu(origin: str | None) -> InlineKeyboardMarkup:
    rows = [
        [button("Мои комнаты", Action.ROOMS), button("История", Action.HISTORY)],
        [button("Создать комнату", Action.CREATE), button("Вступить", Action.JOIN)],
        [button("Мой профиль", Action.PROFILE)],
    ]
    if origin:
        rows.append([mini_app(origin, "Открыть Mini App")])
    return keyboard(*rows)


def room_keyboard(room: RoomDetail, origin: str | None) -> InlineKeyboardMarkup:
    caps = room.capabilities
    rows = [
        [button("Правила", Action.RULES, room.id), button("Участники", Action.MEMBERS, room.id)],
        [button("Мой вишлист", Action.WISHLIST, room.id)],
    ]
    if caps.rotate_invitation:
        rows.append([button("Приглашение", Action.INVITATION, room.id)])
    if caps.start_draw:
        rows.append([button("Провести жеребьёвку", Action.DRAW, room.id)])
    if caps.reveal_recipient:
        rows.append([button("Открыть конверт", Action.REVEAL, room.id)])
    if room.assignment and room.assignment.revealed:
        rows.append([button("Мой получатель", Action.RECIPIENT, room.id)])
    if caps.mark_gift_ready and room.assignment is not None:
        ready = room.assignment.gift_ready
        rows.append(
            [
                button(
                    "Снять готовность" if ready else "Подарок готов",
                    Action.NOT_READY if ready else Action.READY,
                    room.id,
                )
            ]
        )
    if caps.send_reminder:
        rows.append([button("Напомнить участникам", Action.REMIND, room.id)])
    if caps.set_participation is True:
        participates = room.my_membership.participates
        rows.append(
            [
                button(
                    "Приостановить участие" if participates else "Участвовать в обмене",
                    Action.OBSERVE if participates else Action.PARTICIPATE,
                    room.id,
                )
            ]
        )
    if caps.edit_settings:
        rows.append([button("Настройки комнаты", Action.SETTINGS, room.id)])
    if caps.manage_admins:
        rows.append([button("Администраторы", Action.ADMINS, room.id)])
    if caps.leave_room or caps.manage_admins:
        rows.append([button("Выйти", Action.LEAVE, room.id)])
    if caps.cancel_room is True:
        rows.append([button("Отменить комнату", Action.CANCEL, room.id)])
    if caps.complete_room:
        rows.append([button("Завершить комнату", Action.COMPLETE, room.id)])
    if origin:
        rows.append([mini_app(origin, "Открыть комнату в Mini App", room.id)])
    rows.append([button("В меню", Action.MENU)])
    return keyboard(*rows)
