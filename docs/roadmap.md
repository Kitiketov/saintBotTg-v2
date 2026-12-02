# Backend + Bot roadmap

- [x] B0 Foundation — uv, Ruff/mypy/pytest, config, DI, UoW, FastAPI, Alembic, health, logging, базовые метрики, Compose и smoke tests (NFR-02/04/05).
- [x] B1 Auth/users — identities, Telegram initData, sessions, bot exchange, access tests (FR-01, NFR-03).
- [x] B2 Rooms — вертикальный срез создания, списки, правила, membership, admins, invite rotation, concurrency tests (FR-02/03/04).
- [x] B3 Wishlists/media — подарки, фото, S3, доступ, cleanup, тесты (FR-05).
- [x] B4 Draw + jobs — атомарные assignments и jobs, reveal, ready, statistics, retries/leases, Telegram limits (FR-06/07).
- [x] B5 Chat bot — новый aiogram, generated API, handlers/presenters, кнопки, deep links, FSM, диагностика (FR-08 и FR-01–07).
- [x] Публикации владельца (FR-09) — `/invite` через персональный Inline Mode и `/post` с подтверждением, очередью и отчётом.
- [ ] B6 Release — API drift, интеграция с Mini App, CI, metrics dashboards, backup/restore, security и load tests (NFR-01–05).
  - [x] Согласован восьмисимвольный формат кодов приглашений для API и клиентов.
  - [x] Ссылки на комнаты открывают экран вступления в Mini App.
  - [x] Показывать ссылки на Telegram у получателя и в списке участников в обоих клиентах.
  - [x] Уведомление о жеребьёвке открывает комнату в Mini App или конверт в чате бота.
  - [x] Указывать название комнаты в уведомлениях и давать два перехода в напоминании организатора.
  - [x] Обновлять чатовые меню на месте, закрывать их кнопкой и скрывать имя получателя спойлером.
  - [x] Редактировать свой вишлист прямо в чате Telegram.
  - [x] Раздельные команды управления dev и prod. Ссылка на Grafana из бота.
  - [x] Создание и переименование комнаты принимают до 15 символов. Вступление выполняется по коду.
  - [x] Проверять диапазон бюджета в чат-боте до перехода к валюте.
  - [x] CI для backend, бота и Mini App. Сравнение операций с OpenAPI и проверка воспроизводимости клиентов.
  - [x] Метрики API и worker, Grafana и первичные правила Prometheus.
  - [x] Локальная проверка границы публичного HTTPS. Контрольное восстановление PostgreSQL и медиа.
  - [x] Подключить production-сборку Mini App к backend (F6).
  - [ ] Подтвердить сценарии в реальном Telegram на dev-стенде.
  - [ ] Перейти на прямой экспорт OpenAPI после согласования схем ошибок и обновления обоих клиентов.
  - [ ] Настроить внешнее резервирование и доставку алертов. Провести нагрузочную приёмку на целевом стенде.
- [ ] B7 Legacy migration — только после согласования необходимости; не пересчитывать существующие пары (NFR-02).

Этапы завершать по критериям requirements, а не по наличию папок. Неотложные открытые вопросы фиксировать в progress; зависимые сценарии не считать принятыми без решения.
