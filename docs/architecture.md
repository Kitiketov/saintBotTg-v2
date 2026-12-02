# Architecture

**Цель:** 10 000 зарегистрированных пользователей; пиковая конкуррентность определяется нагрузочными тестами.

```mermaid
flowchart TD
  TG[Telegram chat] --> Bot[aiogram bot]
  MA[Telegram Mini App] --> API[FastAPI]
  Bot -->|Internal auth + REST| API
  Future[Future web] -.-> API
  API --> PG[(PostgreSQL)]
  API --> S3[(Private S3)]
  PG --> Worker[Notification worker]
  Worker --> Telegram[Telegram Bot API]
  Bot -.-> Redis[(Redis FSM, optional)]
```

- `backend`: domain/application/infrastructure/presentation, explicit DI, UoW. Auth, users, rooms (membership, invitations, draw), wishlists, media, notifications.
- `bot`: HTTP client, handlers, presenters, keyboards, FSM; не содержит бизнес-логики.
- `web`: React FSD, API client, platform adapter, Figma UX. Сайт вне scope; Telegram SDK изолирован.
- `worker`: отдельный процесс из backend image. PostgreSQL jobs, lease, retry и общий Telegram rate limit (если несколько процессов — общий механизм лимита).
- API и worker не выполняют сетевые операции внутри DB-транзакции. Статусы комнаты читаются REST; SSE и брокер — только по измеренной необходимости.
- API — источник capabilities; проверка полномочий в каждом use case обязательна.

```mermaid
flowchart LR
  P[Router / DTO] --> A[Use case / Ports]
  A --> D[Domain]
  I[ORM / External adapters] --> A
  I --> D
  C[DI composition root] --> I
  C --> A
```

## Module convention
`domain/entities`, `application/ports`, `application/use_cases`, `infrastructure/persistence`, `presentation/dto`, `presentation/routers`, `bootstrap.py`. Создавай только используемые слои и файлы.

## Deployment
Compose: api, worker, bot, frontend, PostgreSQL, Caddy; S3 external/local, Redis optional. Prometheus/Grafana planned. Один VPS — стартовый вариант, не HA; тестировать нагрузку и восстановление.
