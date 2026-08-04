# Spark Jobs (Layer 4) – mouse tracking / clickstream

PySpark Structured Streaming: Redpanda → filter/mask → window+bin heatmap → Redis / InfluxDB / MinIO.

**Recommended on Windows:** run the job via Docker Compose (`spark-clickstream` service) — image includes Java + Spark. Compose sets `mem_limit: 6g`, `cpus: 3.0`, and `SPARK_DRIVER_MEMORY=2g`.

## Setup sinks + broker

```bash
docker compose up -d
```

## Run streaming job (Docker)

```bash
docker compose up -d --build spark-clickstream
docker compose logs -f spark-clickstream
```

In-compose env uses `redpanda:9092`, `redis:6379`, `influxdb:8086`, `minio:9000`.  
Demo defaults also live in tracked [`.env.docker`](./.env.docker) (copied into the image).

## Local run (optional)

Needs **JDK 17+** and `pyspark`:

```bash
uv sync
uv add pyspark
cp .env.example .env
uv run python -m streaming.job_clickstream
```

## Layout

```text
streaming/   # realtime job
batch/       # ad-hoc / backfill (stub)
Dockerfile   # spark-py image + app
```

## Logging

Mỗi micro-batch: `batch_id`, row counts, sink OK/fail, duration — **không** dump PII / raw coordinates.
