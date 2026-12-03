# Проверки перед релизом

## Dev и production

| Окружение | URL | Compose-проект | Конфигурация на VPS |
|---|---|---|---|
| dev | https://dev.kotanta.ru | `kotanta-dev` | `/opt/kotanta-dev/.env` |
| prod | https://kotanta.ru | `kotanta-prod` | `/opt/kotanta-prod/.env` |

Общий HTTPS-прокси работает в проекте `kotanta-edge`. Приложения и Grafana
слушают отдельные порты на loopback, PostgreSQL и S3 используют отдельные
тома и сети. `scripts/prepare_hosted.sh` устанавливает конфигурацию прокси
и команды управления, создаёт конфигурацию окружений и генерирует отсутствующие
секреты на сервере. Запускать от root с Telegram ID владельца. Для
первого запуска прокси на новом сервере используй
`docker compose -f /opt/kotanta-edge/compose.edge.yaml up -d`.

Actions → **Manage environments** → **Run workflow** в ветке `main`.

| Действие | Что происходит |
|---|---|
| `deploy` | Собирает коммит выбранной ветки на момент запуска. Полный SHA в поле `revision` позволяет выбрать конкретный коммит. Если стенд остановлен, сборка ждёт запуска. |
| `up` | Запускает последнюю доставленную сборку выбранного стенда. |
| `down` | Останавливает выбранный стенд. PostgreSQL, медиа, история и тома сохраняются. |

Push в `dev` автоматически доставляет сборку после проверок. Если dev
остановлен, push обновляет подготовленную сборку, а запуск выполняется через
`up`. Выкладка prod выполняется вручную.

В GitHub Actions у каждого стенда отдельные переменные `{DEV,PROD}_DEPLOY_HOST`,
`{DEV,PROD}_DEPLOY_KNOWN_HOSTS` и SSH-секрет `{DEV,PROD}_DEPLOY_SSH_KEY`.
У пользователя `kotanta-deploy` ключ запускает `/usr/local/sbin/kotanta-dev-deploy`,
у `kotanta-prod-deploy` ключ запускает `/usr/local/sbin/kotanta-stack prod`.
В `authorized_keys` назначь ключам forced command и опцию `restrict`.

Для prod нужен отдельный бот. В BotFather установи `https://kotanta.ru`
как Main Mini App и включи Inline Mode через `/setinline`, если нужны
кастомные приглашения. Токен передай напрямую на VPS:

```powershell
[System.Net.NetworkCredential]::new('', (Read-Host 'Вставь токен продового бота' -AsSecureString)).Password | ssh -T -i "$env:USERPROFILE\.ssh\kotanta_deploy" root@31.76.27.145 "/usr/local/sbin/kotanta-set-token prod"
```

Для dev используй аргумент `dev`. Скрипт проверяет токен через `getMe` и
проверяет, что он принадлежит отдельному боту. На остановленном стенде
токен вступает в силу при следующем запуске.

Команда `/grafana` в личном чате доступна владельцу
`SANTA_TELEGRAM_PUBLICATION_OWNER_ID` и открывает `/grafana/` своего окружения.
Веб-панель доступна в режиме Viewer без пароля. Административный пароль
остаётся в серверном `.env`. Чтобы потребовать вход для просмотра, задай
`SANTA_GRAFANA_ANONYMOUS=false` и запусти окружение через `up`.

## Нагрузка

Используй отдельный Compose-проект с пустой PostgreSQL и синтетическим
`SANTA_BOT_SERVICE_TOKEN`. Задай валидный `SANTA_TELEGRAM_BOT_USERNAME`
для выдачи ссылки. Для прогона на 1000 участников временно подними
`SANTA_AUTH_REQUESTS_PER_MINUTE` в стенде, чтобы авторизация тестовых
участников не попала под ограничение. Для этого сценария Telegram worker
запускать не нужно.

