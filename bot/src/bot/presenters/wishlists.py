from uuid import UUID

from aiogram.enums import MessageEntityType
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message, MessageEntity

from bot.api_client.generated.models import Wishlist
from bot.handlers.common import show_screen
from bot.keyboards.actions import Action, button, keyboard
from bot.presenters.rooms import telegram_profile_entity, utf16_length

PHOTO_PAGE = 8


def clip(value: str, limit: int) -> str:
    encoded = value.encode("utf-16-le")
    if len(encoded) <= limit * 2:
        return value
    return encoded[: (limit - 1) * 2].decode("utf-16-le", errors="ignore") + "…"


async def show_wishlist(
    target: Message | CallbackQuery,
    room_id: UUID,
    action: Action,
    title: str,
    wishlist: Wishlist,
    *,
    item_index: int = 0,
    photo_offset: int = 0,
    editor: InlineKeyboardButton | None = None,
    telegram_username: str | None = None,
    recipient_name: str | None = None,
    editable: bool = False,
) -> None:
    lines = [title]
    entities = []
    if recipient_name:
        name = clip(recipient_name, 300)
        entities.append(
            MessageEntity(
                type=MessageEntityType.SPOILER,
                offset=utf16_length(title),
                length=utf16_length(name),
            )
        )
        lines[0] += name
    if telegram_username:
        profile = telegram_profile_entity(telegram_username, lines[0] + "\n")
        entities.extend(
            (
                profile,
                MessageEntity(
                    type=MessageEntityType.SPOILER,
                    offset=profile.offset,
                    length=profile.length,
                ),
            )
        )
        lines.append(f"@{telegram_username}")
    if wishlist.comment:
        lines.extend(("", clip(wishlist.comment, 950)))
    rows = []
    if wishlist.items:
        selected = min(item_index, len(wishlist.items) - 1)
        item = wishlist.items[selected]
        lines.extend(
            ("", f"Подарок {selected + 1} из {len(wishlist.items)}", clip(item.title, 450))
        )
        if item.comment:
            lines.append(clip(item.comment, 1250))
        if item.url:
            rows.append([InlineKeyboardButton(text="Открыть ссылку", url=item.url)])
        if item.media:
            photo_offset = min(photo_offset, ((len(item.media) - 1) // PHOTO_PAGE) * PHOTO_PAGE)
            for idx, photo in enumerate(
                item.media[photo_offset : photo_offset + PHOTO_PAGE], photo_offset + 1
            ):
                rows.append([button(f"Фото {idx}", Action.PHOTO, photo.id)])
            photo_nav = []
            if photo_offset:
                photo_nav.append(
                    button(
                        "Предыдущие фото",
                        action,
                        room_id,
                        f"{selected}.{max(0, photo_offset - PHOTO_PAGE)}",
                    )
                )
            if photo_offset + PHOTO_PAGE < len(item.media):
                photo_nav.append(
                    button(
                        "Следующие фото",
                        action,
                        room_id,
                        f"{selected}.{photo_offset + PHOTO_PAGE}",
                    )
                )
            if photo_nav:
                rows.append(photo_nav)
        cards = []
        if selected:
            cards.append(button("Предыдущий подарок", action, room_id, str(selected - 1)))
        if selected + 1 < len(wishlist.items):
            cards.append(button("Следующий подарок", action, room_id, str(selected + 1)))
        if cards:
            rows.append(cards)
        if editable:
            rows.append([button("Редактировать подарок", Action.GIFT_EDIT, room_id, item.id)])
    elif not wishlist.comment:
        lines.extend(("", "Вишлист пока пуст."))
    if editable:
        rows.extend(
            [
                [button("Добавить подарок", Action.GIFT_ADD, room_id)],
                [button("Изменить комментарий", Action.WISH_COMMENT, room_id)],
            ]
        )
    if editor is not None:
        rows.append([editor])
    rows.append([button("К комнате", Action.ROOM, room_id)])
    await show_screen(
        target,
        clip("\n".join(lines), 4000),
        entities=entities or None,
        reply_markup=keyboard(*rows),
        protect_content=action is Action.RECIPIENT,
    )
