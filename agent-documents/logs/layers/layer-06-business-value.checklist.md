# Layer 6 – Business Value Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 — L6 verify pass (fomo-api, Grafana, MinIO Parquet read).

| ID | Mục | Status | Notes |
|---|---|---|---|
| L6-CHK-01 | Checklist file | done | this file |
| L6-CHK-02 | Scaffold fomo-api + health + Redis GET + structlog | done | `apps/fomo-api`; pytest 4 passed |
| L6-CHK-03 | Compose service fomo-api + CORS/proxy | done | host `:18000`; Vite proxy `/api/fomo` |
| L6-CHK-04 | Wire FomoBadge poll + graceful degrade | done | poll 3s; fetch fail silent |
| L6-CHK-05 | Grafana compose + Influx datasource | done | `:13000`; Flux provisioned |
| L6-CHK-06 | Dashboard heatmap Flux | done | uid `clickstream-heatmap` HTTP 200 |
| L6-CHK-07 | ML Parquet read script + logging | done | `batch/read_minio_parquet.py` exit 0 |
| L6-CHK-08 | Verify E2E | done | Redis→FOMO `active_users=5`; Grafana ok; MinIO read ok |
| L6-CHK-09 | Docs README fomo-api / grafana / batch | done | |

## Verify notes

- `GET http://localhost:18000/v1/fomo/active-users?page_type=product_detail` → hit Redis key `page:product_detail:active_users`
- Grafana http://localhost:13000 (`admin`/`admin`) — dashboard Clickstream Heatmap Bins
- `uv run python batch/read_minio_parquet.py` — raw + agg samples
