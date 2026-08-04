# Layer 4 – Stream Processing Checklist

**Status legend:** `pending` | `in_progress` | `done` | `blocked`

**Updated:** 2026-08-04 (Layer 4 implementation complete)

| ID | Mục | Status | Notes |
|---|---|---|---|
| L4-CHK-01 | Checklist file | done | |
| L4-CHK-02 | Scaffold `apps/spark-jobs` + README + deps | done | Docker `apache/spark:3.5.5-java17-python3` |
| L4-CHK-03 | Compose: Redis + InfluxDB + MinIO (minimal) | done | ports 16379 / 8087 / 19000 |
| L4-CHK-04 | Kafka read + parse JSON | done | |
| L4-CHK-05 | Filter/mask cơ bản | done | sensitive `track_zone` |
| L4-CHK-06 | Window ~5s + bin 10×10 | done | |
| L4-CHK-07 | Route Redis + Influx + MinIO Parquet | done | smoke verified |
| L4-CHK-08 | Checkpoint location | done | `/tmp/spark-checkpoints` volume |
| L4-CHK-09 | App logging mỗi batch (no PII) | done | |
| L4-CHK-10 | Smoke: L2 → Spark → 3 sinks | done | redis key + influx bins + minio parquet |

## Spec §7 functional (mirror)

| Check | Status |
|---|---|
| Job đọc `clickstream.raw-events` | done |
| Windowing + binning mật độ chuột | done |
| Filtering/masking cơ bản | done |
| Routing Redis / Influx / MinIO | done |
| Checkpoint demo | done |
