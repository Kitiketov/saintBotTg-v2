# Backend + Bot progress

- Завершён B1 Auth/users. Mini App входит по подписанному свежему Telegram initData, бот обменивает сервисный credential и данные проверенного update на короткую bearer-сессию через внутренний API. Оба получают один UUID пользователя. Доступны `/users/me` и отзыв текущей сессии.
- В PostgreSQL добавлены `users`, `user_identities` и `sessions`. Хранятся хеши токенов. Cookie защищена атрибутами Secure, HttpOnly и SameSite, запросы с cookie, меняющие состояние, проверяют HTTPS Origin. Лимит входов и обменов действует на процесс API. Временные TTL и параметры запуска описаны в [backend README](../backend/README.md).
- Проверки прошли. Ruff lint/format, mypy, 18 тестов на PostgreSQL 16, downgrade до `0001`, повторный upgrade и `alembic check`. Сверены четыре операции и пять схем с draft OpenAPI. В Compose проверены вход, профиль и logout через Caddy по HTTPS, общий UUID с внутренним обменом и недоступность внутреннего маршрута через Caddy. Проверка использовала синтетический initData.
- Следующий этап — B2 Rooms из [roadmap](roadmap.md). Сквозной сценарий FR-01 с созданием комнаты из чата и просмотром в Mini App проверяется после реализации клиентов и комнат. Продуктовые TTL остаются открытым вопросом в [requirements §8](requirements.md).

После каждого этапа замени этот краткий статус фактическими результатами, проверками, блокерами и следующим шагом.
