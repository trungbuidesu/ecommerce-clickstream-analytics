# Ingestion API (Layer 2)

FastAPI gateway: validate → flatten → produce to Redpanda (`clickstream.raw-events` / `clickstream.invalid-events`).

## Setup

```bash
uv sync
cp .env.example .env
```

Broker local (từ root repo):

```bash
docker compose up -d
```

- Kafka: `localhost:19092`
- Console UI: http://localhost:28080
- Topic smoke (structlog): xem [`infra/redpanda/README.md`](../../infra/redpanda/README.md)

## Run

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Env chính: `REDPANDA_BOOTSTRAP_SERVERS` (mặc định `localhost:19092`), `CORS_ORIGINS`, `KAFKA_ENABLED`, `LOG_LEVEL`.

## Smoke (web SDK → API)

1. `docker compose up -d` (Redpanda + topics).
2. Chạy API trên `:8000`.
3. `apps/web`: `npm run dev` → mở `http://localhost:5173` và duyệt vài trang.
4. Kiểm tra log API có `batch_processed` / `produce_ok` (không dump PII).

Hoặc curl:

```bash
curl -s http://localhost:8000/health
curl -s -X POST http://localhost:8000/v1/events/batch \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{"schema_version":"1.0","batch_id":"b1","client_timestamp":1,"session":{"session_id":"s1","anonymous_user_id":"a1","device_type":"desktop","viewport_width":1280,"viewport_height":720},"page":{"page_url":"http://localhost:5173/","page_type":"home","referrer":""},"events":[{"event_id":"e1","event_type":"page_view","timestamp":1}]}
EOF
```

Pytest dùng mock producer — **không** cần Redpanda.

## Quality

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
