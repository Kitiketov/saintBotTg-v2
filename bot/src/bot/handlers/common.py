from aiogram.types import CallbackQuery, Message


class StaleAction(ValueError):
    pass


def chat_message(query: CallbackQuery) -> Message:
    if not isinstance(query.message, Message):
        raise StaleAction
    return query.message
