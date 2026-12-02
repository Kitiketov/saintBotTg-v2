import asyncio
import logging
import sys

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand

from bot.api_client.backend import Backend
from bot.config import Settings
from bot.dispatcher import create_dispatcher

logger = logging.getLogger(__name__)

COMMANDS = [
    BotCommand(command="menu", description="Главное меню"),
    BotCommand(command="rooms", description="Активные комнаты"),
    BotCommand(command="history", description="История комнат"),
    BotCommand(command="new", description="Создать комнату"),
    BotCommand(command="join", description="Вступить по приглашению"),
    BotCommand(command="profile", description="Мой профиль"),
    BotCommand(command="cancel", description="Прервать диалог"),
]


async def run(settings: Settings) -> None:
    backend = Backend(
        settings.bot_backend_url,
        settings.bot_service_token.get_secret_value(),
        settings.bot_api_timeout,
    )
    try:
        async with Bot(
            token=settings.telegram_bot_token.get_secret_value(),
            default=DefaultBotProperties(link_preview_is_disabled=True),
        ) as bot:
            dispatcher = create_dispatcher(backend, settings)
            await bot.set_my_commands(COMMANDS)
            logger.info("bot_polling_started")
            await dispatcher.start_polling(
                bot,
                allowed_updates=dispatcher.resolve_used_update_types(),
                close_bot_session=False,
            )
    finally:
        await backend.close()


def main() -> None:
    settings = Settings()
    logging.basicConfig(
        stream=sys.stdout,
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("aiogram").setLevel(logging.CRITICAL)
    try:
        asyncio.run(run(settings))
    except (TelegramAPIError, OSError, ValueError):
        logger.error("bot_polling_failed")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
