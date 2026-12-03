from bot.api_client.backend import BackendError

MESSAGES = {
    "last_admin": "Сначала назначьте другого администратора.",
    "registration_closed": "Запись в комнату уже закрыта.",
    "room_closed": "Комната закрыта для изменений.",
    "created_rooms_full": "У вас уже 10 созданных открытых комнат. Закройте одну из них.",
    "room_full": "В этой комнате больше нет свободных мест.",
    "wishlist_full": "Вишлист заполнен. Удалите один подарок, чтобы добавить новый.",
    "room_not_active": "Действие доступно после жеребьёвки.",
    "invitation_not_found": "Приглашение устарело или отозвано. Попросите новый код.",
    "invitation_unavailable": "Ссылка на бота пока не настроена.",
    "not_enough_participants": "Для жеребьёвки нужны хотя бы два участника обмена.",
    "envelope_sealed": "Сначала откройте конверт.",
    "admin_removal_requires_demotion": "Сначала снимите права в разделе «Администраторы».",
}

STATUS_MESSAGES = {
    401: "Сеанс истёк. Попробуйте открыть меню снова.",
    403: "У вас нет доступа к этому действию.",
    404: "Комната или действие больше недоступны.",
    409: "Состояние комнаты изменилось. Откройте её снова.",
    422: "Проверьте введённые данные.",
    429: "Слишком много попыток. Попробуйте позднее.",
}


def explain(error: BackendError) -> str:
    message = MESSAGES.get(error.code) or STATUS_MESSAGES.get(error.status)
    if message is not None:
        return message
    return f"Сервис временно недоступен. Код запроса {error.request_id}."
