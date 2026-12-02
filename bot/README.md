# Чатовый Telegram-бот

Бот работает в личных чатах и обращается к backend через приватную сеть.
Backend определяет доступность действий. В памяти одного процесса хранятся
черновики диалогов и короткоживущие сессии, а комнаты и данные игры хранятся в
PostgreSQL. После перезапуска черновик нужно начать заново.

## Запуск

Скопируйте `infra/.env.example` в `infra/.env` и настройте PostgreSQL.
Задайте `SANTA_TELEGRAM_BOT_TOKEN`, отдельный случайный
`SANTA_BOT_SERVICE_TOKEN` длиной от 32 символов, `SANTA_TELEGRAM_BOT_USERNAME`
без `@` и публичный HTTPS origin Mini App в `SANTA_WEB_ORIGIN`.
Из корня проекта:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml run --build --rm migrate
docker compose --env-file infra/.env -f infra/compose.yaml --profile bot --profile notifications up --build -d
```

Для показа фото понадобится приватный S3. Параметры описаны в
[backend README](../backend/README.md).

## Сценарии

- `/start` и `/menu` открывают меню. `/new` запускает создание комнаты.
  `/join` принимает код или Telegram-ссылку и показывает предпросмотр перед
  вступлением. Ссылка вида `https://t.me/<bot>?start=<code>` открывает тот же
  предпросмотр. [Документация Telegram по deep links](https://core.telegram.org/bots/features#deep-linking)
- `/rooms` и `/history` показывают комнаты. Действия внутри комнаты
  включают приглашения, просмотр состава и правил, жеребьёвку, конверт,
  готовность, напоминания, отмену и завершение.
- Администратор может подготовить приглашение со своим текстом и фото.
  Бот выдаёт готовое сообщение в личном чате для пересылки.
- Кнопки Mini App передают `room_id` и `screen` в URL. Значения `screen`
  для B5 — `wishlist`, `settings` и `admins`. Навигацию по этим параметрам
  должен подключить frontend в рамках интеграции.
- Для пользователей из `SANTA_SYSTEM_ADMIN_TELEGRAM_IDS` доступны `/status`
  с системными агрегатами и `/test` с тестовым ответом в текущем чате.

## Проверки

Из каталога `bot`:

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
```

Тест с реальным backend использует `SANTA_TEST_BOT_BACKEND` и
`SANTA_TEST_BOT_SERVICE_TOKEN`. Передайте их тестовому Compose-проекту
после применения миграций и запуска API, затем запустите
`docker compose --env-file infra/.env -f infra/compose.yaml run --build --rm bot-checks`.
Telegram updates и ответы в этих тестах имитируются локально.
Команда генерации клиента находится в [contracts README](../contracts/README.md).
