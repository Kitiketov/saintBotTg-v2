# Backend + Bot progress

- Завершён B0 Foundation. Добавлены FastAPI, конфигурация из окружения, punq DI, общий SQLAlchemy UoW с явным commit и базовая ревизия Alembic. Локальный Compose поднимает API, PostgreSQL и Caddy. Порядок запуска и проверок описан в [backend README](../backend/README.md).
- В приватной сети доступны health checks и Prometheus-метрики HTTP, БД и процесса. API пишет логи в stdout и возвращает `X-Request-ID`. Публичный draft OpenAPI сохранён, служебные маршруты исключены из схемы FastAPI.
- Проверки прошли. Ruff lint/format, mypy и 7 тестов pytest с PostgreSQL 16. Alembic прошёл цикл `upgrade head → downgrade base → upgrade head` и `alembic check`. Compose smoke подтвердил, что readiness меняется с 200 на 503 и обратно при остановке и запуске PostgreSQL, а liveness остаётся 200. Через Caddy служебные и внутренние маршруты возвращают 404.
- Открытые продуктовые вопросы остаются в [requirements §8](requirements.md). Следующий этап — B1 Auth/users из [roadmap](roadmap.md).

После каждого этапа замени этот краткий статус фактическими результатами, проверками, блокерами и следующим шагом.
