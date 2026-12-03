from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, MessageEntity

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.draw import set_gift_ready, start_draw
from bot.api_client.generated.api.memberships import (
    demote_admin,
    list_members,
    promote_member,
    remove_member,
    set_participation,
)
from bot.api_client.generated.api.notifications import request_reminder
from bot.api_client.generated.api.rooms import (
    cancel_room,
    complete_room,
    get_room,
    leave_room,
    list_rooms,
)
from bot.api_client.generated.models import (
    AssignmentState,
    GiftReadyRequest,
    JobAccepted,
    ListRoomsScope,
    Membership,
    ParticipationRequest,
    Role,
    RoomDetail,
    RoomStatus,
    RoomSummary,
)
from bot.config import Settings
from bot.handlers.common import StaleAction, show_screen
from bot.keyboards.actions import Action, Click, back, button, expand, keyboard
from bot.keyboards.rooms import room_keyboard
from bot.presenters.rooms import room_text, rules, telegram_profile_entity

PAGE_SIZE = 8


def page_offset(raw: str) -> int:
    if not raw:
        return 0
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 10:
        raise StaleAction
    return int(raw)


async def fetch_room(api: UserAPI, room_id: UUID) -> RoomDetail:
    return await api.model(
        lambda client: get_room.asyncio_detailed(room_id, client=client), RoomDetail
    )


async def show_room(target: Message | CallbackQuery, room: RoomDetail, settings: Settings) -> None:
    await show_screen(
        target, room_text(room), reply_markup=room_keyboard(room, settings.web_origin)
    )


async def show_rooms(
    target: Message | CallbackQuery, api: UserAPI, history: bool, offset: int = 0
) -> None:
    scope = ListRoomsScope.HISTORY if history else ListRoomsScope.ACTIVE
    result = await api.list_of(
        lambda client: list_rooms.asyncio_detailed(
            client=client,
            scope=scope,
            limit=PAGE_SIZE + 1,
            offset=offset,
        ),
        RoomSummary,
    )
    screen = Action.HISTORY if history else Action.ROOMS
    title = "История комнат" if history else "Активные комнаты"
    rows = [[button(room.name, Action.ROOM, room.id)] for room in result[:PAGE_SIZE]]
    previous_next = []
    if offset:
        previous_next.append(button("Назад", screen, str(max(0, offset - PAGE_SIZE))))
    if len(result) > PAGE_SIZE:
        previous_next.append(button("Дальше", screen, str(offset + PAGE_SIZE)))
    if previous_next:
        rows.append(previous_next)
    if not result:
        title += "\nЗдесь пока нет комнат."
    rows.append([button("В меню", Action.MENU)])
    await show_screen(target, title, reply_markup=keyboard(*rows))


async def rooms_command(message: Message, api: UserAPI) -> None:
    command = (message.text or "").split(maxsplit=1)[0].split("@")[0].lower()
    await show_rooms(message, api, command == "/history")


