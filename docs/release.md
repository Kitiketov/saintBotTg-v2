# Проверки перед релизом

## Dev-стенд

Ветка `dev` после успешных проверок выкладывает Mini App, API и worker на
`https://dev.kotanta.ru`. Для доставки сборки GitHub Actions использует
репозиторные переменные `DEV_DEPLOY_HOST`, `DEV_DEPLOY_KNOWN_HOSTS` и секрет
`DEV_DEPLOY_SSH_KEY`. SSH-ключ запускает только
`/usr/local/sbin/kotanta-dev-deploy`. На сервере этот файл устанавливается
администратором из `scripts/deploy_dev.sh` с правами `755`.
Приложение берёт настройки из `/opt/kotanta-dev/.env`. PostgreSQL, файлы
и сертификаты сохраняются в Docker volumes проекта `kotanta-dev`.

Для входа из Telegram добавь токен отдельного тестового бота в
`SANTA_TELEGRAM_BOT_TOKEN` на VPS. Для публикаций задай один Telegram ID в
`SANTA_TELEGRAM_PUBLICATION_OWNER_ID`. В BotFather у тестового бота установи
`https://dev.kotanta.ru` как Main Mini App. Для проверки `/invite` включи
Inline Mode командой `/setinline`. Чтобы применить новый токен на текущей
версии стенда, передай его через SSH без вывода команды в журнал:

```powershell
[System.Net.NetworkCredential]::new('', (Read-Host 'Вставь токен тестового бота' -AsSecureString)).Password | ssh -T -i "$env:USERPROFILE\.ssh\kotanta_deploy" root@31.76.27.145 "runuser -u kotanta-deploy -- /usr/local/sbin/kotanta-dev-set-token"
```

На VPS `/usr/local/sbin/kotanta-dev-set-token` устанавливается администратором
из `scripts/set_dev_token.sh` с правами `755`. Скрипт проверяет токен через
`getMe`, обновляет серверный `.env` и применяет конфигурацию API, worker и бота.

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
