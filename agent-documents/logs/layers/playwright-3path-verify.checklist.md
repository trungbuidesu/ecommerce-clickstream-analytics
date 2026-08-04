# Playwright 3-path verify checklist

**Updated:** 2026-08-04 — pass after Playwright ×2 shopping sessions.

| ID | Mục | Status | Notes |
|---|---|---|---|
| PW-01 | Playwright pass (×2) | pass | `2 passed (7.9s)` |
| PW-02 | Spark sinks ok | pass | `08:38` UTC: redis/influx/minio raw+agg |
| PW-03 | Browser FOMO badge có số | pass | Copy theo `page_type` (vd. `… các trang product detail`); API `product_detail` |
| PW-04 | Browser Grafana có data | pass | Events=9; bins `product_detail` + `home` |
| PW-05 | Browser MinIO raw/agg parquet | pass | `…/hour=08/*.snappy.parquet` both prefixes |

## Evidence

- FOMO API: `active_users=2` for `product_detail`
- Grafana: http://localhost:13000/d/clickstream-heatmap/heatmap
- MinIO: http://localhost:19001/browser/clickstream — `raw/` + `agg/` under `dt=2026-08-04/hour=08`