async def rooms_button(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    await show_rooms(
        query,
        api,
        callback_data.action == Action.HISTORY,
        page_offset(callback_data.key),
    )


async def room_button(
    query: CallbackQuery, callback_data: Click, api: UserAPI, settings: Settings
) -> None:
    await show_room(query, await fetch_room(api, expand(callback_data.key)), settings)


async def rules_button(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room = await fetch_room(api, expand(callback_data.key))
    await show_screen(query, f"{room.name}\n\n{rules(room.settings)}", reply_markup=back(room.id))


async def fetch_members(api: UserAPI, room_id: UUID) -> list[Membership]:
    return await api.list_of(
        lambda client: list_members.asyncio_detailed(room_id, client=client), Membership
    )


async def members(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    room = await fetch_room(api, room_id)
    action = callback_data.action
    removing = action == Action.REMOVE_SELECT
    transferring = action == Action.TRANSFER_SELECT
    managing_admins = action in {Action.ADMINS, Action.TRANSFER_SELECT}
    if (removing and not room.capabilities.manage_members) or (
        managing_admins and not room.capabilities.manage_admins
    ):
        await show_screen(
            query, "Состав комнаты сейчас закрыт для изменений.", reply_markup=back(room_id)
        )
        return
    offset = page_offset(callback_data.extra)
    result = await fetch_members(api, room_id)
    if removing or managing_admins:
        result = [member for member in result if member.id != room.my_membership.id]
    if removing or transferring:
        result = [member for member in result if member.role != Role.ADMIN]
    page = result[offset : offset + PAGE_SIZE]
    entities: list[MessageEntity] = []
    if removing:
        rows = [
            [button(member.display_name[:55], Action.REMOVE, room_id, member.id)] for member in page
        ]
        text = "Выберите участника для удаления." if page else "Участники для удаления не найдены."
    elif transferring:
        rows = [
            [button(member.display_name[:55], Action.TRANSFER, room_id, member.id)]
            for member in page
        ]
        text = (
            "Выберите, кому передать управление комнатой."
            if result
            else "Сейчас в комнате нет участников, которым можно передать управление."
        )
    elif managing_admins:
        rows = [
            [
                button(
                    f"{member.display_name[:50]} · "
                    f"{'админ' if member.role == Role.ADMIN else 'участник'}",
                    Action.ADMIN_DEMOTE if member.role == Role.ADMIN else Action.ADMIN_PROMOTE,
                    room_id,
                    member.id,
                )
            ]
            for member in page
        ]
        text = (
            "Выберите, кому назначить или снять права администратора."
            if page
            else "В комнате пока нет других участников."
        )
    else:
        rows = []
        roles = {"admin": "администратор", "member": "участник комнаты"}
        lines = ["Участники комнаты"]
        for member in page:
            lines.append(f"{member.display_name} · {roles[member.role.value]}")
            username = member.telegram_username
            if isinstance(username, str) and username:
                entities.append(telegram_profile_entity(username, "\n".join(lines) + "\n"))
                lines.append(f"@{username}")
        text = "\n".join(lines)
        if room.capabilities.manage_members:
            rows.append([button("Удалить участника", Action.REMOVE_SELECT, room_id)])
        if room.capabilities.manage_admins:
            rows.append([button("Администраторы", Action.ADMINS, room_id)])
    navigation = []
    if offset:
        navigation.append(button("Назад", action, room_id, str(max(0, offset - PAGE_SIZE))))
    if len(result) > offset + PAGE_SIZE:
        navigation.append(button("Дальше", action, room_id, str(offset + PAGE_SIZE)))
    if navigation:
        rows.append(navigation)
    rows.append([button("К комнате", Action.ROOM, room_id)])
    await show_screen(query, text, entities=entities or None, reply_markup=keyboard(*rows))


async def confirm_role(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id, member_id = expand(callback_data.key), expand(callback_data.extra)
    room = await fetch_room(api, room_id)
    if not room.capabilities.manage_admins or member_id == room.my_membership.id:
        raise StaleAction
    target = next(
        (member for member in await fetch_members(api, room_id) if member.id == member_id), None
    )
    if target is None:
        raise StaleAction
    transferring = callback_data.action == Action.TRANSFER
    promoting = callback_data.action != Action.ADMIN_DEMOTE
    if promoting == (target.role == Role.ADMIN):
        raise StaleAction
    action = Action.ADMIN_PROMOTE_CONFIRM if promoting else Action.ADMIN_DEMOTE_CONFIRM
    question = (
        f"Назначить «{target.display_name}» администратором?"
        if promoting
        else f"Снять права администратора у «{target.display_name}»?"
    )
    if transferring:
        action = Action.TRANSFER_CONFIRM
        question = f"Передать управление участнику «{target.display_name}»?"
    await show_screen(
        query,
        question,
        reply_markup=keyboard(
            [button("Подтвердить", action, room_id, member_id)],
            [button("Назад", Action.TRANSFER_SELECT if transferring else Action.ADMINS, room_id)],
        ),
    )


async def change_role(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id, member_id = expand(callback_data.key), expand(callback_data.extra)
    promoting = callback_data.action != Action.ADMIN_DEMOTE_CONFIRM
    operation = promote_member.asyncio_detailed if promoting else demote_admin.asyncio_detailed
    member = await api.model(
        lambda client: operation(room_id, member_id, client=client), Membership
    )
    if callback_data.action == Action.TRANSFER_CONFIRM:
        room = await fetch_room(api, room_id)
        await show_leave(query, room, f"«{member.display_name}» теперь администратор.\n\n")
        return
    notice = "Права администратора выданы." if promoting else "Права администратора сняты."
    await show_screen(
        query,
        f"{member.display_name}\n{notice}",
        reply_markup=keyboard(
            [button("Администраторы", Action.ADMINS, room_id)],
            [button("К комнате", Action.ROOM, room_id)],
        ),
    )


CONFIRMATIONS = {
    Action.DRAW: (
        Action.DRAW_CONFIRM,
        "Провести жеребьёвку? После неё состав комнаты закрывается.",
    ),
    Action.COMPLETE: (Action.COMPLETE_CONFIRM, "Завершить комнату? Она перейдёт в историю."),
    Action.CANCEL: (Action.CANCEL_CONFIRM, "Отменить эту комнату?"),
    Action.REMOVE: (Action.REMOVE_CONFIRM, "Удалить выбранного участника?"),
}


async def ask_for_confirmation(query: CallbackQuery, callback_data: Click) -> None:
    room_id = expand(callback_data.key)
    action, question = CONFIRMATIONS[callback_data.action]
    member = expand(callback_data.extra) if action == Action.REMOVE_CONFIRM else ""
    await show_screen(
        query,
        question,
        reply_markup=keyboard(
            [button("Подтвердить", action, room_id, member)],
            [button("К комнате", Action.ROOM, room_id)],
        ),
    )


async def room_mutation(
    query: CallbackQuery,
    callback_data: Click,
    api: UserAPI,
    settings: Settings,
) -> None:
    room_id = expand(callback_data.key)
    operations = {
        Action.DRAW_CONFIRM: start_draw.asyncio_detailed,
        Action.COMPLETE_CONFIRM: complete_room.asyncio_detailed,
        Action.CANCEL_CONFIRM: cancel_room.asyncio_detailed,
    }
    operation = operations[callback_data.action]
    result = await api.model(lambda client: operation(room_id, client=client), RoomDetail)
    await show_room(query, result, settings)


async def show_leave(query: CallbackQuery, room: RoomDetail, notice: str = "") -> None:
    caps = room.capabilities
    if caps.leave_room:
        text = "Выйти из этой комнаты?"
        if caps.manage_admins and not notice:
            text += "\nЕсли вы один в комнате, она будет отменена после выхода."
        rows = [[button("Подтвердить выход", Action.LEAVE_CONFIRM, room.id)]]
    elif room.status == RoomStatus.REGISTRATION and caps.manage_admins:
        text = "Вы единственный администратор. Перед выходом передайте управление участнику."
        rows = [[button("Выбрать участника", Action.TRANSFER_SELECT, room.id)]]
    else:
        text = "Выйти из комнаты сейчас нельзя."
        rows = []
    await show_screen(
        query,
        notice + text,
        reply_markup=keyboard(*rows, [button("К комнате", Action.ROOM, room.id)]),
    )


async def ask_to_leave(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    await show_leave(query, await fetch_room(api, expand(callback_data.key)))


async def leave(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    try:
        await api.command(lambda client: leave_room.asyncio_detailed(room_id, client=client))
    except BackendError as error:
        if error.code not in {"last_admin", "registration_closed"}:
            raise
        await show_leave(query, await fetch_room(api, room_id))
        return
    await show_screen(
        query,
        "Вы вышли из комнаты.",
        reply_markup=keyboard(
            [button("Мои комнаты", Action.ROOMS)],
        ),
    )


async def remove(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id, member_id = expand(callback_data.key), expand(callback_data.extra)
    await api.command(
        lambda client: remove_member.asyncio_detailed(room_id, member_id, client=client)
    )
    await show_screen(query, "Участник удалён.", reply_markup=back(room_id))


async def participation(
    query: CallbackQuery,
    callback_data: Click,
    api: UserAPI,
    settings: Settings,
) -> None:
    room_id = expand(callback_data.key)
    body = ParticipationRequest(callback_data.action == Action.PARTICIPATE)
    await api.model(
        lambda client: set_participation.asyncio_detailed(room_id, client=client, body=body),
        Membership,
    )
    await show_room(query, await fetch_room(api, room_id), settings)


async def remind(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    try:
        await api.model(
            lambda client: request_reminder.asyncio_detailed(room_id, client=client), JobAccepted
        )
        message = "Напоминания поставлены в очередь."
    except BackendError as error:
        if error.status != 429:
            raise
        remaining = max(1, error.retry_after if error.retry_after is not None else 900)
        wait = f"{remaining} сек." if remaining < 60 else f"{(remaining + 59) // 60} мин."
        message = f"Для этой комнаты уже поставили напоминание. Повтори через {wait}"
    await show_screen(query, message, reply_markup=back(room_id))


async def ready(
    query: CallbackQuery,
    callback_data: Click,
    api: UserAPI,
    settings: Settings,
) -> None:
    room_id = expand(callback_data.key)
    body = GiftReadyRequest(callback_data.action == Action.READY)
    await api.model(
        lambda client: set_gift_ready.asyncio_detailed(room_id, client=client, body=body),
        AssignmentState,
    )
    await show_room(query, await fetch_room(api, room_id), settings)


def build_router() -> Router:
    router = Router(name="rooms")
    router.message.register(rooms_command, Command("rooms", "history"))
    router.callback_query.register(
        rooms_button, Click.filter(F.action.in_({Action.ROOMS, Action.HISTORY}))
    )
    router.callback_query.register(room_button, Click.filter(F.action == Action.ROOM))
    router.callback_query.register(rules_button, Click.filter(F.action == Action.RULES))
    router.callback_query.register(
        members,
        Click.filter(
            F.action.in_(
                {Action.MEMBERS, Action.REMOVE_SELECT, Action.ADMINS, Action.TRANSFER_SELECT}
            )
        ),
    )
    router.callback_query.register(
        confirm_role,
        Click.filter(F.action.in_({Action.ADMIN_PROMOTE, Action.ADMIN_DEMOTE, Action.TRANSFER})),
    )
    router.callback_query.register(
        change_role,
        Click.filter(
            F.action.in_(
                {Action.ADMIN_PROMOTE_CONFIRM, Action.ADMIN_DEMOTE_CONFIRM, Action.TRANSFER_CONFIRM}
            )
        ),
    )
    router.callback_query.register(
        ask_for_confirmation, Click.filter(F.action.in_(set(CONFIRMATIONS)))
    )
    router.callback_query.register(
        room_mutation,
        Click.filter(
            F.action.in_({Action.DRAW_CONFIRM, Action.COMPLETE_CONFIRM, Action.CANCEL_CONFIRM})
        ),
    )
    router.callback_query.register(ask_to_leave, Click.filter(F.action == Action.LEAVE))
    router.callback_query.register(leave, Click.filter(F.action == Action.LEAVE_CONFIRM))
    router.callback_query.register(remove, Click.filter(F.action == Action.REMOVE_CONFIRM))
    router.callback_query.register(
        participation, Click.filter(F.action.in_({Action.PARTICIPATE, Action.OBSERVE}))
    )
    router.callback_query.register(remind, Click.filter(F.action == Action.REMIND))
    router.callback_query.register(
        ready, Click.filter(F.action.in_({Action.READY, Action.NOT_READY}))
    )
    return router
