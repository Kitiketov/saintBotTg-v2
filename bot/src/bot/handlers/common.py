from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Message,
    MessageEntity,
)


class StaleAction(ValueError):
    pass


def chat_message(query: CallbackQuery) -> Message:
    if not isinstance(query.message, Message):
        raise StaleAction
    return query.message


async def close_screen(message: Message) -> None:
    try:
        await message.delete()
    except TelegramBadRequest as error:
        if "message to delete not found" in error.message.lower():
            return
        if "message can't be deleted" not in error.message.lower():
            raise
        if message.text is not None:
            await message.edit_text("Окно закрыто.", reply_markup=None)
        else:
            await message.edit_reply_markup(reply_markup=None)


async def show_screen(
    target: Message | CallbackQuery,
    text: str,
    *,
    reply_markup: InlineKeyboardMarkup,
    entities: list[MessageEntity] | None = None,
    protect_content: bool = False,
) -> None:
    preview = LinkPreviewOptions(is_disabled=True) if protect_content else None
    message = target if isinstance(target, Message) else chat_message(target)
    replace = isinstance(target, CallbackQuery)
    if (
        replace
        and message.text is not None
        and (not protect_content or message.has_protected_content)
    ):
        try:
            await message.edit_text(
                text, reply_markup=reply_markup, entities=entities, link_preview_options=preview
            )
            return
        except TelegramBadRequest as error:
            detail = error.message.lower()
            if "message is not modified" in detail:
                return
            if not any(
                reason in detail
                for reason in (
                    "message can't be edited",
                    "message to edit not found",
                    "there is no text",
                )
            ):
                raise

    await message.answer(
        text,
        reply_markup=reply_markup,
        entities=entities,
        protect_content=protect_content,
        link_preview_options=preview,
    )
    if replace:
        await close_screen(message)
