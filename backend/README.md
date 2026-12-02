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

Тесты с реальным PostgreSQL требуют `SANTA_TEST_DATABASE_URL` и применённых
миграций. Сервис `checks` передаёт URL и применяет миграции автоматически.
Запускайте его из корня проекта
с отдельным именем Compose-проекта, чтобы поднять собственную тестовую БД:

```sh
docker compose -p santa-checks --env-file infra/.env -f infra/compose.yaml run --build --rm checks
docker compose -p santa-checks --env-file infra/.env -f infra/compose.yaml down
```

## Telegram Auth

Для входа Mini App задайте `SANTA_TELEGRAM_BOT_TOKEN` и
`SANTA_WEB_ORIGIN` (точный HTTPS origin Mini App и публичного API без пути).
Backend проверяет [подпись Telegram initData](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)
и выдаёт защищённую HttpOnly cookie. Вход и запросы с cookie, меняющие
состояние, требуют совпадающего заголовка `Origin`.

Для обмена учётных данных из проверенного ботом update задайте отдельный
случайный `SANTA_BOT_SERVICE_TOKEN` длиной от 32 символов. Бот отправляет его
как bearer только во внутренний API. Полученный пользовательский bearer
передаётся в API от имени пользователя. Токены сессий хранятся в PostgreSQL
в виде хешей. Logout отзывает только текущую сессию.

Временные значения для разработки указаны в `infra/.env.example`.
Лимит входов и обменов действует на один процесс API и учитывает адрес клиента
от доверенного прокси. По умолчанию за Caddy применяется общий лимит на его
адрес. Чтобы лимитировать клиентов раздельно, укажите адрес доверенного
прокси в `SANTA_TRUSTED_PROXIES`. Для нескольких процессов нужен общий лимит.

## Комнаты и приглашения

Для выдачи Telegram-ссылок задайте `SANTA_TELEGRAM_BOT_USERNAME` без `@`.
Ссылка передаёт тот же код, который можно ввести вручную. API выдаёт код
администратору до жеребьёвки. Ротация отзывает прежний код, а отдельный отзыв
закрывает приглашение до следующей ротации.
[Документация Telegram по deep links](https://core.telegram.org/bots/features#deep-linking)

`SANTA_INVITATION_TTL_SECONDS` задаёт срок новых приглашений. Пустое значение
оставляет код действующим до отзыва, ротации или закрытия комнаты. Код B2
состоит из 16 символов Base32. Preview и
вступление используют общий лимит на аккаунт в процессе API
(`SANTA_INVITATION_REQUESTS_PER_MINUTE`, по умолчанию 30).
