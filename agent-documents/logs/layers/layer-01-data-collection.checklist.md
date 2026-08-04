# Layer 1 – Data Collection Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 (implementation complete for Layer 1 scope)

| ID | Mục | Status | Notes |
|---|---|---|---|
| L1-CHK-01 | Tạo `agent-documents/logs/layers/` + file checklist | done | |
| L1-CHK-02 | Tailwind + React Router + layout shell | done | Tailwind v4 + RR v7 |
| L1-CHK-03 | `products.json` + 5 routes | done | `/`, `/products`, `/products/:id`, `/cart`, `/checkout` |
| L1-CHK-04 | Components có `data-track-id` / zone | done | |
| L1-CHK-05 | `lib/session.ts` | done | |
| L1-CHK-06 | `lib/eventSchema.ts` | done | |
| L1-CHK-07 | `lib/dataLayer.ts` | done | |
| L1-CHK-08 | `lib/tracker.ts` batch/sampling/beacon | done | fetch + sendBeacon fail-soft |
| L1-CHK-09 | Core + extended events | done | |
| L1-CHK-10 | Privacy `data-track-mask` | done | Checkout name/address masked |
| L1-CHK-11 | Unit tests SDK | done | 5 tracker/session + 1 App |
| L1-CHK-12 | `loadgen/playwright` shopping session | done | Spec passed locally |
| L1-CHK-13 | Lint/typecheck/test/build xanh | done | |

## Spec §7 functional (mirror)

| Check | Status |
|---|---|
| Website demo ≥ 5 routes | done |
| Components quan trọng có `data-track-id` | done |
| SDK session + page_view + mouse_move + click + add_to_cart | done |
| Batch JSON định kỳ + sendBeacon unload | done |
| Không gửi từng mouse event; batch interval cấu hình được | done |
| `schema_version` + `event_id` | done |
| Không ghi dữ liệu nhạy cảm | done |
| Playwright traffic giả lập | done |
| End-to-end batch accepted by Ingestion API | done | Smoke via Layer 2 `POST /v1/events/batch` + Redpanda |
