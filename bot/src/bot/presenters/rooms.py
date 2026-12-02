from aiogram.enums import MessageEntityType
from aiogram.types import MessageEntity

from bot.api_client.generated.models import (
    ExchangeType,
    InvitationPreview,
    RoomDetail,
    RoomSettings,
    RoomStatus,
)

EXCHANGE_LABELS = {
    ExchangeType.TOGETHER: "Вручить на встрече",
    ExchangeType.SECRET: "Подложить подарок",
}

STATUSES = {
    RoomStatus.REGISTRATION: "Идёт запись",
    RoomStatus.ACTIVE: "Жеребьёвка прошла",
    RoomStatus.COMPLETED: "Завершена",
    RoomStatus.CANCELLED: "Отменена",
}


def rules(settings: RoomSettings) -> str:
    budget = settings.currency
    if settings.budget_min is not None or settings.budget_max is not None:
        lower = f"от {settings.budget_min:g}" if settings.budget_min is not None else ""
        upper = f"до {settings.budget_max:g}" if settings.budget_max is not None else ""
        budget = " ".join(part for part in (lower, upper, settings.currency) if part)
    else:
        budget = "не задан"
    date = settings.exchange_date.strftime("%d.%m.%Y") if settings.exchange_date else "не задана"
    format_ = EXCHANGE_LABELS[settings.exchange_type]
    return f"Бюджет — {budget}\nДата обмена — {date}\nВручение — {format_}"


def room_text(room: RoomDetail) -> str:
    participation = ""
    if room.capabilities.set_participation is True:
        participation = (
            "Вы участвуете в обмене."
            if room.my_membership.participates
            else "Вы только управляете комнатой. Можно вернуться в обмен до жеребьёвки."
        ) + "\n\n"
    return (
        f"{room.name}\n{STATUSES[room.status]}\n\n"
        f"{participation}"
        f"Участвуют — {room.stats.participants}\n"
        f"Вишлисты заполнены — {room.stats.wishlists_filled}\n"
        f"Подарки готовы — {room.stats.gifts_ready}"
    )


def preview_text(preview: InvitationPreview) -> str:
    return f"{preview.name}\n\n{rules(preview.settings)}"


def utf16_length(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def telegram_profile_entity(username: str, before: str) -> MessageEntity:
    return MessageEntity(
        type=MessageEntityType.TEXT_LINK,
        offset=utf16_length(before),
        length=len(username) + 1,
        url=f"https://t.me/{username}?profile",
    )
