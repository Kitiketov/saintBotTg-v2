import re
from secrets import token_hex
from typing import Any
from uuid import UUID, uuid4

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, StateFilter
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultCachedPhoto,
    Message,
)

from bot.api_client.backend import Backend, BackendError, UserAPI
from bot.api_client.generated.api.admin_publications import (
    confirm_broadcast,
    delete_publication,
    get_broadcast_audience,
    get_publication,
    save_publication,
)
from bot.api_client.generated.api.rooms import list_rooms
from bot.api_client.generated.models import (
    BroadcastAudience,
    ConfirmBroadcastRequest,
    ListRoomsScope,
    PublicationContent,
    PublicationRequest,
    PublicationRequestKind,
    PublicationView,
    PublicationViewKind,
    Role,
    RoomStatus,
    RoomSummary,
)
from bot.handlers.common import StaleAction, chat_message
from bot.keyboards.actions import compact, expand, keyboard
from bot.presenters.publications import inline_result, original, send_preview


class PreparePublication(StatesGroup):
    source = State()
    preview = State()
    button = State()
    confirm = State()


class PublicationClick(CallbackData, prefix="pub"):
    action: str
    id: str = ""
    revision: int = 0
    extra: str = ""


def control(
    text: str,
    action: str,
    draft: PublicationView | None = None,
    extra: str = "",
) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=text,
        callback_data=PublicationClick(
            action=action,
            id=compact(draft.id) if draft else "",
            revision=draft.revision if draft else 0,
            extra=extra,
        ).pack(),
    )


async def audience(api: UserAPI) -> int:
    result = await api.model(
        lambda client: get_broadcast_audience.asyncio_detailed(client=client), BroadcastAudience
    )
    return result.count


def draft_from(data: dict[str, Any]) -> PublicationView | None:
    return PublicationView.from_dict(data["draft"]) if "draft" in data else None


async def discard(state: FSMContext, api: UserAPI) -> None:
    draft = draft_from(await state.get_data())
    if draft:
        try:
            await api.command(
                lambda client: delete_publication.asyncio_detailed(
                    draft.id, client=client, revision=draft.revision
                )
            )
        except BackendError as error:
            if error.status not in (404, 409):
                raise
    await state.clear()


async def admin(message: Message, api: UserAPI) -> None:
    await audience(api)
    await message.answer(
        "Администрирование",
        reply_markup=keyboard(
            [control("Кастомное приглашение", "invite")],
            [control("Массовая рассылка", "broadcast")],
        ),
    )


async def start(
    message: Message,
    state: FSMContext,
    api: UserAPI,
    kind: PublicationRequestKind,
) -> None:
    await audience(api)
    await discard(state, api)
    await state.set_data({"kind": kind.value, "id": str(uuid4())})
    await state.set_state(PreparePublication.source)
    await prompt_source(message, kind)


async def prompt_source(message: Message, kind: PublicationRequestKind) -> None:
    if kind is PublicationRequestKind.INVITE:
        await message.answer("Пришлите готовый текст или одно фото с подписью. Отмена — /cancel.")
    else:
        await message.answer("Пришлите или перешлите текст либо одно фото. Отмена — /cancel.")


async def invite(message: Message, state: FSMContext, api: UserAPI) -> None:
    await start(message, state, api, PublicationRequestKind.INVITE)


async def post(message: Message, state: FSMContext, api: UserAPI) -> None:
    await start(message, state, api, PublicationRequestKind.BROADCAST)


async def cancel(message: Message, state: FSMContext, api: UserAPI) -> None:
    await discard(state, api)
    await message.answer("Черновик отменён. /admin — административное меню.")


