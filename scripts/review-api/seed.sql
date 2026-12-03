BEGIN;
DO $$
BEGIN
    IF current_database() <> 'santa_benchmark' OR EXISTS (SELECT 1 FROM users) THEN
        RAISE EXCEPTION 'Use a fresh dedicated santa_benchmark database';
    END IF;
END
$$;
INSERT INTO users (id, display_name, created_at, updated_at)
SELECT md5('user:'||n)::uuid, 'Fixture '||n, now(), now()
FROM generate_series(1,10000) AS n;
INSERT INTO user_identities (id, user_id, provider, provider_subject, profile_data)
SELECT md5('identity:'||n)::uuid, md5('user:'||n)::uuid, 'telegram',
       (4000000000000+n)::text, jsonb_build_object('username','fixture_'||n)
FROM generate_series(1,10000) AS n;
INSERT INTO sessions (id, user_id, kind, token_hash, expires_at)
SELECT md5('session:'||n)::uuid, md5('user:'||n)::uuid, 'bearer',
       encode(sha256(convert_to('test:'||lpad(n::text,38,'0'),'UTF8')),'hex'),
       now()+interval '1 day'
FROM generate_series(1,10000) AS n;
INSERT INTO rooms (id, created_by, name, status, currency, exchange_type, created_at)
SELECT md5('room:'||n)::uuid, md5('user:'||case when n=200 then 1 else n%100+1 end)::uuid,
       'Room '||n, case when n>=100 and n<200 then 'completed' else 'registration' end,
       'RUB','secret',now()
FROM generate_series(0,200) AS n;
INSERT INTO room_memberships (id, room_id, user_id, role, participates, status, joined_at)
SELECT md5('member:'||n||':'||r)::uuid, md5('room:'||r)::uuid, md5('user:'||n)::uuid,
       case when n=r%100+1 then 'admin' else 'member' end, true, 'active', now()
FROM generate_series(1,10000) AS n
CROSS JOIN LATERAL (VALUES ((n-1)%100), ((n-1)%100+100), (200)) AS room_group(r)
WHERE r<>200 or n<=1000;
INSERT INTO wishlists (id,membership_id,comment,updated_at)
SELECT md5('wishlist:'||n)::uuid,md5('member:'||n||':'||(n-1)%100)::uuid,
       'Synthetic wishes',now()
FROM generate_series(1,10000) AS n;
INSERT INTO wishlist_items (id, wishlist_id, title, position)
SELECT md5('card:'||n||':'||pos)::uuid,md5('wishlist:'||n)::uuid,'Synthetic gift',pos
FROM generate_series(1,10000) AS n CROSS JOIN generate_series(1,3) AS pos;
COMMIT;
ANALYZE;
