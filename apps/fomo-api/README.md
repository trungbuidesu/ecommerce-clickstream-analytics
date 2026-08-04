# FOMO API (Layer 6)

FastAPI service that reads Redis hot-path keys for the shop FOMO badge.

## Contract

```text
GET /health
GET /v1/fomo/active-users?page_type=product_detail
  → {"page_type","active_users","source":"redis"}
```

Redis key (Layer 5): `page:{page_type}:active_users` (TTL 120s).

Graceful: Redis miss/error → `active_users=0` (HTTP 200). Structured logs only (no PII).

## Local

```bash
cd apps/fomo-api
cp .env.example .env
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 18000 --reload
```

Host Redis: `localhost:16379`. Compose service maps **`18000:8000`**.

## Tests

```bash
uv run pytest -q
```
