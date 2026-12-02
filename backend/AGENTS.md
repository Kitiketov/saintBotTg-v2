# Backend

- Python, uv, FastAPI, SQLAlchemy 2 async, asyncpg, Alembic, Pydantic, punq; Ruff, mypy, pytest.
- Архитектурный эталон: [FKB Banana](https://github.com/Kitiketov/fkb_banana/tree/main/backend); локальное описание и примеры — [backend conventions](../docs/backend-conventions.md).
- Используй локальные соглашения как рабочий стандарт; внешний репозиторий нужен только для уточнения, не для повторного проектирования.
- Один use case на файл, типизированный `execute()`, constructor injection; без ненужных базовых CRUD-абстракций.
- ORM и SQLAlchemy expressions вместо сырого SQL; миграции только Alembic.
- Проверяй Ruff, mypy, pytest и drift контракта; unit / integration / system раздельно.
- Логирование и метрики: [observability](../docs/observability.md).
