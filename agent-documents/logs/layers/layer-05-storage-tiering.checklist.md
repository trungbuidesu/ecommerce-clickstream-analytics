# Layer 5 – Storage Tiering Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 — L5 verify E2E pass (`smoke_read.py` exit 0).

| ID | Mục | Status | Notes |
|---|---|---|---|
| L5-CHK-01 | Checklist file | done | this file |
| L5-CHK-02 | Docs contract Redis/Influx/MinIO | done | `infra/{redis,influxdb,minio,storage}/README.md` |
| L5-CHK-03 | Redis TTL 120s chốt + compose/env | done | compose comment + `REDIS_TTL_SEC=120` |
| L5-CHK-04 | Influx retention 7d documented | done | `DOCKER_INFLUXDB_INIT_RETENTION=7d` + README |
| L5-CHK-05 | MinIO init prefixes raw/ + agg/ | done | `raw/.keep` + `agg/.keep` via minio-init |
| L5-CHK-06 | Spark ghi raw/ + agg/ Parquet | done | `sink_minio_raw_ok` + `sink_minio_agg_ok` |
| L5-CHK-07 | Smoke read script + logging | done | `infra/storage/smoke_read.py` |
| L5-CHK-08 | Verify E2E smoke đọc hot path | done | Redis+Influx+MinIO hit; exit 0 |
| L5-CHK-09 | Ghi chú readiness cho L6 | done | see below |

## L6 readiness (FOMO / Grafana)

Consumers Layer 6 đọc **cùng contract** — không đổi key/measurement/path:

| Consumer | Store | Cách đọc |
|---|---|---|
| FOMO UI / `fomo-api` | Redis `:16379` | `GET page:{page_type}:active_users` (TTL 120s) |
| Grafana heatmap | Influx `:8087` | Flux `heatmap_bins` tags `page_type,bin_x,bin_y` field `count` |
| Notebooks / ML | MinIO `:19000` | `s3://clickstream/raw/…` + `agg/…` Parquet |

Smoke đã chứng minh read path hot; L6 chỉ cần wire UI/API — **không** ship FOMO/Grafana trong L5.