async def save(
    message: Message,
    state: FSMContext,
    api: UserAPI,
    content: dict[str, Any],
    room: UUID | None,
) -> None:
    data = await state.get_data()
    previous = draft_from(data)
    kind = PublicationRequestKind(data["kind"])
    if kind is PublicationRequestKind.INVITE:
        content.pop("button_url", None)
    body = PublicationRequest(
        kind, previous.revision if previous else 0, PublicationContent.from_dict(content), room
    )
    publication_id = UUID(data["id"])
    try:
        result = await api.model(
            lambda client: save_publication.asyncio_detailed(
                publication_id, client=client, body=body
            ),
            PublicationView,
        )
    except BackendError as error:
        if error.status != 422:
            raise
        await message.answer("Проверьте длину текста и кнопки. Для кнопки нужна ссылка HTTP(S).")
        return
    await state.update_data(draft=result.to_dict(), ticket=None)
    await state.set_state(PreparePublication.preview)
    await show_preview(message, result, api)


async def show_preview(message: Message, draft: PublicationView, api: UserAPI) -> None:
    await send_preview(message, draft)
    replace = [control("Заменить сообщение", "replace", draft)]
    if draft.kind is PublicationViewKind.INVITE:
        if not draft.inline_query or " " not in draft.inline_query:
            raise StaleAction
        query = draft.inline_query.split(" ", 1)[1]
        share = InlineKeyboardButton(text="Поделиться", switch_inline_query=query)
        markup = keyboard(
            [share],
            [control("Название кнопки", "button", draft)],
            [control("Выбрать комнату", "rooms", draft)],
            *([[control("Главный экран", "home", draft)]] if draft.room_id else []),
            replace,
        )
        await message.answer("Приглашение готово.", reply_markup=markup)
    else:
        count = await audience(api)
        await message.answer(
            f"Потенциальных получателей: {count}.",
            reply_markup=keyboard(
                [control("Кнопка-ссылка", "button", draft), control("Тест себе", "test", draft)],
                replace,
                [control("Отправить всем", "review", draft)],
            ),
        )


async def source(message: Message, state: FSMContext, api: UserAPI) -> None:
    content = original(message)
    if content is None:
        await message.answer("Пришлите одно фото или текст. Отмена — /cancel.")
        return
    draft = draft_from(await state.get_data())
    if draft:
        for field in ("button_text", "button_url"):
            content[field] = draft.content.to_dict().get(field)
    await save(message, state, api, content, draft.room_id if draft else None)


async def set_button(message: Message, state: FSMContext, api: UserAPI) -> None:
    draft = draft_from(await state.get_data())
    if draft is None or message.text is None:
        raise StaleAction
    value = message.text.strip()
    content = draft.content.to_dict()
    if draft.kind is PublicationViewKind.INVITE:
        content["button_text"] = value
    elif value == "-":
        content.update(button_text=None, button_url=None)
    else:
        lines = value.splitlines()
        if len(lines) != 2:
            await message.answer("Напишите название и URL на двух строках или отправьте «-».")
            return
        content.update(button_text=lines[0].strip(), button_url=lines[1].strip())
    await save(message, state, api, content, draft.room_id)


async def rooms(message: Message, draft: PublicationView, api: UserAPI, offset: int) -> None:
    choices = await api.list_of(
        lambda client: list_rooms.asyncio_detailed(
            client=client, scope=ListRoomsScope.ACTIVE, limit=30, offset=offset
        ),
        RoomSummary,
    )
    rows = [
        [control(room.name, "room", draft, compact(room.id))]
        for room in choices
        if room.status is RoomStatus.REGISTRATION and room.my_membership.role is Role.ADMIN
    ]
    if len(choices) == 30:
        rows.append([control("Ещё комнаты", "rooms", draft, str(offset + 30))])
    rows.append([control("Назад", "preview", draft)])
    await message.answer(
        "Выберите комнату с действующим приглашением.", reply_markup=keyboard(*rows)
    )


