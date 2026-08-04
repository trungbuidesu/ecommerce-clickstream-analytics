# E2E Verify Checklist (L1→L6)

**Status legend:** `pending` | `pass` | `fail` | `blocked`

**Updated:** 2026-08-04 — full E2E pass with visible data.

| ID | Mục | Status | Notes |
|---|---|---|---|
| E2E-01 | Compose + Spark + fomo + Grafana up | pass | web `:5173`, ingestion `:8000`, fomo `:18000`, grafana `:13000` |
| E2E-02 | Produce mouse `product_detail` (now ms) | pass | 3× batch accepted (3 events each) + keep-alive |
| E2E-03 | Spark sink logs ok | pass | `sink_redis_ok`, `sink_influx_ok`, `sink_minio_raw/agg_ok` |
| E2E-04 | Redis `page:product_detail:active_users` | pass | value `1`–`2` (TTL ~120s) |
| E2E-05 | smoke_read hot_hit | pass | exit 0; influx row_count≥8; minio raw+agg |
| E2E-06 | FOMO API `active_users>0` | pass | `{"active_users":1,"page_type":"product_detail"}` |
| E2E-07 | Browser badge có số | pass | UI: `1 người đang xem sản phẩm này` |
| E2E-08 | Grafana panels có data | pass | Stat/chart/table `product_detail` bins (not No data) |
| E2E-09 | MinIO parquet read exit 0 | pass | `batch/read_minio_parquet.py` samples rows>0 |

## Evidence summary

- Redpanda smoke: consumed 3 messages from `clickstream.raw-events`
- FOMO: Redis → `:18000` → Vite `/api/fomo` → Product Detail badge
- Grafana: http://localhost:13000/d/clickstream-heatmap — Last 15m shows counts for `product_detail`
