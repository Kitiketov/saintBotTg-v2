# Backend Foundation

## Локальный запуск

Скопируйте `infra/.env.example` в `infra/.env` и заполните
`POSTGRES_PASSWORD` случайной hex-строкой. Для bootstrap и тестов используйте
локальную БД. Из корня проекта выполните:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml run --build --rm migrate
docker compose --env-file infra/.env -f infra/compose.yaml up --build -d --wait
```

Caddy слушает `https://localhost:8443` с локальным сертификатом и проксирует
только `/api/v1/*`. Прямого доступа к PostgreSQL и API с хоста нет.
Проверить живость, доступность базы и метрики можно внутри контейнера API:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml exec -T api python -c "from urllib.request import urlopen; base = 'http://127.0.0.1:8000'; print(urlopen(base + '/health/live').read().decode()); print(urlopen(base + '/health/ready').read().decode()); print(urlopen(base + '/metrics').read().decode())"
```

Минимальные настройки API передаются через окружение. `SANTA_DATABASE_URL`
обязателен. `SANTA_LOG_LEVEL` по умолчанию имеет значение `INFO`,
`SANTA_READINESS_TIMEOUT_SECONDS` — `2`. Миграции выполняются отдельной командой
`migrate`. Добавляйте будущие ORM-модели в общую `Base.metadata` и импортируйте
их явно в `migrations/env.py` до запуска Alembic.

## Проверки

Из каталога `backend` с установленным uv доступны проверки без Docker:

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
```

Тесты с реальным PostgreSQL требуют `SANTA_TEST_DATABASE_URL`. Сервис
`checks` передаёт этот URL автоматически. Запускайте его из корня проекта
с отдельным именем Compose-проекта, чтобы поднять собственную тестовую БД:

```sh
docker compose -p santa-checks --env-file infra/.env -f infra/compose.yaml run --build --rm checks
docker compose -p santa-checks --env-file infra/.env -f infra/compose.yaml down
```
