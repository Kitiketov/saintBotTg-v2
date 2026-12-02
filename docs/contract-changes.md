# API contract changes

Baseline: `contracts/openapi.yaml` — проект контракта на 34 операции, не работающий API. Реализованные операции и изменения фиксирует backend-поток.

| Этап / дата | OperationId / schema | Изменение и совместимость | Действия frontend |
| --- | --- | --- | --- |
| Baseline | Draft v1 | Начальная спецификация | Использовать для dev/test и генерации после настройки |
| B1 | `login_telegram`, `exchange_bot_session`, `logout`, `get_me` | Маршруты реализованы по draft. Для входа и выхода с cookie проверяется HTTPS Origin. Добавлен ответ 503 при отключённой конфигурации auth. Схемы успешных ответов и operationId сохранены. | Вызывать cookie API с того же HTTPS origin. Сессия передаётся в HttpOnly cookie. |
| B2 | Rooms, Invitations, Capabilities | Реализованы операции комнат, состава и приглашений. Добавлены операция `revoke_invitation`, необязательные `cancel_room`, `set_participation` и `revoke_invitation` в capabilities и 503 для выдачи ссылки без настройки имени бота. Существующие operationId и обязательные поля сохранены. | Использовать capabilities API для отмены комнаты, изменения участия и отзыва кода. Для отдельного отзыва использовать `DELETE /api/v1/rooms/{room_id}/invitation`. |
