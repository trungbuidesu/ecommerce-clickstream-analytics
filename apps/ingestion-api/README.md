# Ingestion API (Layer 2 scaffold)

Minimal FastAPI app with `GET /health` only. Batch ingestion comes later.

## Setup

```bash
uv sync
```

## Run

```bash
uv run uvicorn app.main:app --reload --port 8000
```

## Quality

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
