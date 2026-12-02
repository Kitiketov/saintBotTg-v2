# API contracts

`openapi.yaml` — согласуемый проект OpenAPI 3.1, а не экспорт работающего backend. До полного покрытия согласованного API сохраняй draft со всеми планируемыми операциями; частичный экспорт сравнивай отдельно. После полного покрытия экспорт FastAPI становится единственным источником истины; спецификация и клиенты обновляются командой генерации и проверяются CI. См. [workflow](../docs/development.md) и [журнал изменений](../docs/contract-changes.md).

План: `openapi-python-client` для `bot/src/bot/api_client/generated/`, `openapi-typescript` для `web/src/shared/api/generated/`. Генераторы и скрипт экспорта ещё не настроены; не создавать фиктивные generated-файлы.

Mini App использует same-origin HttpOnly cookie; внутренний бот обменивает доверенный Telegram ID на короткоживущий пользовательский bearer. `/internal/v1` не публикуется через внешний proxy. Cookie-мутации защищаются проверкой Origin/CSRF. Все endpoints повторно проверяют права.
