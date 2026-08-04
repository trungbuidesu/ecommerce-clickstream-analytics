# Layer 3 – Message Broker Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 (Layer 3 implementation complete)

| ID | Mục | Status | Notes |
|---|---|---|---|
| L3-CHK-01 | Tạo checklist file | done | |
| L3-CHK-02 | Nâng topic config: partitions=6, retention.ms ~48h, RF=1 | done | retention.ms=172800000 |
| L3-CHK-03 | Cập nhật `create-topics.sh` (idempotent create/alter) | done | |
| L3-CHK-04 | Redpanda Console trong compose + README truy cập | done | http://localhost:28080 |
| L3-CHK-05 | Document partition key = `session_id` | done | infra/redpanda/README.md |
| L3-CHK-06 | Smoke script consume + structlog | done | smoke_consume.py |
| L3-CHK-07 | Verify: L2 produce → consume thấy message | done | accepted + smoke session_id=sess-l3 |
| L3-CHK-08 | Typing + docstring tiếng Việt cho script | done | |
| L3-CHK-09 | Quality: script chạy được; compose up healthy | done | |

## Spec §7 functional (mirror)

| Check | Status |
|---|---|
| Redpanda chạy qua Docker Compose | done |
| Topic raw + invalid tồn tại | done (6 partitions each) |
| L2 produce + consume thử | done |
| Partition key `session_id` | done |
| Retention phù hợp demo | done (48h) |
