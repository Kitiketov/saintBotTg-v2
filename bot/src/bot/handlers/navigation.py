from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message

from bot.api_client.backend import UserAPI
from bot.api_client.generated.api.internal import get_system_stats
from bot.api_client.generated.api.users import get_me
from bot.api_client.generated.models import SystemStats, User
from bot.config import Settings
from bot.handlers.common import chat_message, close_screen, show_screen
from bot.handlers.join import show_invitation_preview
from bot.keyboards.actions import Action, Click, button, keyboard
from bot.keyboards.rooms import menu


async def show_menu(target: Message | CallbackQuery, settings: Settings) -> None:
    await show_screen(
        target, "Тайный Санта. Что хотите сделать?", reply_markup=menu(settings.web_origin)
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
    await show_menu(query, settings)


async def close_button(query: CallbackQuery, state: FSMContext) -> None:
    message = chat_message(query)
    if message.reply_markup and any(
        item.callback_data == Click(action=Action.STOP).pack()
        for row in message.reply_markup.inline_keyboard
        for item in row
    ):
        await state.clear()
    await close_screen(message)


async def show_profile(target: Message | CallbackQuery, api: UserAPI) -> None:
    user = await api.model(lambda client: get_me.asyncio_detailed(client=client), User)
    await show_screen(
        target,
        f"Ваше имя в Тайном Санте — {user.display_name}",
        reply_markup=keyboard([button("В меню", Action.MENU)]),
    )


async def profile_command(message: Message, api: UserAPI) -> None:
    await show_profile(message, api)


async def profile_button(query: CallbackQuery, api: UserAPI) -> None:
    await show_profile(query, api)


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


async def grafana(message: Message, settings: Settings) -> None:
    if not message.from_user or message.from_user.id != settings.telegram_publication_owner_id:
        await message.answer("Команда доступна владельцу бота.")
    elif settings.grafana_url:
        await message.answer(
            "Панель мониторинга Тайного Санты.",
            reply_markup=keyboard(
                [InlineKeyboardButton(text="Открыть Grafana", url=settings.grafana_url)]
            ),
        )
    else:
        await message.answer("Адрес Grafana пока не настроен.")


def build_router() -> Router:
    router = Router(name="navigation")
    router.message.register(start, CommandStart())
    router.message.register(open_menu, Command("menu", "help", "cancel"))
    router.callback_query.register(
        menu_button, Click.filter(F.action.in_({Action.MENU, Action.STOP}))
    )
    router.callback_query.register(close_button, Click.filter(F.action == Action.CLOSE))
    router.message.register(profile_command, Command("profile"))
    router.callback_query.register(profile_button, Click.filter(F.action == Action.PROFILE))
    router.message.register(system_status, Command("status"))
    router.message.register(delivery_test, Command("test"))
    router.message.register(grafana, Command("grafana"))
    return router
