# MinIO (Layer 5 – Cold Path Parquet)

## Local

| | |
|---|---|
| S3 API | `http://localhost:19000` |
| Console | http://localhost:19001 |
| Access / secret | `minioadmin` / `minioadmin` (demo only) |
| Bucket | `clickstream` |

## Object prefix contract (chốt)

```text
s3://clickstream/raw/dt=YYYY-MM-DD/hour=HH/*.parquet   # filtered events
s3://clickstream/agg/dt=YYYY-MM-DD/hour=HH/*.parquet   # window heatmap aggregates
```

Compression: Snappy (Spark Parquet writer).

`minio-init` ensures bucket + marker objects under `raw/` and `agg/`.

Writer: Spark Layer 4.  
Reader (Layer 6): notebooks / batch ML reading Parquet.
