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

Новые приглашения действуют без срока до отзыва, ротации или закрытия регистрации.
Ранее выданные коды с заданной датой истечения можно заменить ротацией. Код
состоит из восьми символов Base32. Приглашения прежнего формата нужно обновить через ротацию. Preview и
вступление используют общий лимит на аккаунт в процессе API
(`SANTA_INVITATION_REQUESTS_PER_MINUTE`, по умолчанию 30).

## Вишлисты и фотографии

Задайте `SANTA_S3_BUCKET` для приватного бакета и при необходимости
`SANTA_S3_ENDPOINT_URL`, регион и пару S3-ключей. AWS может использовать
цепочку стандартных credentials. Для чтения, записи и удаления нужны права
на объекты префикса `wishlist/`. API выдаёт JPEG через `Media.url` с проверкой
сессии. `SANTA_WEB_ORIGIN` определяет HTTPS-адрес этого URL за прокси.
Для внешнего S3 Compose даёт API и worker исходящее соединение.

Временные технические ограничения загрузки: JPEG, PNG и WebP, один кадр,
до 20 мегапикселей. `SANTA_MEDIA_MAX_BYTES` ограничивает вход и результат,
по умолчанию 8 МиБ. Сервис уменьшает изображения до 2048 пикселей по длинной
стороне и удаляет метаданные.

После миграции запустите очистку вместе с API:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml --profile media up --build -d
```

Worker повторяет удаление после сбоя. Резерв незавершённой загрузки
становится доступен для очистки через час. Успешная загрузка без ссылок
на карточки становится доступна для очистки через сутки. Для проверки с
локальным S3 укажите тестовые `SANTA_S3_BUCKET`, `SANTA_S3_ACCESS_KEY_ID`
и `SANTA_S3_SECRET_ACCESS_KEY`, затем запустите из корня проекта:

```sh
docker compose -p santa-media-checks --env-file infra/.env -f infra/compose.yaml -f infra/compose.media-test.yaml run --build --rm checks
docker compose -p santa-media-checks --env-file infra/.env -f infra/compose.yaml -f infra/compose.media-test.yaml down
```

Тестовый бакет создаёт SeaweedFS в приватной сети.
[Документация SeaweedFS](https://github.com/seaweedfs/seaweedfs#quick-start)

## Жеребьёвка и уведомления

После миграции запустите worker с настроенным `SANTA_TELEGRAM_BOT_TOKEN`.
Очередь сохраняется в PostgreSQL, а отправка начинается при запуске worker:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml --profile notifications up --build -d
```

До жеребьёвки доступны вступление, выход и удаление участников. После неё
даритель открывает конверт и может изменить отметку готовности до завершения.
Открытый конверт, вишлист и фото остаются доступны в истории.

Worker ограничивает отправку всеми экземплярами до 20 сообщений в секунду
и до одного сообщения в секунду на чат. При ответе 429 он учитывает
`retry_after`, а при временной ошибке увеличивает интервал повторной попытки.
Если Telegram принял сообщение, а worker потерял подтверждение, возможна
повторная доставка. Напоминания ограничены одним запуском на комнату за
15 минут. [Лимиты Telegram](https://core.telegram.org/bots/faq#broadcasting-to-users)

API отдаёт состояние очереди в приватном `/metrics`. Worker отдаёт метрики
отправки на приватном порту `8001` по пути `/metrics`.
`SANTA_SYSTEM_ADMIN_TELEGRAM_IDS` принимает список Telegram ID через запятую
для доступа к агрегатам `GET /internal/v1/stats` с пользовательским bearer.
Счётчик участников включает действующие участия в открытых комнатах,
а число запущенных игр — активные и завершённые жеребьёвки.
