from urllib.parse import urlencode
from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.invitations import (
    get_invitation,
    revoke_invitation,
    rotate_invitation,
)
from bot.api_client.generated.models import Invitation
from bot.handlers.common import StaleAction, chat_message
from bot.keyboards.actions import Action, Click, back, button, expand, keyboard, stop
from bot.states.dialogs import InviteDraft


async def invitation_for(api: UserAPI, room_id: UUID) -> Invitation:
    return await api.model(
        lambda client: get_invitation.asyncio_detailed(room_id, client=client),
        Invitation,
    )


def invite_text(invitation: Invitation) -> str:
    return f"Код приглашения — {invitation.code}\n{invitation.share_url}"


async def show_invitation(message: Message, room_id: UUID, invitation: Invitation) -> None:
    share = urlencode({"url": invitation.share_url})
    await message.answer(
        invite_text(invitation),
        reply_markup=keyboard(
            [
                InlineKeyboardButton(
                    text="Поделиться ссылкой", url=f"https://t.me/share/url?{share}"
                )
            ],
            [button("Свой текст и фото", Action.INVITE_CUSTOM, room_id)],
            [
                button("Обновить код", Action.ROTATE, room_id),
                button("Отозвать", Action.REVOKE, room_id),
            ],
            [button("К комнате", Action.ROOM, room_id)],
        ),
    )


async def invitation(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    message = chat_message(query)
    try:
        current = await invitation_for(api, room_id)
    except BackendError as error:
        if error.code != "invitation_not_found":
            raise
        await message.answer(
            "Действующего приглашения сейчас нет.",
            reply_markup=keyboard(
                [button("Создать новый код", Action.ROTATE, room_id)],
                [button("К комнате", Action.ROOM, room_id)],
            ),
        )
        return
    await show_invitation(message, room_id, current)


async def rotate(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    rotated = await api.model(
        lambda client: rotate_invitation.asyncio_detailed(room_id, client=client),
        Invitation,
    )
    await show_invitation(chat_message(query), room_id, rotated)


async def revoke(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    await api.command(lambda client: revoke_invitation.asyncio_detailed(room_id, client=client))
    await chat_message(query).answer(
        "Приглашение отозвано.",
        reply_markup=keyboard(
            [button("Создать новый код", Action.ROTATE, room_id)],
            [button("К комнате", Action.ROOM, room_id)],
        ),
    )


async def begin_custom(
    query: CallbackQuery,
    callback_data: Click,
    state: FSMContext,
    api: UserAPI,
) -> None:
    room_id = expand(callback_data.key)
    await invitation_for(api, room_id)
    await state.clear()
    await state.update_data(room_id=str(room_id))
    await state.set_state(InviteDraft.text)
    await chat_message(query).answer("Напишите текст приглашения.", reply_markup=stop())


async def custom_text(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text or len(text.encode("utf-16-le")) > 1300:
        await message.answer("Введите текст приглашения до 650 символов.", reply_markup=stop())
        return
    await state.update_data(text=text)
    await state.set_state(InviteDraft.photo)
    await message.answer(
        "Пришлите одно фото или пропустите этот шаг.",
        reply_markup=keyboard(
            [button("Без фото", Action.INVITE_NO_PHOTO)],
            [button("Прервать диалог", Action.STOP)],
        ),
    )


async def finish_custom(
    message: Message, state: FSMContext, api: UserAPI, photo: str | None
) -> None:
    data = await state.get_data()
    room_id, text = data.get("room_id"), data.get("text")
    if not isinstance(room_id, str) or not isinstance(text, str):
        raise StaleAction
    try:
        room = UUID(room_id)
    except ValueError:
        raise StaleAction from None
    invitation = await invitation_for(api, room)
    payload = f"{text}\n\n{invite_text(invitation)}"
    await state.clear()
    if photo is not None:
        await message.answer_photo(photo, caption=payload)
    else:
        await message.answer(payload)
    await message.answer("Перешлите это приглашение в нужный чат.", reply_markup=back(room))


async def custom_photo(message: Message, state: FSMContext, api: UserAPI) -> None:
    if message.photo:
        await finish_custom(message, state, api, message.photo[-1].file_id)


async def custom_no_photo(query: CallbackQuery, state: FSMContext, api: UserAPI) -> None:
    await finish_custom(chat_message(query), state, api, None)


def build_router() -> Router:
    router = Router(name="invitations")
    router.callback_query.register(invitation, Click.filter(F.action == Action.INVITATION))
    router.callback_query.register(rotate, Click.filter(F.action == Action.ROTATE))
    router.callback_query.register(revoke, Click.filter(F.action == Action.REVOKE))
    router.callback_query.register(begin_custom, Click.filter(F.action == Action.INVITE_CUSTOM))
    router.message.register(custom_text, InviteDraft.text, F.text & ~F.text.startswith("/"))
    router.message.register(custom_photo, InviteDraft.photo, F.photo)
    router.callback_query.register(
        custom_no_photo, InviteDraft.photo, Click.filter(F.action == Action.INVITE_NO_PHOTO)
    )
    return router
