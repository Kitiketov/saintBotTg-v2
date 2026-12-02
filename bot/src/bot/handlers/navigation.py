from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.api_client.backend import UserAPI
from bot.api_client.generated.api.internal import get_system_stats
from bot.api_client.generated.api.users import get_me
from bot.api_client.generated.models import SystemStats, User
from bot.config import Settings
from bot.handlers.common import chat_message
from bot.handlers.join import show_invitation_preview
from bot.keyboards.actions import Action, Click
from bot.keyboards.rooms import menu


async def show_menu(message: Message, settings: Settings) -> None:
    await message.answer(
        "Тайный Санта. Что хотите сделать?", reply_markup=menu(settings.web_origin)
    )


async def start(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    api: UserAPI,
    settings: Settings,
) -> None:
    await state.clear()
    if command.args:
        await show_invitation_preview(message, api, command.args)
    else:
        await show_menu(message, settings)


async def open_menu(message: Message, state: FSMContext, settings: Settings) -> None:
    await state.clear()
    await show_menu(message, settings)


async def menu_button(query: CallbackQuery, state: FSMContext, settings: Settings) -> None:
    await state.clear()
    await show_menu(chat_message(query), settings)


async def show_profile(message: Message, api: UserAPI) -> None:
    user = await api.model(lambda client: get_me.asyncio_detailed(client=client), User)
    await message.answer(f"Ваше имя в Тайном Санте — {user.display_name}")


async def profile_command(message: Message, api: UserAPI) -> None:
    await show_profile(message, api)


async def profile_button(query: CallbackQuery, api: UserAPI) -> None:
    await show_profile(chat_message(query), api)


async def system_status(message: Message, api: UserAPI) -> None:
    stats = await api.model(
        lambda client: get_system_stats.asyncio_detailed(client=client), SystemStats
    )
    await message.answer(
        f"Пользователей — {stats.users}\n"
        f"Активных участий в обмене — {stats.participants}\n"
        f"Комнат — {stats.rooms}\nЖеребьёвок — {stats.started_games}"
    )


async def delivery_test(message: Message, api: UserAPI) -> None:
    await api.model(lambda client: get_system_stats.asyncio_detailed(client=client), SystemStats)
    await message.answer(f"Тестовое сообщение доставлено в этот чат. Код запроса {api.request_id}.")


def build_router() -> Router:
    router = Router(name="navigation")
    router.message.register(start, CommandStart())
    router.message.register(open_menu, Command("menu", "help", "cancel"))
    router.callback_query.register(
        menu_button, Click.filter(F.action.in_({Action.MENU, Action.STOP}))
    )
    router.message.register(profile_command, Command("profile"))
    router.callback_query.register(profile_button, Click.filter(F.action == Action.PROFILE))
    router.message.register(system_status, Command("status"))
    router.message.register(delivery_test, Command("test"))
    return router
