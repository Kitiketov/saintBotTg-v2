from typing import Any

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InlineQueryResultCachedPhoto,
    InputTextMessageContent,
    LinkPreviewOptions,
    Message,
    MessageEntity,
)

from bot.api_client.generated.models import PublicationView
from bot.keyboards.actions import keyboard


def original(message: Message) -> dict[str, Any] | None:
    if message.media_group_id or message.has_protected_content:
        return None
    if message.photo:
        return {
            "photo_id": message.photo[-1].file_id,
            "text": message.caption or "",
            "entities": [
                entity.model_dump(mode="json", exclude_none=True)
                for entity in message.caption_entities or []
            ],
            "show_caption_above_media": bool(message.show_caption_above_media),
            "has_media_spoiler": bool(message.has_media_spoiler),
        }
    if message.text is None:
        return None
    return {
        "text": message.text,
        "entities": [
            entity.model_dump(mode="json", exclude_none=True) for entity in message.entities or []
        ],
        "link_preview_options": (
            message.link_preview_options.model_dump(mode="json", exclude_none=True)
            if message.link_preview_options
            else None
        ),
    }


def content_markup(content: dict[str, Any]) -> InlineKeyboardMarkup | None:
    label, url = content.get("button_text"), content.get("button_url")
    if label and url:
        return keyboard([InlineKeyboardButton(text=label, url=url)])
    return None


def text_preview(content: dict[str, Any]) -> LinkPreviewOptions:
    options = content.get("link_preview_options")
    return LinkPreviewOptions.model_validate(options) if options else LinkPreviewOptions()


async def send_preview(message: Message, publication: PublicationView) -> None:
    content = publication.content.to_dict()
    markup = content_markup(content)
    entities = [MessageEntity.model_validate(entity) for entity in content.get("entities", [])]
    if photo := content.get("photo_id"):
        await message.answer_photo(
            photo,
            caption=content["text"] or None,
            caption_entities=entities,
            show_caption_above_media=content.get("show_caption_above_media", False),
            has_spoiler=content.get("has_media_spoiler", False),
            reply_markup=markup,
        )
    else:
        await message.answer(
            content["text"],
            entities=entities,
            link_preview_options=text_preview(content),
            reply_markup=markup,
        )


def inline_result(
    publication: PublicationView,
) -> InlineQueryResultArticle | InlineQueryResultCachedPhoto:
    content = publication.content.to_dict()
    markup = content_markup(content)
    entities = [MessageEntity.model_validate(entity) for entity in content.get("entities", [])]
    result_id = f"{publication.id.hex}_{publication.revision}"
    if photo := content.get("photo_id"):
        return InlineQueryResultCachedPhoto(
            id=result_id,
            photo_file_id=photo,
            title="Приглашение в Тайного Санту",
            caption=content["text"] or None,
            caption_entities=entities,
            show_caption_above_media=content.get("show_caption_above_media", False),
            reply_markup=markup,
        )
    return InlineQueryResultArticle(
        id=result_id,
        title="Приглашение в Тайного Санту",
        input_message_content=InputTextMessageContent(
            message_text=content["text"],
            entities=entities,
            link_preview_options=text_preview(content),
        ),
        reply_markup=markup,
    )
