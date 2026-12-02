# API contracts

`openapi.yaml` — согласуемый проект OpenAPI 3.1, а не экспорт работающего backend. До полного покрытия согласованного API сохраняй draft со всеми планируемыми операциями; частичный экспорт сравнивай отдельно. После полного покрытия экспорт FastAPI становится единственным источником истины; спецификация и клиенты обновляются командой генерации и проверяются CI. См. [workflow](../docs/development.md) и [журнал изменений](../docs/contract-changes.md).

Python-клиент бота генерируется из этой спецификации. Из корня проекта:

```sh
uv tool run --from openapi-python-client==0.28.0 --with ruff==0.17.6 openapi-python-client generate --path contracts/openapi.yaml --config contracts/python-client.yaml --meta none --output-path bot/src/bot/api_client/generated --overwrite
```

Конфигурация генератора обрабатывает JPEG как бинарное тело ответа. Версия
0.28.0 генерирует клиент на `httpx`. Генерацию TypeScript ведёт поток frontend,
а переход к экспорту FastAPI как источнику истины запланирован на B6.

Mini App использует same-origin HttpOnly cookie; внутренний бот обменивает доверенный Telegram ID на короткоживущий пользовательский bearer. `/internal/v1` не публикуется через внешний proxy. Cookie-мутации защищаются проверкой Origin/CSRF. Все endpoints повторно проверяют права.