async def clicked(
    query: CallbackQuery,
    callback_data: PublicationClick,
    state: FSMContext,
    api: UserAPI,
) -> None:
    message = chat_message(query)
    action = callback_data.action
    if action in ("invite", "broadcast"):
        await start(message, state, api, PublicationRequestKind(action))
        return
    data = await state.get_data()
    draft = draft_from(data)
    if (
        draft is None
        or compact(draft.id) != callback_data.id
        or draft.revision != callback_data.revision
    ):
        raise StaleAction
    phase = await state.get_state()
    if action == "confirm":
        if phase != PreparePublication.confirm.state or data.get("ticket") != callback_data.extra:
            raise StaleAction
        result = await api.model(
            lambda client: confirm_broadcast.asyncio_detailed(
                draft.id, client=client, body=ConfirmBroadcastRequest(draft.revision)
            ),
            BroadcastAudience,
        )
        await state.clear()
        await message.answer(f"Рассылка поставлена в очередь. Получателей: {result.count}.")
        return
    if phase not in (PreparePublication.preview.state, PreparePublication.confirm.state):
        raise StaleAction
    await state.update_data(ticket=None)
    await state.set_state(PreparePublication.preview)
    if action == "replace":
        await state.set_state(PreparePublication.source)
        await prompt_source(message, PublicationRequestKind(draft.kind.value))
    elif action == "button":
        await state.set_state(PreparePublication.button)
        await message.answer(
            "Введите название кнопки."
            if draft.kind is PublicationViewKind.INVITE
            else "Введите название и URL на двух строках. Чтобы убрать кнопку, отправьте «-»."
        )
    elif action == "preview":
        await show_preview(message, draft, api)
    elif action in ("rooms", "room", "home") and draft.kind is PublicationViewKind.INVITE:
        if action == "rooms":
            await rooms(message, draft, api, int(callback_data.extra or "0"))
        else:
            room_id = expand(callback_data.extra) if action == "room" else None
            await save(message, state, api, draft.content.to_dict(), room_id)
    elif action in ("test", "review") and draft.kind is PublicationViewKind.BROADCAST:
        if action == "test":
            await audience(api)
            await send_preview(message, draft)
        else:
            count = await audience(api)
            ticket = token_hex(6)
            await state.update_data(ticket=ticket)
            await state.set_state(PreparePublication.confirm)
            await message.answer(
                f"Подтвердите отправку всем. Потенциальных получателей: {count}.",
                reply_markup=keyboard(
                    [control("Подтвердить рассылку", "confirm", draft, ticket)],
                    [control("Назад к черновику", "preview", draft)],
                ),
            )
    else:
        raise StaleAction


def inline_router(backend: Backend) -> Router:
    router = Router(name="publication-inline")

    @router.inline_query()
    async def inline(query: InlineQuery) -> None:
        match = re.fullmatch(r"invite_([0-9a-f]{32})", query.query.strip())
        result: InlineQueryResultArticle | InlineQueryResultCachedPhoto | None = None
        if match and not query.from_user.is_bot:
            user = query.from_user
            api = UserAPI(backend, user.id, user.full_name, user.username)
            try:
                publication_id = UUID(hex=match[1])
                draft = await api.model(
                    lambda client: get_publication.asyncio_detailed(publication_id, client=client),
                    PublicationView,
                )
                if draft.kind is PublicationViewKind.INVITE:
                    result = inline_result(draft)
            except BackendError:
                pass
        try:
            await query.answer(
                [result] if result is not None else [], cache_time=0, is_personal=True
            )
        except TelegramAPIError:
            pass

    return router


def build_router() -> Router:
    router = Router(name="publications")
    router.message.register(admin, Command("admin"))
    router.message.register(invite, Command("invite"))
    router.message.register(post, Command("post"))
    router.message.register(cancel, StateFilter(PreparePublication), Command("cancel"))
    router.callback_query.register(clicked, PublicationClick.filter())
    router.message.register(
        source,
        PreparePublication.source,
        lambda message: not (message.text or "").startswith("/") or message.forward_origin,
    )
    router.message.register(set_button, PreparePublication.button, F.text & ~F.text.startswith("/"))
    return router
