from aiogram import Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import CallbackQuery, Message

from bot.api_client.backend import Backend
from bot.config import Settings
from bot.handlers import (
    create,
    invitations,
    join,
    navigation,
    publications,
    room_settings,
    rooms,
    wishlist_editor,
    wishlists,
)
from bot.handlers.common import chat_message
from bot.middlewares.context import ContextMiddleware


async def unused_callback(query: CallbackQuery) -> None:
    await chat_message(query).answer("Кнопка устарела. Начните заново через /menu.")


async def unused_message(message: Message) -> None:
    await message.answer("Откройте /menu. Чтобы прервать диалог, отправьте /cancel.")


def create_dispatcher(backend: Backend, settings: Settings) -> Dispatcher:
    dispatcher = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
    private = Router(name="private")
    private.message.filter(F.chat.type == ChatType.PRIVATE)
    private.callback_query.filter(F.message.chat.type == ChatType.PRIVATE)
    middleware = ContextMiddleware(backend, settings)
    private.message.middleware(middleware)
    private.callback_query.middleware(middleware)

    fallback = Router(name="fallback")
    fallback.callback_query.register(unused_callback)
    fallback.message.register(unused_message)
    private.include_routers(
        publications.build_router(),
        navigation.build_router(),
        join.build_router(),
        create.build_router(),
        rooms.build_router(),
        room_settings.build_router(),
        invitations.build_router(),
        wishlist_editor.build_router(),
        wishlists.build_router(),
        fallback,
    )
    dispatcher.include_router(private)
    dispatcher.include_router(publications.inline_router(backend))
    return dispatcher
