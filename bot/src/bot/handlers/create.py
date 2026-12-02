import re
from datetime import date, datetime
from math import isfinite
from secrets import token_urlsafe

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from pydantic import BaseModel

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.rooms import create_room
from bot.api_client.generated.models import (
    CreateRoomRequest,
    ExchangeType,
    RoomDetail,
    RoomSettings,
)
from bot.config import Settings
from bot.handlers.common import StaleAction, show_screen
from bot.keyboards.actions import Action, Click, button, keyboard, stop
from bot.keyboards.rooms import room_keyboard
from bot.presenters.rooms import EXCHANGE_LABELS, room_text, rules
from bot.states.dialogs import CreateRoomDraft


class Draft(BaseModel):
    name: str
    participates: bool
    budget_min: float | None
    budget_max: float | None
    currency: str
    exchange_date: date | None
    exchange_type: ExchangeType

    def request(self) -> CreateRoomRequest:
        return CreateRoomRequest(
            name=self.name,
            participates=self.participates,
            settings=RoomSettings(
                self.budget_min,
                self.budget_max,
                self.currency,
                self.exchange_date,
                self.exchange_type,
            ),
        )


async def begin(target: Message | CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(CreateRoomDraft.name)
    await show_screen(target, "Как назовём комнату? Введите до 15 символов.", reply_markup=stop())


async def new_command(message: Message, state: FSMContext) -> None:
    await begin(message, state)


async def new_button(query: CallbackQuery, state: FSMContext) -> None:
    await begin(query, state)


async def room_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name or len(name) > 15 or "\x00" in name:
        await message.answer("Введите название от 1 до 15 символов.", reply_markup=stop())
        return
    await state.update_data(name=name)
    await state.set_state(CreateRoomDraft.participation)
    await message.answer(
        "Вы хотите участвовать в обмене подарками?",
        reply_markup=keyboard(
            [button("Участвовать", Action.DRAFT_IN), button("Только управлять", Action.DRAFT_OUT)],
            [button("Прервать диалог", Action.STOP)],
        ),
    )


async def participation(query: CallbackQuery, callback_data: Click, state: FSMContext) -> None:
    await state.update_data(participates=callback_data.action == Action.DRAFT_IN)
    await state.set_state(CreateRoomDraft.budget_min)
    await show_screen(
        query, "Введите минимальный бюджет. Прочерк пропускает шаг.", reply_markup=stop()
    )


async def budget(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip().replace(",", ".")
    try:
        value = None if raw in {"-", "—"} else float(raw)
        if value is not None and (not isfinite(value) or value < 0):
            raise ValueError
    except ValueError:
        await message.answer("Введите неотрицательное число или прочерк.", reply_markup=stop())
        return
    if await state.get_state() == CreateRoomDraft.budget_min.state:
        await state.update_data(budget_min=value)
        await state.set_state(CreateRoomDraft.budget_max)
        await message.answer("Введите максимальный бюджет или прочерк.", reply_markup=stop())
    else:
        minimum = (await state.get_data()).get("budget_min")
        if minimum is not None and value is not None and value < minimum:
            await message.answer(
                "Максимальный бюджет должен быть не меньше минимального. "
                "Введите максимальный бюджет заново или отправьте прочерк.",
                reply_markup=stop(),
            )
            return
        await state.update_data(budget_max=value)
        await state.set_state(CreateRoomDraft.currency)
        await message.answer("Введите трёхбуквенный код валюты, например RUB.", reply_markup=stop())


async def currency(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", value):
        await message.answer("Введите код из трёх латинских букв.", reply_markup=stop())
        return
    await state.update_data(currency=value)
    await state.set_state(CreateRoomDraft.date)
    await message.answer(
        "Введите дату обмена в формате ДД.ММ.ГГГГ или прочерк.", reply_markup=stop()
    )


async def exchange_date(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    try:
        value = None if raw in {"-", "—"} else datetime.strptime(raw, "%d.%m.%Y").date()
    except ValueError:
        await message.answer(
            "Введите существующую дату в формате ДД.ММ.ГГГГ или прочерк.", reply_markup=stop()
        )
        return
    await state.update_data(exchange_date=value.isoformat() if value is not None else None)
    await state.set_state(CreateRoomDraft.exchange)
    await message.answer(
        "Как будете вручать подарки? Можно собраться и вручить их лично "
        "или оставить подарок так, чтобы получатель нашёл его сам.",
        reply_markup=keyboard(
            [button(EXCHANGE_LABELS[ExchangeType.TOGETHER], Action.DRAFT_TOGETHER)],
            [button(EXCHANGE_LABELS[ExchangeType.SECRET], Action.DRAFT_SECRET)],
            [button("Прервать диалог", Action.STOP)],
        ),
    )


async def exchange(query: CallbackQuery, callback_data: Click, state: FSMContext) -> None:
    kind = (
        ExchangeType.TOGETHER
        if callback_data.action == Action.DRAFT_TOGETHER
        else ExchangeType.SECRET
    )
    await state.update_data(exchange_type=kind.value)
    draft = Draft.model_validate(await state.get_data()).request()
    confirmation = token_urlsafe(8)
    await state.update_data(confirmation=confirmation)
    await state.set_state(CreateRoomDraft.confirm)
    participation_text = "Участвовать в обмене" if draft.participates else "Только управлять"
    await show_screen(
        query,
        f"{draft.name}\n{participation_text}\n\n{rules(draft.settings)}",
        reply_markup=keyboard(
            [button("Подтвердить создание", Action.DRAFT_SAVE, confirmation)],
            [button("Прервать диалог", Action.STOP)],
        ),
    )


async def save(
    query: CallbackQuery,
    callback_data: Click,
    state: FSMContext,
    api: UserAPI,
    settings: Settings,
) -> None:
    data = await state.get_data()
    if data.get("confirmation") != callback_data.key:
        raise StaleAction
    draft = Draft.model_validate(data).request()
    try:
        room = await api.model(
            lambda client: create_room.asyncio_detailed(client=client, body=draft),
            RoomDetail,
        )
    except BackendError as error:
        if error.status != 422:
            raise
        await state.set_state(CreateRoomDraft.budget_min)
        await show_screen(
            query,
            "API отклонил параметры комнаты. Укажите минимальный бюджет заново.",
            reply_markup=stop(),
        )
        return
    await state.clear()
    await show_screen(
        query,
        room_text(room),
        reply_markup=room_keyboard(room, settings.web_origin),
    )


def build_router() -> Router:
    router = Router(name="create")
    router.message.register(new_command, Command("new"))
    router.callback_query.register(new_button, Click.filter(F.action == Action.CREATE))
    draft_text = F.text & ~F.text.startswith("/")
    router.message.register(room_name, CreateRoomDraft.name, draft_text)
    router.callback_query.register(
        participation,
        CreateRoomDraft.participation,
        Click.filter(F.action.in_({Action.DRAFT_IN, Action.DRAFT_OUT})),
    )
    router.message.register(
        budget, StateFilter(CreateRoomDraft.budget_min, CreateRoomDraft.budget_max), draft_text
    )
    router.message.register(currency, CreateRoomDraft.currency, draft_text)
    router.message.register(exchange_date, CreateRoomDraft.date, draft_text)
    router.callback_query.register(
        exchange,
        CreateRoomDraft.exchange,
        Click.filter(F.action.in_({Action.DRAFT_TOGETHER, Action.DRAFT_SECRET})),
    )
    router.callback_query.register(
        save, CreateRoomDraft.confirm, Click.filter(F.action == Action.DRAFT_SAVE)
    )
    return router
