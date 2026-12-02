# Backend conventions

Стандарт V2: явный DI и Clean Architecture в стиле FKB Banana. Этот файл достаточен для создания базового кода; сверка с внешним репозиторием необязательна.

## Файлы и имена
```text
backend/src/
  run.py
  run_worker.py
  app/
    main.py                 # create_app(), lifespan
    di.py                   # AppContainer, inject
    container_factory.py    # create_container
    api/                    # router, errors, dependencies, schemas
    core/                   # config, exceptions, logging, types, unit_of_work
    infrastructure/
      db/                   # base, engine, session, registry, bootstrap, unit_of_work
      s3/                   # client, bootstrap
      observability/        # instrumentation
    modules/rooms/
      domain/entities/room.py
      domain/services/draw.py
      application/ports/room_repository.py
      application/ports/unit_of_work.py
      application/use_cases/create_room.py
      infrastructure/persistence/models.py
      infrastructure/persistence/mappers.py
      infrastructure/persistence/room_repository.py
      infrastructure/persistence/unit_of_work.py
      presentation/dto/room.py
      presentation/routers/room.py
      bootstrap.py
    workers/                # notification loop, media cleanup
```
- `CreateRoom`, не `CreateRoomUseCase`; `RoomRepository` (ABC), `SqlAlchemyRoomRepository`, `RoomModel`, `Room`, `CreateRoomRequest`, `RoomResponse`.
- `create_room.py` — один сценарий, `room.py` в routers/dto — группа операций ресурса. Порты и доменные сущности не зависят от реализации.
- Rooms включает memberships, invitations и assignments/draw; общие транзакции между модулями используют одну сессию через порты, не вложенные UoW.

## DI — конкретный шаблон
Пример интерфейса (документация, не готовый код):
```python
from collections.abc import Awaitable, Callable
from typing import TypeVar, cast
from fastapi import Request
from punq import Container, Scope

T = TypeVar("T")

class AppContainer(Container):
    def register_singleton(self, service, implementation):
        self.register(service, implementation, scope=Scope.singleton)
        return self

def inject(service: type[T]) -> Callable[[Request], Awaitable[T]]:
    async def dependency(request: Request) -> T:
        container = cast(AppContainer, request.app.state.container)
        return cast(T, container.resolve(service))
    return dependency
```
- При реализации типизируй все методы под mypy; образец показывает принцип, а не полную production-реализацию.
- `create_container(settings)` вызывает `attach_database`, `attach_s3`, затем `attach_auth/users/rooms/wishlists/media/notifications`; API хранит контейнер в `app.state.container`, worker собирает собственный при старте.
- Каждый `bootstrap.py`: `container.register(RoomsUnitOfWork, SqlAlchemyRoomsUnitOfWork)` и явный `USE_CASES`, зарегистрированный циклом `container.register(use_case)`. Не сканируй файлы автоматически.
- Settings, engine, async_sessionmaker, stateless clients — shared; use case/UoW — transient. Никаких AsyncSession в singleton.

## Persistence и транзакция
- `Base` общий, `Mapped`/`mapped_column`, `select`, `update`, `with_for_update`, SQLAlchemy expressions. Domain dataclasses и Pydantic DTO отдельны от ORM.
- `SqlAlchemyUnitOfWork.__aenter__` создаёт AsyncSession и вызывает `_init_repositories(session)`; `__aexit__` откатывает незавершённую транзакцию/закрывает сессию, не делает auto-commit.
- Модульный UoW реализует ABC и создаёт все нужные репозитории на одной сессии. Репозитории могут `flush` и преобразовывать ORM в domain; не делают commit.
- Бизнес-сценарий: `async with self.uow`, проверки существования и прав, доменные изменения, запись данных и jobs, `await self.uow.commit()`. При ошибке исключение выходит из UoW.
- Роутер: `Annotated[CreateRoom, Depends(inject(CreateRoom))]`, verified actor, вызов `execute`, сериализация через DTO. Доменные ошибки обрабатывает `api/errors.py`.
- Миграции регистрируют всю ORM metadata; DB constraints и блокировки дополняют проверки приложения.

## Референс при необходимости
[di.py](https://github.com/Kitiketov/fkb_banana/blob/main/backend/src/app/di.py) · [container_factory.py](https://github.com/Kitiketov/fkb_banana/blob/main/backend/src/app/container_factory.py) · [CreateCourse](https://github.com/Kitiketov/fkb_banana/blob/main/backend/src/app/modules/courses/application/use_cases/create_course.py) · [Courses UoW](https://github.com/Kitiketov/fkb_banana/blob/main/backend/src/app/modules/courses/infrastructure/persistence/unit_of_work.py) · [bootstrap](https://github.com/Kitiketov/fkb_banana/blob/main/backend/src/app/modules/courses/bootstrap.py).
