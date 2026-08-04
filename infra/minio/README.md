# MinIO (Layer 4/5 cold Parquet – minimal)

## Local

- S3 API: `http://localhost:19000`
- Console: http://localhost:19001
- Access key / secret: `minioadmin` / `minioadmin` (demo only)
- Bucket: `clickstream` (created by `minio-init`)

## Path contract (Layer 4)

```text
s3://clickstream/raw/dt=YYYY-MM-DD/hour=HH/*.parquet
```

Compression: Snappy via Spark Parquet writer (refine in Layer 5).
