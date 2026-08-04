# Batch / ad-hoc jobs

Realtime mouse-tracking lives in `streaming/`. Layer 6 cold-path PoC:

```bash
cd apps/spark-jobs
uv sync
uv add --dev pyarrow   # if not already installed
uv run python batch/read_minio_parquet.py
```

Reads MinIO `raw/` + `agg/` Parquet (schema + row counts). Logging mandatory; no training / no PII dumps.
