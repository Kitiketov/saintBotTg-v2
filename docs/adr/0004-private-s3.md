# Private object storage

Status: Proposed

Keep images in private S3, metadata in PostgreSQL. Authorize reads and issue short-lived signed URLs; validate and resize images, clean orphan objects. Telegram file_id may be a cache, not canonical storage.