```sh
docker compose -p santa-load --env-file "$LOAD_ENV" -f infra/compose.yaml run --build --rm migrate
docker compose -p santa-load --env-file "$LOAD_ENV" -f infra/compose.yaml up --build --wait api
docker compose -p santa-load --env-file "$LOAD_ENV" -f infra/compose.yaml exec -T api \
  python - --users 100 --concurrency 40 --reads 5 < scripts/load_rooms.py
```

Скрипт регистрирует синтетических участников, параллельно добавляет их в одну
комнату, читает её и проверяет итоговый состав. После прогона зафиксируй p95
вступления и чтения, пропускную способность, CPU/RSS и состояние пула БД.
Нагрузку на очередь и фото измеряй отдельно с тестовым адаптером Telegram.

## Резервная копия и восстановление

Команда использует Python 3.13+, Docker Compose и AWS CLI с двумя именованными
профилями. Профиль media работает с бакетом приложения, профиль backup —
с отдельным приватным бакетом вне VPS. Настрой endpoint и регион каждого
профиля через конфигурацию AWS CLI. Держи учётные данные вне репозитория.
Для резервных копий включи шифрование и версионирование бакета. Локальный
временный каталог должен вмещать медиа и сам архив одновременно.

На время сбора копии останови все процессы записи, включая API и worker.
Так дамп БД и объекты медиа будут соответствовать друг другу. Перед запуском
выбери новый ключ для архива. Для запуска по расписанию используй выделенное
окно обслуживания и проверяй код выхода команды.

```sh
python scripts/release_backup.py backup \
  --project "$SOURCE_PROJECT" --env-file "$SOURCE_ENV" \
  --media-bucket "$SOURCE_MEDIA_URI" --media-profile "$SOURCE_MEDIA_PROFILE" \
  --archive "$ARCHIVE_URI" --backup-profile "$BACKUP_PROFILE"
```

Для контрольного восстановления запусти только PostgreSQL в отдельном
Compose-проекте без миграций и создай пустой приватный бакет. Приложение
и worker должны оставаться выключенными на время загрузки архива.

```sh
python scripts/release_backup.py restore \
  --project "$RESTORE_PROJECT" --env-file "$RESTORE_ENV" \
  --media-bucket "$RESTORE_MEDIA_URI" --media-profile "$RESTORE_MEDIA_PROFILE" \
  --archive "$ARCHIVE_URI" --backup-profile "$BACKUP_PROFILE"
```

Перед использованием восстановленного проекта сверь версию Alembic,
количество комнат и медиа, размеры и читаемость сохранённых фото. В изолированной
копии перед запуском worker отключи доступ к настоящему Telegram. При частичном
сбое восстановления используй новый пустой проект и бакет для повтора.
Расписание, сроки хранения и целевые RPO/RTO согласуются перед эксплуатацией.

## Перенос истории V1

`scripts/import_legacy.py` добавляет комнаты из снимка SQLite в «Историю».
Комнаты с сохранённой жеребьёвкой получают статус `completed`, остальные —
`cancelled`. Связь с существующим аккаунтом V2 определяется по Telegram ID.
Текст пожеланий переносится целиком, фото и их идентификаторы исключаются.
Старые даты без года остаются в служебной записи импорта, а `XXX` обозначает
отсутствие известной валюты.

Перед запуском подготовь закрытую копию SQLite без колонок `photo_id` и проверь
восстановление свежего PostgreSQL-дампа в отдельной БД. Запускай скрипт из среды
backend с настроенным `SANTA_DATABASE_URL` и модулем `app` в `PYTHONPATH`.

```sh
python /private/import_legacy.py /private/legacy.sqlite
python /private/import_legacy.py /private/legacy.sqlite --apply
python /private/import_legacy.py /private/legacy.sqlite
```

Первый запуск проверяет реальные ограничения целевой БД и откатывает транзакцию.
С `--apply` изменения сохраняются после сверки ролей, пожеланий и каждой пары.
Последний запуск проверяет записи того же снимка. Сохрани результаты сверки и
удали временные файлы со снимком из среды backend.
