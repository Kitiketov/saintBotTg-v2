from uuid import UUID

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.draw import get_recipient, reveal_recipient
from bot.api_client.generated.api.media import get_media_content
from bot.api_client.generated.api.wishlist import get_my_wishlist
from bot.api_client.generated.models import RevealedAssignment, Wishlist
from bot.api_client.generated.types import File
from bot.config import Settings
from bot.handlers.common import chat_message
from bot.handlers.rooms import fetch_room, page_offset
from bot.keyboards.actions import Action, Click, expand, keyboard
from bot.keyboards.rooms import mini_app
from bot.presenters.wishlists import show_wishlist


def pages(value: str) -> tuple[int, int]:
    card, _, photo = value.partition(".")
    return page_offset(card), page_offset(photo)


async def fetch_wishlist(api: UserAPI, room_id: UUID) -> Wishlist:
    return await api.model(
        lambda client: get_my_wishlist.asyncio_detailed(room_id, client=client),
        Wishlist,
    )


async def show_my_wishlist(
    target: Message | CallbackQuery,
    room_id: UUID,
    wishlist: Wishlist,
    settings: Settings,
    *,
    editable: bool,
    card: int = 0,
    photo: int = 0,
) -> None:
    editor = (
        mini_app(settings.web_origin, "Открыть вишлист в Mini App", room_id, "wishlist")
        if settings.web_origin and editable
        else None
    )
    await show_wishlist(
        target,
        room_id,
        Action.WISHLIST,
        "Мой вишлист",
        wishlist,
        item_index=card,
        photo_offset=photo,
        editor=editor,
        editable=editable,
    )


async def my_wishlist(
    query: CallbackQuery,
    callback_data: Click,
    api: UserAPI,
    settings: Settings,
) -> None:
    room_id = expand(callback_data.key)
    room = await fetch_room(api, room_id)
    wishlist = await fetch_wishlist(api, room_id)
    card, photo = pages(callback_data.extra)
    await show_my_wishlist(
        query,
        room_id,
        wishlist,
        settings,
        card=card,
        photo=photo,
        editable=room.capabilities.edit_wishlist,
    )


async def recipient(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    room_id = expand(callback_data.key)
    operation = reveal_recipient if callback_data.action == Action.REVEAL else get_recipient
    result = await api.model(
        lambda client: operation.asyncio_detailed(room_id, client=client),
        RevealedAssignment,
    )
    username = result.recipient_telegram_username
    card, photo = pages(callback_data.extra)
    await show_wishlist(
        query,
        room_id,
        Action.RECIPIENT,
        "Ваш получатель — ",
        result.wishlist,
        item_index=card,
        photo_offset=photo,
        telegram_username=username if isinstance(username, str) else None,
        recipient_name=result.recipient.display_name,
    )


async def photo(query: CallbackQuery, callback_data: Click, api: UserAPI) -> None:
    media_id = expand(callback_data.key)
    file = await api.model(
        lambda client: get_media_content.asyncio_detailed(media_id, client=client),
        File,
    )
    with file.payload:
        data = file.payload.read(10_000_001)
    if len(data) > 10_000_000 or not data.startswith(b"\xff\xd8"):
        raise BackendError(502, "invalid_backend_response", api.request_id)
    await chat_message(query).answer_photo(
        BufferedInputFile(data, filename="wishlist.jpg"),
        protect_content=True,
        reply_markup=keyboard(),
    )


def build_router() -> Router:
    router = Router(name="wishlists")
    router.callback_query.register(my_wishlist, Click.filter(F.action == Action.WISHLIST))
    router.callback_query.register(
        recipient, Click.filter(F.action.in_({Action.REVEAL, Action.RECIPIENT}))
    )
    router.callback_query.register(photo, Click.filter(F.action == Action.PHOTO))
    return router
