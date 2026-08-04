# Local Redpanda bootstrap

Topics created by `docker compose` service `redpanda-init`:

- `clickstream.raw-events`
- `clickstream.invalid-events`

API bootstrap: `REDPANDA_BOOTSTRAP_SERVERS=localhost:19092` (host maps to Redpanda external listener `19092`, tránh xung đột Kafka khác trên `9092`).
