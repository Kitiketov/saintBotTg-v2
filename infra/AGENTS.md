# Infrastructure

- Docker Compose + Caddy; API и worker используют один backend image, разные команды запуска.
- Наружу только HTTPS; PostgreSQL, Redis, worker и внутренний API — private network.
- Secrets через окружение/secret store; `.env` не коммить. Сохраняй `.env.example` без секретов при реализации конфигурации.
- Health/readiness, backups PostgreSQL и S3, проверка восстановления; мониторинг по docs/observability.md.
- Не добавляй брокеры, k8s и отдельные базы без принятого ADR.
