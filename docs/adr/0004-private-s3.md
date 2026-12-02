# Private object storage

Status: Proposed

Keep images in private S3 and metadata in PostgreSQL. B3 uses an authenticated API proxy so the bucket can remain on a private network. Validate and resize images and clean orphan objects. Telegram file_id may be a cache, not canonical storage.
