import re
from urllib.parse import parse_qs, urlsplit

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.api_client.backend import UserAPI
from bot.api_client.generated.api.invitations import preview_invitation
from bot.api_client.generated.api.rooms import join_room
from bot.api_client.generated.models import InvitationPreview, JoinRoomRequest, RoomDetail
from bot.config import Settings
from bot.handlers.common import StaleAction, chat_message
from bot.keyboards.actions import Action, Click, button, keyboard, stop
from bot.keyboards.rooms import room_keyboard
from bot.presenters.rooms import preview_text, room_text
from bot.states.dialogs import JoinDraft


def invitation_code(raw: str) -> str | None:
    value = raw.strip()
    try:
        if value.startswith("https://"):
            url = urlsplit(value)
            params = parse_qs(url.query, keep_blank_values=True, max_num_fields=16)
            codes = params.get("start", []) + params.get("startapp", [])
            value = codes[0] if url.netloc == "t.me" and len(codes) == 1 else ""
    except ValueError:
        return None
    value = value.upper()
    if not re.fullmatch(r"[A-Z2-7]{8}", value):
        return None
    return value


async def show_invitation_preview(message: Message, api: UserAPI, raw: str) -> bool:
    code = invitation_code(raw)
    if code is None:
        await message.answer("Введите код из 8 символов или пришлите ссылку t.me с кодом.")
        return False
    preview = await api.model(
        lambda client: preview_invitation.asyncio_detailed(code, client=client),
        InvitationPreview,
    )
    text = preview_text(preview)
    if preview.can_join:
        options = keyboard(
            [button("Подтвердить вступление", Action.JOIN_CONFIRM, code)],
            [button("В меню", Action.MENU)],
        )
    else:
        text += "\n\nСейчас вступить в эту комнату нельзя."
        options = keyboard([button("Мои комнаты", Action.ROOMS)])
    await message.answer(text, reply_markup=options)
    return True


async def ask_for_code(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(JoinDraft.code)
    await message.answer("Введите код из 8 символов или пришлите ссылку.", reply_markup=stop())


async def join_command(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    api: UserAPI,
) -> None:
    if command.args:
        await state.clear()
        await show_invitation_preview(message, api, command.args)
    else:
        await ask_for_code(message, state)


async def join_button(query: CallbackQuery, state: FSMContext) -> None:
    await ask_for_code(chat_message(query), state)


async def join_code(message: Message, state: FSMContext, api: UserAPI) -> None:
    if await show_invitation_preview(message, api, message.text or ""):
        await state.clear()


async def join_confirm(
    query: CallbackQuery, callback_data: Click, api: UserAPI, settings: Settings
) -> None:
    code = invitation_code(callback_data.key)
    if code is None:
        raise StaleAction
    room = await api.model(
        lambda client: join_room.asyncio_detailed(client=client, body=JoinRoomRequest(code)),
        RoomDetail,
    )
    await chat_message(query).answer(
        room_text(room), reply_markup=room_keyboard(room, settings.web_origin)
    )


def build_router() -> Router:
    router = Router(name="join")
    router.message.register(join_command, Command("join"))
    router.callback_query.register(join_button, Click.filter(F.action == Action.JOIN))
    router.message.register(join_code, JoinDraft.code, F.text & ~F.text.startswith("/"))
    router.callback_query.register(join_confirm, Click.filter(F.action == Action.JOIN_CONFIRM))
    return router
