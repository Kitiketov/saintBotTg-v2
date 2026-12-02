from dataclasses import dataclass
from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.api_client.backend import BackendError, UserAPI
from bot.api_client.generated.api.rooms import update_room
from bot.api_client.generated.models import (
    ExchangeType,
    RoomDetail,
    RoomSettings,
    UpdateRoomRequest,
)
from bot.handlers.common import StaleAction, show_screen
from bot.handlers.rooms import fetch_room
from bot.keyboards.actions import Action, Click, back, button, expand, keyboard, stop
from bot.presenters.rooms import EXCHANGE_LABELS, rules
from bot.room_inputs import (
    parse_budget,
    parse_currency,
    parse_exchange_date,
    parse_name,
    validate_budget_range,
)
from bot.states.dialogs import RoomSettingsDraft


@dataclass(frozen=True)
class Setting:
    label: str
    prompt: str


FIELDS = {
    "name": Setting("Название", "Введите новое название комнаты, до 15 символов."),
    "budget": Setting(
        "Бюджет",
        "Введите минимум и максимум через пробел, например 500 1000. "
        "Прочерк снимает границу. Чтобы убрать бюджет целиком, отправьте «- -».",
    ),
    "currency": Setting("Валюта", "Введите трёхбуквенный код валюты, например RUB."),
    "date": Setting("Дата обмена", "Введите дату в формате ДД.ММ.ГГГГ или прочерк."),
}


async def show_settings(
    target: Message | CallbackQuery, room: RoomDetail, notice: str = ""
) -> None:
    if not room.capabilities.edit_settings:
        await show_screen(
            target, "Настройки комнаты сейчас нельзя изменить.", reply_markup=back(room.id)
        )
        return
    fields = [
        [button(setting.label, Action.SETTING_EDIT, room.id, field)]
        for field, setting in FIELDS.items()
    ]
    await show_screen(
        target,
        f"{notice}Настройки комнаты «{room.name}»\n\n"
        f"{rules(room.settings)}\nВалюта — {room.settings.currency}",
        reply_markup=keyboard(
            *fields,
            [button("Способ вручения", Action.SETTING_EDIT, room.id, "exchange")],
            [button("К комнате", Action.ROOM, room.id)],
        ),
    )


async def settings_menu(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext
) -> None:
    await state.clear()
    await show_settings(query, await fetch_room(api, expand(callback_data.key)))


async def begin_edit(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext
) -> None:
    field = callback_data.extra
    if field != "exchange" and field not in FIELDS:
        raise StaleAction
    room = await fetch_room(api, expand(callback_data.key))
    await state.clear()
    if not room.capabilities.edit_settings:
        await show_settings(query, room)
        return
    await state.update_data(room_key=callback_data.key, field=field)
    if field == "exchange":
        await state.set_state(RoomSettingsDraft.exchange)
        await show_screen(
            query,
            f"Сейчас: {EXCHANGE_LABELS[room.settings.exchange_type]}. Как будете вручать подарки?",
            reply_markup=keyboard(
                *(
                    [button(label, Action.SETTING_EXCHANGE, room.id, kind.value)]
                    for kind, label in EXCHANGE_LABELS.items()
                ),
                [button("Назад", Action.SETTINGS, room.id)],
            ),
        )
        return
    await state.set_state(RoomSettingsDraft.text)
    await show_screen(query, FIELDS[field].prompt, reply_markup=stop())


def text_update(field: str, raw: str, settings: RoomSettings) -> UpdateRoomRequest:
    if field == "name":
        return UpdateRoomRequest(name=parse_name(raw))
    if field == "budget":
        parts = raw.split()
        if len(parts) != 2:
            raise ValueError(FIELDS["budget"].prompt)
        minimum, maximum = map(parse_budget, parts)
        validate_budget_range(minimum, maximum)
        settings.budget_min = minimum
        settings.budget_max = maximum
    elif field == "currency":
        settings.currency = parse_currency(raw)
    elif field == "date":
        settings.exchange_date = parse_exchange_date(raw)
    else:
        raise StaleAction
    return UpdateRoomRequest(settings=settings)


async def save(
    target: Message | CallbackQuery,
    room_id: UUID,
    body: UpdateRoomRequest,
    api: UserAPI,
    state: FSMContext,
) -> None:
    room = await api.model(
        lambda client: update_room.asyncio_detailed(room_id, client=client, body=body),
        RoomDetail,
    )
    await state.clear()
    await show_settings(target, room, "Изменения сохранены.\n\n")


async def save_text(message: Message, api: UserAPI, state: FSMContext) -> None:
    draft = await state.get_data()
    room = await fetch_room(api, expand(draft["room_key"]))
    if not room.capabilities.edit_settings:
        await state.clear()
        await show_settings(message, room)
        return
    try:
        body = text_update(draft["field"], message.text or "", room.settings)
    except StaleAction:
        raise
    except ValueError as error:
        await message.answer(str(error), reply_markup=stop())
        return
    try:
        await save(message, room.id, body, api, state)
    except BackendError as error:
        if error.status != 422:
            raise
        await message.answer("Сервер отклонил значение. Проверьте ввод.", reply_markup=stop())


async def save_exchange(
    query: CallbackQuery, callback_data: Click, api: UserAPI, state: FSMContext
) -> None:
    if (await state.get_data()).get("room_key") != callback_data.key:
        raise StaleAction
    try:
        kind = ExchangeType(callback_data.extra)
    except ValueError:
        raise StaleAction from None
    room = await fetch_room(api, expand(callback_data.key))
    if not room.capabilities.edit_settings:
        await state.clear()
        await show_settings(query, room)
        return
    room.settings.exchange_type = kind
    await save(query, room.id, UpdateRoomRequest(settings=room.settings), api, state)


def build_router() -> Router:
    router = Router(name="room_settings")
    router.callback_query.register(settings_menu, Click.filter(F.action == Action.SETTINGS))
    router.callback_query.register(begin_edit, Click.filter(F.action == Action.SETTING_EDIT))
    router.callback_query.register(
        save_exchange, RoomSettingsDraft.exchange, Click.filter(F.action == Action.SETTING_EXCHANGE)
    )
    router.message.register(save_text, RoomSettingsDraft.text, F.text & ~F.text.startswith("/"))
    return router
