from aiogram.fsm.state import State, StatesGroup


class CreateRoomDraft(StatesGroup):
    name = State()
    participation = State()
    budget_min = State()
    budget_max = State()
    currency = State()
    date = State()
    exchange = State()
    confirm = State()


class JoinDraft(StatesGroup):
    code = State()


class RoomSettingsDraft(StatesGroup):
    text = State()
    exchange = State()


class InviteDraft(StatesGroup):
    text = State()
    photo = State()


class WishlistDraft(StatesGroup):
    text = State()
    photo = State()
