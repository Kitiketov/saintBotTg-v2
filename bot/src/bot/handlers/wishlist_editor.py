from io import BytesIO
from uuid import UUID, uuid4

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.media import upload_media
from bot.api_client.generated.api.wishlist import (
    add_wishlist_item,
    delete_wishlist_item,
    update_my_wishlist,
    update_wishlist_item,
)
from bot.api_client.generated.models import (
    Media,
    UploadMediaBody,
    Wishlist,
    WishlistItem,
    WishlistItemPatch,
    WishlistItemRequest,
    WishlistPatch,
)
from bot.api_client.generated.types import File
from bot.config import Settings
from bot.handlers.common import StaleAction, show_screen
from bot.handlers.rooms import fetch_room
from bot.handlers.wishlists import fetch_wishlist, show_my_wishlist
from bot.keyboards.actions import Action, Click, button, expand, keyboard, stop
from bot.presenters.wishlists import clip
from bot.states.dialogs import WishlistDraft

MAX_TELEGRAM_PHOTO_BYTES = 20 * 1024 * 1024
MAX_WISHLIST_COMMENT = 400
MAX_GIFT_PHOTOS = 5
PHOTO_LIMIT_MESSAGE = "В одном подарке может быть до пяти фото."
ITEM_PROMPTS = {
    Action.GIFT_TITLE: "Введите новое название подарка.",
    Action.GIFT_COMMENT: "Введите описание подарка. Чтобы удалить описание, отправьте «-».",
    Action.GIFT_URL: "Пришлите ссылку HTTP(S). Чтобы удалить ссылку, отправьте «-».",
    Action.GIFT_PHOTO: "Пришлите фото одним сообщением.",
    Action.GIFT_UNLINK: "Введите номера фото, которые хотите убрать, через пробел.",
}
PROMPTS = {
    Action.WISH_COMMENT: (
        f"Введите общий комментарий до {MAX_WISHLIST_COMMENT} символов. Для удаления отправьте «-»."
    ),
    Action.GIFT_ADD: "Введите название нового подарка.",
    **ITEM_PROMPTS,
}


async def editable_wishlist(api: UserAPI, room_id: UUID) -> Wishlist:
    room = await fetch_room(api, room_id)
    if not room.capabilities.edit_wishlist:
        raise BackendError(403, "forbidden", api.request_id)
    return await fetch_wishlist(api, room_id)


def find_item(wishlist: Wishlist, item_id: UUID) -> WishlistItem:
    for item in wishlist.items:
        if item.id == item_id:
            return item
    raise StaleAction


async def show_item(target: Message | CallbackQuery, room_id: UUID, item: WishlistItem) -> None:
    text = [f"Подарок — {clip(item.title, 450)}"]
    if item.comment:
        text.append(clip(item.comment, 1250))
    if item.url:
        text.append(clip(item.url, 700))
    rows = [
        [button("Название", Action.GIFT_TITLE, room_id, item.id)],
        [button("Описание", Action.GIFT_COMMENT, room_id, item.id)],
        [button("Ссылка", Action.GIFT_URL, room_id, item.id)],
    ]
    if len(item.media) < MAX_GIFT_PHOTOS:
        rows.append([button("Добавить фото", Action.GIFT_PHOTO, room_id, item.id)])
    if item.media:
        text.append(f"Фото — {len(item.media)}")
        rows.append([button("Убрать фото", Action.GIFT_UNLINK, room_id, item.id)])
    rows.extend(
        [
            [button("Удалить подарок", Action.GIFT_DELETE, room_id, item.id)],
            [button("К вишлисту", Action.WISHLIST, room_id)],
        ]
    )
    await show_screen(target, "\n\n".join(text), reply_markup=keyboard(*rows))


async def edit_item(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext
) -> None:
    room_id = expand(callback_data.key)
    wishlist = await editable_wishlist(api, room_id)
    item = find_item(wishlist, expand(callback_data.extra))
    await state.clear()
    await show_item(query, room_id, item)


async def ask_for_value(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext
) -> None:
    action = callback_data.action
    room_id = expand(callback_data.key)
    wishlist = await editable_wishlist(api, room_id)
    item = find_item(wishlist, expand(callback_data.extra)) if action in ITEM_PROMPTS else None
    if action == Action.GIFT_PHOTO and item is not None and len(item.media) >= MAX_GIFT_PHOTOS:
        await query.answer(PHOTO_LIMIT_MESSAGE, show_alert=True)
        return
    text = PROMPTS[action]
    media_ids = []
    if action == Action.GIFT_UNLINK and item is not None:
        media_ids = [str(media.id) for media in item.media]
        if not media_ids:
            await show_item(query, room_id, item)
            return
        text += f" Номера фото в карточке подарка от 1 до {len(media_ids)}."
    await state.clear()
    await state.update_data(
        action=action.value,
        room_id=str(room_id),
        item_id=str(item.id) if item else None,
        media_ids=media_ids,
        creation_key=str(uuid4()) if action == Action.GIFT_ADD else None,
    )
    await state.set_state(
        WishlistDraft.photo if action == Action.GIFT_PHOTO else WishlistDraft.text
    )
    await show_screen(query, text, reply_markup=stop())


