from base64 import b64decode, urlsafe_b64encode
from binascii import Error as Base64Error
from enum import StrEnum
from uuid import UUID

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.handlers.common import StaleAction


class Action(StrEnum):
    MENU = "m"
    ROOMS = "rs"
    HISTORY = "rh"
    PROFILE = "p"
    CREATE = "new"
    JOIN = "join"
    JOIN_CONFIRM = "jc"
    ROOM = "r"
    RULES = "rules"
    MEMBERS = "members"
    ADMINS = "adm"
    ADMIN_PROMOTE = "ap"
    ADMIN_DEMOTE = "ad"
    ADMIN_PROMOTE_CONFIRM = "apc"
    ADMIN_DEMOTE_CONFIRM = "adc"
    TRANSFER_SELECT = "ts"
    TRANSFER = "tr"
    TRANSFER_CONFIRM = "trc"
    SETTINGS = "set"
    SETTING_EDIT = "se"
    SETTING_EXCHANGE = "sx"
    REMOVE_SELECT = "rms"
    REMOVE = "rm"
    REMOVE_CONFIRM = "rmc"
    WISHLIST = "wish"
    INVITATION = "inv"
    ROTATE = "rot"
    REVOKE = "rev"
    INVITE_CUSTOM = "cu"
    DRAW = "d"
    DRAW_CONFIRM = "dc"
    REVEAL = "re"
    RECIPIENT = "rec"
    PHOTO = "photo"
    READY = "yes"
    NOT_READY = "no"
    REMIND = "rem"
    LEAVE = "l"
    LEAVE_CONFIRM = "lc"
    COMPLETE = "c"
    COMPLETE_CONFIRM = "cc"
    CANCEL = "can"
    CANCEL_CONFIRM = "cac"
    PARTICIPATE = "in"
    OBSERVE = "out"
    DRAFT_IN = "di"
    DRAFT_OUT = "do"
    DRAFT_TOGETHER = "dt"
    DRAFT_SECRET = "ds"
    DRAFT_SAVE = "save"
    INVITE_NO_PHOTO = "np"
    STOP = "stop"
    CLOSE = "close"
    WISH_COMMENT = "wc"
    GIFT_ADD = "ga"
    GIFT_EDIT = "ge"
    GIFT_TITLE = "gt"
    GIFT_COMMENT = "gc"
    GIFT_URL = "gu"
    GIFT_PHOTO = "gp"
    GIFT_UNLINK = "gup"
    GIFT_DELETE = "gd"
    GIFT_DELETE_CONFIRM = "gdc"


ICONS = {
    Action.MENU: "◀️",
    Action.ROOMS: "ℹ️",
    Action.HISTORY: "🕘",
    Action.PROFILE: "👤",
    Action.CREATE: "❇️",
    Action.JOIN: "✴️",
    Action.JOIN_CONFIRM: "✅",
    Action.RULES: "📜",
    Action.MEMBERS: "📄",
    Action.ADMINS: "👥",
    Action.SETTINGS: "⚙️",
    Action.PARTICIPATE: "🎁",
    Action.OBSERVE: "⏸",
    Action.WISHLIST: "✨",
    Action.INVITATION: "✉️",
    Action.DRAW: "🎲",
    Action.REVEAL: "✉️",
    Action.RECIPIENT: "🎁",
    Action.PHOTO: "📷",
    Action.READY: "✅",
    Action.REMIND: "🔔",
    Action.LEAVE: "🚪",
    Action.STOP: "↩️",
    Action.CLOSE: "🚫",
    Action.WISH_COMMENT: "💬",
    Action.GIFT_ADD: "➕",
    Action.GIFT_EDIT: "✏️",
    Action.GIFT_TITLE: "✏️",
    Action.GIFT_COMMENT: "💬",
    Action.GIFT_URL: "🔗",
    Action.GIFT_PHOTO: "📷",
    Action.GIFT_UNLINK: "🗑️",
    Action.GIFT_DELETE: "🗑️",
}


class Click(CallbackData, prefix="s"):
    action: Action
    key: str = ""
    extra: str = ""


def compact(value: UUID) -> str:
    return urlsafe_b64encode(value.bytes).decode("ascii").rstrip("=")


def expand(value: str) -> UUID:
    if len(value) != 22 or "=" in value:
        raise StaleAction
    try:
        result = UUID(bytes=b64decode(value + "==", altchars=b"-_", validate=True))
    except (ValueError, Base64Error):
        raise StaleAction from None
    if compact(result) != value:
        raise StaleAction
    return result


def button(
    text: str, action: Action, key: str | UUID = "", extra: str | UUID = ""
) -> InlineKeyboardButton:
    payload = Click(
        action=action,
        key=compact(key) if isinstance(key, UUID) else key,
        extra=compact(extra) if isinstance(extra, UUID) else extra,
    )
    icon = {"Назад": "◀️", "Дальше": "▶️", "К комнате": "◀️"}.get(text, ICONS.get(action))
    return InlineKeyboardButton(
        text=f"{icon} {text}" if icon else text, callback_data=payload.pack()
    )


def keyboard(*rows: list[InlineKeyboardButton]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[*rows, [button("Закрыть", Action.CLOSE)]])


def back(room_id: UUID) -> InlineKeyboardMarkup:
    return keyboard([button("К комнате", Action.ROOM, room_id)])


def stop() -> InlineKeyboardMarkup:
    return keyboard([button("Прервать диалог", Action.STOP)])
