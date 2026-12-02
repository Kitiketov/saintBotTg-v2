from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast

import httpx
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.enums import ChatType
from aiogram.methods import (
    AnswerCallbackQuery,
    AnswerInlineQuery,
    DeleteMessage,
    EditMessageText,
    GetFile,
    SendMessage,
    SendPhoto,
)
from aiogram.methods.base import TelegramMethod
from aiogram.types import Chat as TelegramChat
from aiogram.types import File, InlineKeyboardMarkup, Message, MessageEntity, Update
from pydantic import SecretStr

from bot.api_client.backend import Backend
from bot.config import Settings
from bot.dispatcher import create_dispatcher

BOT_TOKEN = "12345:synthetic-only-bot-token"
SERVICE = "synthetic-only-bot-service-credential"
ORIGIN = "https://santa.test"
PHOTO_BYTES = b"\xff\xd8synthetic-telegram-photo"


@dataclass
class RecordedText:
    chat_id: int
    text: str
    entities: list[MessageEntity] | None
    reply_markup: InlineKeyboardMarkup | None


class TelegramRecorder(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[RecordedText] = []
        self.sent: list[SendMessage] = []
        self.edits: list[EditMessageText] = []
        self.deleted: list[DeleteMessage] = []
        self.last_message: dict[int, Message] = {}
        self.next_id = 0
        self.photos: list[SendPhoto] = []
        self.acknowledgements: list[AnswerCallbackQuery] = []
        self.inline: list[AnswerInlineQuery] = []

    async def close(self) -> None:
        pass

    async def make_request[T](
        self,
        bot: Bot,
        method: TelegramMethod[T],
        timeout: int | None = None,  # noqa: ASYNC109
    ) -> T:
        if isinstance(method, AnswerCallbackQuery):
            self.acknowledgements.append(method)
            return cast(T, True)
        if isinstance(method, AnswerInlineQuery):
            self.inline.append(method)
            return cast(T, True)
        if isinstance(method, GetFile):
            return cast(
                T,
                File(file_id=method.file_id, file_unique_id="synthetic", file_path="photo.jpg"),
            )
        if isinstance(method, DeleteMessage):
            self.deleted.append(method)
            return cast(T, True)
        if isinstance(method, SendMessage):
            self.sent.append(method)
        elif isinstance(method, EditMessageText):
            self.edits.append(method)
        elif isinstance(method, SendPhoto):
            self.photos.append(method)
        else:
            raise AssertionError(f"Unexpected test Telegram method {type(method).__name__}")
        assert isinstance(method.chat_id, int)
        self.next_id += 1
        markup = method.reply_markup
        inline = markup if isinstance(markup, InlineKeyboardMarkup) else None
        message_id = self.next_id
        if isinstance(method, EditMessageText):
            message_id = method.message_id or message_id
            previous = self.last_message.get(method.chat_id)
            protected = previous.has_protected_content if previous else None
        else:
            protected = method.protect_content is True
        text = None
        if isinstance(method, (SendMessage, EditMessageText)):
            text = method.text
            assert text is not None
            self.messages.append(RecordedText(method.chat_id, text, method.entities, inline))
        result = Message(
            message_id=message_id,
            date=datetime.now(UTC),
            chat=TelegramChat(id=method.chat_id, type=ChatType.PRIVATE),
            text=text,
            has_protected_content=protected,
            reply_markup=inline,
        )
        self.last_message[method.chat_id] = result
        return cast(T, result)

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,  # noqa: ASYNC109
        chunk_size: int = 65536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes]:
        yield PHOTO_BYTES


class Chat:
    def __init__(self, bot: Bot, dispatcher: Dispatcher, recorder: TelegramRecorder) -> None:
        self.bot = bot
        self.dispatcher = dispatcher
        self.recorded = recorder
        self.sequence = 0

    @staticmethod
    def _user(actor: int) -> dict[str, Any]:
        return {"id": actor, "is_bot": False, "first_name": f"User {actor}"}

    def _message(self, actor: int, chat_type: str = "private") -> dict[str, Any]:
        return {
            "message_id": self.sequence,
            "from": self._user(actor),
            "chat": {"id": actor, "type": chat_type},
            "date": datetime.now(UTC),
        }

    async def message(
        self,
        actor: int,
        text: str,
        *,
        chat_type: str = "private",
        entities: list[dict[str, Any]] | None = None,
    ) -> None:
        self.sequence += 1
        update = Update.model_validate(
            {
                "update_id": self.sequence,
                "message": {**self._message(actor, chat_type), "text": text, "entities": entities},
            }
        )
        await self.dispatcher.feed_update(self.bot, update)

    async def inline_query(self, actor: int, query: str) -> None:
        self.sequence += 1
        update = Update.model_validate(
            {
                "update_id": self.sequence,
                "inline_query": {
                    "id": str(self.sequence),
                    "from": self._user(actor),
                    "query": query,
                    "offset": "",
                },
            }
        )
        await self.dispatcher.feed_update(self.bot, update)

    async def click(self, actor: int, payload: str, *, chat_type: str = "private") -> None:
        self.sequence += 1
        last_message = self.recorded.last_message.get(actor)
        source = self._message(actor, chat_type)
        if last_message and chat_type == "private":
            source = last_message.model_dump(exclude_none=True)
        else:
            source["text"] = "Synthetic bot menu"
        update = Update.model_validate(
            {
                "update_id": self.sequence,
                "callback_query": {
                    "id": str(self.sequence),
                    "from": self._user(actor),
                    "chat_instance": "synthetic",
                    "message": source,
                    "data": payload,
                },
            }
        )
        await self.dispatcher.feed_update(self.bot, update)

    async def photo(self, actor: int) -> None:
        self.sequence += 1
        update = Update.model_validate(
            {
                "update_id": self.sequence,
                "message": {
                    **self._message(actor),
                    "photo": [
                        {
                            "file_id": "synthetic-photo",
                            "file_unique_id": "synthetic",
                            "width": 10,
                            "height": 10,
                        }
                    ],
                },
            }
        )
        await self.dispatcher.feed_update(self.bot, update)

    def button(self, label: str) -> str:
        markup = self.recorded.messages[-1].reply_markup
        assert isinstance(markup, InlineKeyboardMarkup), "The last message has no inline keyboard"
        for row in markup.inline_keyboard:
            for button in row:
                if button.text == label or button.text.partition(" ")[2] == label:
                    assert button.callback_data is not None
                    return button.callback_data
        raise AssertionError(f"Missing button {label!r}")


@asynccontextmanager
async def chat(
    transport: httpx.AsyncBaseTransport | None = None,
    *,
    backend_url: str = "http://backend.test",
    service: str = SERVICE,
    grafana_url: str | None = None,
    owner_id: int | None = None,
    web_origin: str | None = ORIGIN,
) -> AsyncIterator[Chat]:
    settings = Settings(
        telegram_bot_token=SecretStr(BOT_TOKEN),
        bot_service_token=SecretStr(service),
        bot_backend_url=backend_url,
        web_origin=web_origin,
        grafana_url=grafana_url,
        telegram_publication_owner_id=owner_id,
    )
    backend = Backend(backend_url, service, 5, transport=transport)
    recorder = TelegramRecorder()
    try:
        async with Bot(BOT_TOKEN, session=recorder) as bot:
            dispatcher = create_dispatcher(backend, settings)
            yield Chat(bot, dispatcher, recorder)
            await dispatcher.storage.close()
    finally:
        await backend.close()
