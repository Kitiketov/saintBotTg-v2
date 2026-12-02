import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.api_client.backend import Backend, BackendError, UserAPI
from bot.config import Settings
from bot.handlers.common import StaleAction
from bot.texts.errors import explain

logger = logging.getLogger(__name__)


class ContextMiddleware(BaseMiddleware):
    def __init__(self, backend: Backend, settings: Settings) -> None:
        self.backend = backend
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        reply: Message | None
        if isinstance(event, Message):
            user, reply = event.from_user, event
        elif isinstance(event, CallbackQuery):
            user = event.from_user
            reply = event.message if isinstance(event.message, Message) else None
            try:
                await event.answer()
            except TelegramBadRequest:
                logger.info("callback_acknowledgement_expired")
            except TelegramAPIError:
                logger.warning("callback_acknowledgement_failed")
        else:
            return None
        if user is None or user.is_bot or reply is None:
            return None

        api = UserAPI(self.backend, user.id, user.full_name, user.username)
        data["api"] = api
        data["settings"] = self.settings
        try:
            return await handler(event, data)
        except BackendError as error:
            logger.info(
                "backend_request_failed status=%s request_id=%s", error.status, error.request_id
            )
            feedback = explain(error)
        except StaleAction:
            feedback = "Кнопка устарела. Откройте /menu и повторите действие."
        except TelegramAPIError:
            logger.warning("telegram_reply_failed request_id=%s", api.request_id)
            return None
        except Exception:
            logger.error("bot_handler_failed request_id=%s", api.request_id)
            feedback = f"Действие завершилось ошибкой. Код запроса {api.request_id}."
        try:
            await reply.answer(feedback)
        except TelegramAPIError:
            logger.warning("telegram_feedback_failed request_id=%s", api.request_id)
        return None
