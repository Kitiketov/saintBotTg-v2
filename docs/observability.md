# Observability

- Unexpected HTTP errors include the exception class, route template, request ID and up to eight application code locations. Exception messages, arguments, source lines and local variables are omitted.

## Logging
- Python stdlib logging, INFO by default, stdout; one configuration per process. Use request_id/correlation_id and event names; DEBUG only locally.
- Log startup/shutdown, unexpected exceptions once, failed/retried jobs, draw completion, role changes and media failures. Audit actions in DB separately.
- Never log tokens, initData, raw Telegram updates, cookies, wishlist content, recipient identities, signed URLs or secrets. Avoid user/room identifiers unless strictly needed and approved; use bounded retention.
- Propagate X-Request-ID from trusted/generated request context between bot/API and jobs; sanitize incoming values. Return safe error codes, not stack traces.

## Metrics
Prometheus scrape per process; Grafana dashboard. `Counter` names end in `_total`; histogram time in seconds. Use bounded labels only, never UUID, Telegram ID, URL or raw exception text.

| Metric | Type | Labels |
| --- | --- | --- |
| santa_http_requests_total | counter | method, route_template, status_class |
| santa_http_request_duration_seconds | histogram | method, route_template |
| santa_db_query_duration_seconds | histogram | operation |
| santa_db_pool_checked_out | gauge | service |
| santa_notification_jobs | gauge | status |
| santa_notification_oldest_pending_age_seconds | gauge | none |
| santa_notification_attempts_total | counter | channel, outcome |
| santa_telegram_requests_total | counter | method, outcome |
| santa_telegram_retry_after_total | counter | none |
| santa_media_operations_total | counter | operation, outcome |
| santa_media_operation_duration_seconds | histogram | operation |
| santa_draws_total | counter | outcome |
| santa_draw_duration_seconds | histogram | none |
| santa_rooms | gauge | status |
| santa_active_participants | gauge | none |
| santa_wishlists_filled | gauge | none |
| santa_gifts_ready | gauge | none |

DB-wide gauges must be collected by one exporter or otherwise deduplicated across replicas. Use standard process CPU/RSS and scrape `up`; expose `/metrics`, `/health/live`, `/health/ready` on appropriate private routes.

Start the optional monitoring stack with the existing Compose environment:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml -f infra/compose.monitoring.yaml up -d prometheus grafana
```

Set `SANTA_GRAFANA_ADMIN_PASSWORD` through the environment or the secret store.
Grafana listens on loopback on port 3000 by default. Set `SANTA_GRAFANA_PORT` when needed.
The hosted environments expose each Grafana under `/grafana/` over HTTPS in Viewer mode.
Prometheus and both metrics endpoints stay on the private network.
Start the optional worker with its existing
deployment profile to populate worker panels. The dashboard aggregates duplicated
database-wide values with `max`. Activity counts cover participating memberships
in open rooms. Alerts evaluate in Prometheus. Configure delivery after choosing
the production notification destination.

## Initial alerts (tune with load tests)
- API 5xx > 2% for 5 min with meaningful traffic; p95 > 1 s for 5 min.
- Oldest pending notification > 10 min; sustained Telegram 429 or failed jobs.
- DB pool saturation, disk > 80%, failed health/scrape, backup failure.
- Do not use personal labels or expose assignment details on dashboards.
