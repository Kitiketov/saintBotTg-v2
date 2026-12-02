<p align="center">
  <strong>🎄 SECRET SANTA</strong>
</p>

# Тайный Санта

[![Platform](https://img.shields.io/badge/platform-Telegram-229ED9)](https://core.telegram.org/bots/webapps) [![Backend](https://img.shields.io/badge/backend-FastAPI-009688)](https://fastapi.tiangolo.com/) [![Language](https://img.shields.io/badge/language-Python-3776AB)](https://www.python.org/) [![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20TypeScript-61DAFB)](https://react.dev/) [![Database](https://img.shields.io/badge/database-PostgreSQL-316192)](https://www.postgresql.org/) [![Storage](https://img.shields.io/badge/storage-S3-569A31)](https://aws.amazon.com/s3/) [![Monitoring](https://img.shields.io/badge/monitoring-Prometheus%20%2B%20Grafana-F46800)](docs/observability.md) ![Status](https://img.shields.io/badge/status-scaffold-yellow)

Тайный Санта — комнаты для обмена подарками, пожелания, случайное распределение и уведомления. Telegram-бот и Mini App работают с единым API; обычный сайт предусмотрен архитектурно, но не входит в текущий релиз.

# Contents
- [About](#about)
- [Проектные материалы](#проектные-материалы)
- [Структура](#структура)
- [Шаги для установки](#шаги-для-установки)
- [Tech Stack](#tech-stack)
- [Monitoring](#monitoring)

# About
- Создание комнат, приглашения и несколько администраторов.
- Вишлисты с общим комментарием, подарками, ссылками и фотографиями.
- Жеребьёвка, открытие конверта, прогресс подготовки подарков и история игр.
- Уведомления и напоминания через Telegram.

# Проектные материалы
- [Макеты Figma](https://www.figma.com/design/QJgtbN3aAuh2WPtjTAb95Y/Untitled?node-id=74-3192)
- [Требования V2](docs/requirements.md) · [Запуск Codex](docs/START.md) · [Порядок разработки](docs/development.md)
- [Архитектура](docs/architecture.md) · [Правила игры](docs/domain.md) · [База данных](docs/database.md)
- [API-контракт (draft)](contracts/openapi.yaml) · [Правила контрактов](contracts/AGENTS.md)
- [Логирование и метрики](docs/observability.md) · [ADR](docs/adr/README.md)
- [Инструкции для агентов](AGENTS.md) · [Backend roadmap](docs/roadmap.md) · [Frontend roadmap](docs/frontend-roadmap.md)

# Структура
| Каталог | Назначение |
| --- | --- |
| `backend/` | FastAPI, доменные модули, ORM, worker |
| `bot/` | Telegram-клиент на aiogram |
| `web/` | Mini App на React |
| `contracts/` | OpenAPI и правила генерации клиентов |
| `infra/` | Docker Compose, Caddy, monitoring |
| `docs/` | Архитектурные решения и правила |
| `scripts/` | Скрипты разработки и миграции |

# Шаги для установки
**Статус: каркас.** API, бот, frontend и Docker Compose ещё не реализованы; команд запуска приложения пока нет.

1. Распакуйте архив в отдельный каталог. При переносе в существующий репозиторий используйте новую ветку и проверьте пересечения файлов.
2. Для нового репозитория выполните `git init`.
3. После добавления файлов удаляйте лишние `.gitkeep`:
   ```bash
   python scripts/clean_gitkeep.py
   ```
   Или `make clean-gitkeep`. Для работы скрипта нужен Git.

# Tech Stack
| Слой | Технологии |
| --- | --- |
| Backend | Python, FastAPI, punq, Pydantic |
| Database | PostgreSQL, SQLAlchemy async, asyncpg, Alembic |
| Bot | aiogram 3, httpx |
| Frontend | React, TypeScript, Vite, TanStack Query |
| Storage | S3-compatible, aiobotocore |
| Background jobs | PostgreSQL, отдельный Python worker |
| Infrastructure | Docker Compose, Caddy; Redis при необходимости FSM |
| Quality | uv, Ruff, mypy, pytest |

# Monitoring
Планируется Prometheus + Grafana. Логи — stdout, без персональных данных и тайных назначений; метрики — HTTP, БД, очередь, Telegram, S3 и агрегированный прогресс игр. [Спецификация](docs/observability.md).