async def save_text(message: Message, state: FSMContext, api: UserAPI, settings: Settings) -> None:
    draft = await state.get_data()
    room_id = UUID(draft["room_id"])
    action = Action(draft["action"])
    value = (message.text or "").strip()
    if not value:
        await message.answer("Введите текст.", reply_markup=stop())
        return
    optional = None if value == "-" else value
    if action == Action.WISH_COMMENT:
        if len(value) > MAX_WISHLIST_COMMENT:
            await message.answer(
                f"Пожелание должно быть до {MAX_WISHLIST_COMMENT} символов.", reply_markup=stop()
            )
            return
        wishlist = await api.model(
            lambda client: update_my_wishlist.asyncio_detailed(
                room_id, client=client, body=WishlistPatch(optional)
            ),
            Wishlist,
        )
        await state.clear()
        await show_my_wishlist(message, room_id, wishlist, settings, editable=True)
        return
    if action == Action.GIFT_ADD:
        key: str | None = draft.get("creation_key")
        if key is None:
            key = str(uuid4())
            await state.update_data(creation_key=key)
        item = await api.model(
            lambda client: add_wishlist_item.asyncio_detailed(
                room_id, client=client, body=WishlistItemRequest(title=value), idempotency_key=key
            ),
            WishlistItem,
        )
    elif action == Action.GIFT_UNLINK:
        media_ids = draft["media_ids"]
        numbers = value.split()
        if any(
            not (
                number.isascii()
                and number.isdecimal()
                and len(number) <= len(str(len(media_ids)))
                and 1 <= int(number) <= len(media_ids)
            )
            for number in numbers
        ):
            await message.answer(
                f"Введите номера фото от 1 до {len(media_ids)}.", reply_markup=stop()
            )
            return
        removed = {UUID(media_ids[int(number) - 1]) for number in numbers}
        item = find_item(await editable_wishlist(api, room_id), UUID(draft["item_id"]))
        remaining = [media.id for media in item.media if media.id not in removed]
        if len(remaining) > MAX_GIFT_PHOTOS:
            await message.answer(
                f"Укажите все номера одним сообщением, чтобы осталось до {MAX_GIFT_PHOTOS} фото.",
                reply_markup=stop(),
            )
            return
        if len(remaining) != len(item.media):
            item = await patch_item(api, item.id, WishlistItemPatch(media_ids=remaining))
    else:
        patch = {
            Action.GIFT_TITLE: WishlistItemPatch(title=value),
            Action.GIFT_COMMENT: WishlistItemPatch(comment=optional),
            Action.GIFT_URL: WishlistItemPatch(url=optional),
        }[action]
        item = await patch_item(api, UUID(draft["item_id"]), patch)
    await state.clear()
    await show_item(message, room_id, item)


async def patch_item(api: UserAPI, item_id: UUID, patch: WishlistItemPatch) -> WishlistItem:
    return await api.model(
        lambda client: update_wishlist_item.asyncio_detailed(item_id, client=client, body=patch),
        WishlistItem,
    )


async def save_photo(message: Message, state: FSMContext, api: UserAPI, bot: Bot) -> None:
    if not message.photo:
        return
    draft = await state.get_data()
    room_id = UUID(draft["room_id"])
    item_id = UUID(draft["item_id"])
    item = find_item(await editable_wishlist(api, room_id), item_id)
    if len(item.media) >= MAX_GIFT_PHOTOS:
        await state.clear()
        await message.answer(PHOTO_LIMIT_MESSAGE)
        await show_item(message, room_id, item)
        return
    photo = message.photo[-1]
    if photo.file_size is not None and photo.file_size > MAX_TELEGRAM_PHOTO_BYTES:
        await message.answer(
            "Фото слишком большое. Пришлите фото меньшего размера.", reply_markup=stop()
        )
        return
    with BytesIO() as data:
        await bot.download(photo, destination=data)
        media = await api.model(
            lambda client: upload_media.asyncio_detailed(
                client=client, body=UploadMediaBody(File(data, "wishlist.jpg", "image/jpeg"))
            ),
            Media,
        )
    item = find_item(await editable_wishlist(api, room_id), item_id)
    if len(item.media) >= MAX_GIFT_PHOTOS:
        await state.clear()
        await message.answer(PHOTO_LIMIT_MESSAGE)
        await show_item(message, room_id, item)
        return
    media_ids = [entry.id for entry in item.media]
    media_ids.append(media.id)
    item = await patch_item(api, item.id, WishlistItemPatch(media_ids=media_ids))
    await state.clear()
    await show_item(message, room_id, item)


async def delete_item(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext, settings: Settings
) -> None:
    room_id, item_id = expand(callback_data.key), expand(callback_data.extra)
    item = find_item(await editable_wishlist(api, room_id), item_id)
    if callback_data.action == Action.GIFT_DELETE:
        await show_screen(
            query,
            f"Удалить подарок «{clip(item.title, 300)}»?",
            reply_markup=keyboard(
                [button("Удалить", Action.GIFT_DELETE_CONFIRM, room_id, item.id)],
                [button("Назад", Action.GIFT_EDIT, room_id, item.id)],
            ),
        )
        return
    await api.command(lambda client: delete_wishlist_item.asyncio_detailed(item.id, client=client))
    await state.clear()
    wishlist = await fetch_wishlist(api, room_id)
    await show_my_wishlist(query, room_id, wishlist, settings, editable=True)


def build_router() -> Router:
    router = Router(name="wishlist_editor")
    router.callback_query.register(edit_item, Click.filter(F.action == Action.GIFT_EDIT))
    router.callback_query.register(ask_for_value, Click.filter(F.action.in_(set(PROMPTS))))
    router.callback_query.register(
        delete_item, Click.filter(F.action.in_({Action.GIFT_DELETE, Action.GIFT_DELETE_CONFIRM}))
    )
    router.message.register(save_text, WishlistDraft.text, F.text & ~F.text.startswith("/"))
    router.message.register(save_photo, WishlistDraft.photo, F.photo)
    return router
