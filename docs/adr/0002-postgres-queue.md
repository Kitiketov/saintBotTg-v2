# PostgreSQL queue

Status: Proposed

Use durable notification_jobs written in the same transaction as the domain change. Claim via SKIP LOCKED + expiring lease + fencing token; send outside transaction and retry with rate limits. No Kafka/RabbitMQ initially; reconsider for multiple event consumers or measured DB queue contention.
