from bot.api_client.generated.models import InvitationPreview, RoomDetail, RoomSettings, RoomStatus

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
    format_ = "вместе" if settings.exchange_type.value == "together" else "тайно"
    return f"Бюджет — {budget}\nДата обмена — {date}\nВручение — {format_}"


def room_text(room: RoomDetail) -> str:
    return (
        f"{room.name}\n{STATUSES[room.status]}\n\n"
        f"Участвуют — {room.stats.participants}\n"
        f"Вишлисты заполнены — {room.stats.wishlists_filled}\n"
        f"Подарки готовы — {room.stats.gifts_ready}"
    )


def preview_text(preview: InvitationPreview) -> str:
    return f"{preview.name}\n\n{rules(preview.settings)}"
