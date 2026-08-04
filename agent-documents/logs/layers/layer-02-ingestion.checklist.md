# Layer 2 – Ingestion Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 (Layer 2 implementation complete)

| ID | Mục | Status | Notes |
|---|---|---|---|
| L2-CHK-01 | Tạo checklist file | done | |
| L2-CHK-02 | Cấu trúc `app/{api,validation,enrichment,producer}` + config/logging | done | |
| L2-CHK-03 | Pydantic models khớp contract Layer 1 | done | |
| L2-CHK-04 | `POST /v1/events/batch` validate + reject schema | done | |
| L2-CHK-05 | Flatten + `ingest_timestamp` | done | |
| L2-CHK-06 | structlog middleware/helper | done | JSON logs, no PII dump |
| L2-CHK-07 | docker-compose Redpanda + 2 topics | done | Host `19092` (tránh clash 9092) |
| L2-CHK-08 | aiokafka produce raw / invalid (key=`session_id`) | done | |
| L2-CHK-09 | CORS + settings env + `.env.example` | done | |
| L2-CHK-10 | pytest: health, accept, reject, flatten (mock producer) | done | 10 passed |
| L2-CHK-11 | E2E smoke: web SDK → API khi Redpanda up | done | POST batch + consume raw OK |
| L2-CHK-12 | Cập nhật L1 checklist E2E | done | |
| L2-CHK-13 | Quality gate: ruff check + format --check + pytest | done | |
| L2-CHK-14 | Typing + docstring tiếng Việt | done | |
