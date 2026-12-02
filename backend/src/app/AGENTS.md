# Application

- `domain` — dataclasses, enums, policies; `application` — use cases и порты ABC; оба независимы от FastAPI, ORM, Pydantic DTO и Telegram SDK.
- `infrastructure` реализует порты; `presentation` содержит routers/DTO; репозитории возвращают domain entities через `mappers.py`.
- DI: `di.py` содержит AppContainer(punq) и inject(); `container_factory.py` собирает явные `attach_<module>` из `bootstrap.py`.
- Use cases/UoW transient; engine, session factory и stateless clients shared; AsyncSession создаётся на входе в UoW.
- Один use case — одна транзакция, общая AsyncSession; явный commit, rollback при ошибке; репозитории не commit.
- Роутеры используют `Depends(inject(...))`; actor из проверенной сессии, не из JSON; ошибки переводятся централизованно.
- Проверяй права в use case/domain; capabilities вычисляй теми же policies; не возвращай чужие назначения.
- Состав, роли и draw сериализуй блокировкой комнаты; notification jobs записывай атомарно с изменением состояния.
- Не выполняй Telegram/S3 I/O в DB-транзакции; внешние эффекты через worker или явную компенсацию.
- Именование, UoW и DI: [backend conventions](../../../docs/backend-conventions.md).
