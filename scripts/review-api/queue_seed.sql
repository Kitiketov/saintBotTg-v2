BEGIN;
DO $$
BEGIN
    IF current_database() <> 'santa_benchmark'
        OR NOT EXISTS (SELECT 1 FROM users WHERE id = md5('user:1')::uuid)
        OR EXISTS (SELECT 1 FROM notification_jobs) THEN
        RAISE EXCEPTION 'Use the dedicated benchmark fixture with an empty queue';
    END IF;
END
$$;

INSERT INTO telegram_publications (
    id, owner_id, kind, revision, content, expires_at, confirmed_at, total, remaining, failed
)
VALUES (
    md5('broadcast')::uuid, md5('user:1')::uuid, 'broadcast', 1,
    jsonb_build_object('text', 'Synthetic publication'), now()+interval '1 day',
    now()-interval '2 minutes', 10000, 10000, 0
);

INSERT INTO notification_jobs (
    id, user_id, publication_id, event, status, attempts, deduplication_key,
    created_at, next_attempt_at
)
SELECT md5('broadcast-job:'||n)::uuid, md5('user:'||n)::uuid, md5('broadcast')::uuid,
       'broadcast', 'pending', 0, 'review-broadcast:'||n,
       now()-interval '2 minutes', now()-interval '2 minutes'
FROM generate_series(1,10000) AS n;

INSERT INTO notification_jobs (
    id, user_id, room_id, event, status, attempts, deduplication_key,
    created_at, next_attempt_at
)
VALUES (
    md5('draw-job')::uuid, md5('user:1')::uuid, md5('room:200')::uuid,
    'draw_started', 'pending', 0, 'review-draw', now()-interval '1 minute', now()-interval '1 minute'
);
COMMIT;
ANALYZE notification_jobs;
