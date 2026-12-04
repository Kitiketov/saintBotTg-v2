# Project

- Цель и обязательный функционал: [requirements](docs/requirements.md). V1 — только источник сценариев; V2 реализуется с нуля.
- Текущий релиз: чатовый Telegram Bot + Mini App, единый backend; сайт и другие способы входа вне scope.
- Modular Monolith, Clean Architecture, punq + AppContainer, PostgreSQL, SQLAlchemy async, Alembic, private S3.
- Worker — отдельный процесс из backend image; PostgreSQL jobs, без Kafka/RabbitMQ/Celery/Kubernetes без ADR.
- Backend — единственный источник бизнес-правил, состояния и capabilities; клиенты используют общие контракты.
- [Architecture](docs/architecture.md) · [Domain](docs/domain.md) · [Database](docs/database.md) · [Observability](docs/observability.md) · [ADR](docs/adr/README.md).
- Начало работы: прочитай [workflow](docs/development.md), [roadmap](docs/roadmap.md) и progress своего потока; затем вложенные AGENTS.md по области задачи.
- Backend + Bot: `backend/`, `bot/`, `contracts/`, `infra/`, `scripts/`, профильная документация; не редактируй `web/`.
- Frontend: `web/`, frontend progress и roadmap; не меняй API или backend самовольно.
- Не меняй требования молча; открытые вопросы в requirements не считаются утверждёнными. Продолжай независимые задачи.
- Для каждой новой функции определяй допустимые входные данные, ограничения ресурсов и граничные тесты до реализации. Отражай правила в контракте и согласовывай новые продуктовые лимиты.
- Реализуй один проверяемый этап за раз, запускай проверки, обновляй progress; не выполняй push/deploy без разрешения.
## Git

- Делай коммит после каждой логически завершённой задачи, не дожидаясь завершения всего этапа.
- Перед коммитом запускай соответствующие тесты, линтеры и проверки типов.
- Используй Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`.
- Включай в коммит только изменения, относящиеся к текущей задаче.
- Обновляй roadmap и progress вместе с реализацией.
- Не запрашивай подтверждение для локальных коммитов.
- Не выполняй push, merge, rebase или force-push без разрешения.
- Не коммить секреты, `.env` и пользовательские данные.
