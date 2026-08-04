# Storage tiering (Layer 5)

Hot / Cold stores for clickstream mouse-tracking demo. Aggregation stays in Spark (Layer 4); this layer owns **contracts, retention, and read smoke**.

## Map

| Path | Store | Contract | L6 consumer |
|---|---|---|---|
| Hot | Redis `:16379` | `page:{page_type}:active_users` TTL **120s** | FOMO UI / API |
| Hot | InfluxDB `:8087` | `heatmap_bins` retention **7d** | Grafana heatmap |
| Cold | MinIO `:19000` | `raw/` + `agg/` Parquet | ML / notebooks |

Chi tiết: [`redis/`](../redis/README.md), [`influxdb/`](../influxdb/README.md), [`minio/`](../minio/README.md).

## Smoke read (logging bắt buộc)

Từ repo root, tái dùng deps `apps/spark-jobs`:

```bash
cd apps/spark-jobs
uv run python ../../infra/storage/smoke_read.py
```

Logs: store, hit/miss, counts, latency — không dump PII.

## Layer 6 readiness

FOMO / Grafana / notebooks đọc **cùng** contracts trên (không đổi key/measurement/prefix). L5 chỉ harden storage + smoke read — không ship FOMO UI hay Grafana.
