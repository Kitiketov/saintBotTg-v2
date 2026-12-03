# Database

PostgreSQL, SQLAlchemy async ORM, Alembic. UUID для доменных идентификаторов, TIMESTAMPTZ для событий, DATE для даты обмена, NUMERIC для денег.

| Table | Core fields |
| --- | --- |
| users | id, display_name, created_at, updated_at |
| user_identities | id, user_id, provider, provider_subject, profile_data |
| sessions | id, user_id, kind (cookie/bearer), token_hash, expires_at, revoked_at |
| creation_requests | actor_id, scope, key, fingerprint, resource_id |
| rooms | id, created_by, name, status, budget_min, budget_max, currency, exchange_date, exchange_type, created_at, started_at, completed_at |
| room_memberships | id, room_id, user_id, role, participates, status, joined_at, left_at |
| room_invitations | id, room_id, code, created_at, revoked_at, expires_at |
| assignments | id, room_id, giver_membership_id, recipient_membership_id, revealed_at, gift_ready_at |
| wishlists | id, membership_id, comment, updated_at |
| wishlist_items | id, wishlist_id, title, comment, url, position |
| media_files | id, owner_id, storage_key, mime_type, size_bytes, status, created_at, cleanup_at, cleanup_attempts |
| wishlist_item_media | item_id, media_id, position |
| notification_jobs | id, user_id, room_id, event, status, attempts, created_at, next_attempt_at, locked_until, lease_token, deduplication_key, last_error, sent_at |
| telegram_channels | user_id, chat_id, reachable, next_send_at, updated_at |
| telegram_dispatch | id, next_send_at |
| room_audit_log | id, room_id, actor_id, action, created_at, safe_metadata |

```mermaid
erDiagram
 USERS ||--o{ USER_IDENTITIES : has
 USERS ||--o{ ROOM_MEMBERSHIPS : joins
 ROOMS ||--o{ ROOM_MEMBERSHIPS : contains
 ROOMS ||--o{ ROOM_INVITATIONS : issues
 ROOMS ||--o{ ASSIGNMENTS : draws
 ROOM_MEMBERSHIPS ||--o| WISHLISTS : owns
 ROOM_MEMBERSHIPS ||--o| ASSIGNMENTS : gives
 ROOM_MEMBERSHIPS ||--o| ASSIGNMENTS : receives
 WISHLISTS ||--o{ WISHLIST_ITEMS : contains
 WISHLIST_ITEMS ||--o{ WISHLIST_ITEM_MEDIA : attaches
 MEDIA_FILES ||--o{ WISHLIST_ITEM_MEDIA : references
```

- UNIQUE user_identities(provider, provider_subject), memberships(room_id,user_id), wishlists(membership_id), assignments(room_id,giver), assignments(room_id,recipient), notification_jobs(deduplication_key). Composite FKs enforce assignment room consistency; CHECK giver != recipient and budget bounds.
- Index memberships(user_id,status), memberships(room_id,status), queue(status,next_attempt_at), queue(locked_until). Invitation codes are globally unique, with at most one unrevoked invitation per room.
- S3 private: the authenticated proxy verifies ownership or a revealed assignment before reading a photo. The cleanup worker holds a PostgreSQL row lock when claiming orphan media and retries object deletion outside the transaction.
- Legacy SQLite migration is optional until data retention is confirmed: preserve existing assignments, map identities and per-room tables; don't invent missing year/currency. Verify counts, conflicts and backup before cutover.
- A keyed creation reserves `(actor_id, scope, key)` in the same transaction as the resource and its side effects. Keep the reservation after resource deletion to prevent a delayed retry from recreating it. Account deletion cascades to its reservations. Rows store a request digest and resource ID.

## Connection pools

API and worker use separate pools. Compose sets the API pool size and overflow with
`SANTA_DB_POOL_SIZE` and `SANTA_DB_MAX_OVERFLOW`. The worker uses the corresponding
`SANTA_WORKER_DB_*` settings. Each defaults to 5 pooled and 10 overflow connections.
Budget those limits per replica and reserve connections for migrations and operations.
The shared checkout, connect and command timeouts default to 30, 10 and 30 seconds.
