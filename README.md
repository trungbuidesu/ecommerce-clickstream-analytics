# E-commerce Clickstream Analytics

Pipeline demo thu thập hành vi người dùng (chuột, click, `add_to_cart`, …), stream qua Redpanda + Spark, rồi định tuyến **Hot Path** (Redis / InfluxDB) và **Cold Path** (MinIO Parquet) để phục vụ FOMO UI, Grafana heatmap, và đọc batch AI/ML.

Container CPU/RAM: **cAdvisor → Prometheus → Grafana** (dashboard Containers) — tách khỏi clickstream Influx.

## Kiến trúc

```mermaid
graph TD
    subgraph L1[Layer1_DataCollection]
        Web[E-commerce_Website_DataLayer_SDK]
        Bot[Playwright_or_k6]
        Bot -.->|simulate_traffic| Web
    end

    subgraph L2[Layer2_Ingestion]
        API[Ingestion_API_FastAPI]
    end

    subgraph L3[Layer3_Broker]
        RP[(Redpanda)]
    end

    subgraph L4[Layer4_Processing]
        Spark[Spark_Structured_Streaming]
    end

    subgraph L5[Layer5_Storage]
        Redis[(Redis)]
        Influx[(InfluxDB)]
        MinIO[(MinIO_Parquet)]
    end

    subgraph L6[Layer6_Business]
        FOMO[FOMO_UI]
        Grafana[Grafana_Heatmap]
        ML[AI_ML_Pipeline]
    end

    subgraph Ops[Ops_metrics]
        cAdvisor[cAdvisor]
        Prom[Prometheus]
        GrafOps[Grafana_Containers]
        cAdvisor --> Prom
        Prom --> GrafOps
    end

    Web -->|"1_batch_JSON"| API
    API -->|"2_produce"| RP
    RP -->|"3_consume"| Spark
    Spark -->|"4a_hot_agg"| Redis
    Spark -->|"4b_hot_coords"| Influx
    Spark -->|"4c_cold_path"| MinIO
    Redis -.->|"5a_query"| FOMO
    Influx -.->|"5b_query"| Grafana
    MinIO -.->|"5c_batch_read"| ML
```

## Quick start

Từ root repo (cần Docker Desktop). `docker compose up -d` đã gồm Spark, FOMO, Grafana, Prometheus, cAdvisor (có `mem_limit`/`cpus` demo ~32GB host):

```bash
docker compose up -d
docker compose up -d --build spark-clickstream
```

Chạy shop + ingestion trên host:

```bash
# Terminal 1 — web
cd apps/web && npm ci && cp .env.example .env && npm run dev

# Terminal 2 — ingestion
cd apps/ingestion-api && uv sync && cp .env.example .env && uv run uvicorn app.main:app --reload --port 8000
```

FOMO API và Grafana trong Compose (`:18000`, `:13000`). Mở shop: http://localhost:5173

Hướng dẫn đầy đủ: **[docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**.

## Port host (canonical)

| Service | Host |
|---|---|
| Web (Vite) | `5173` |
| Ingestion API | `8000` |
| FOMO API | `18000` |
| Grafana | `13000` (`admin` / `admin`) |
| Prometheus | `19090` |
| cAdvisor | `18080` |
| docker-stats-exporter | `19487` |
| Redpanda Kafka | `19092` |
| Redpanda Console | `28080` |
| Redis | `16379` |
| InfluxDB | `8087` |
| MinIO S3 / Console | `19000` / `19001` (`minioadmin` / `minioadmin`) |

## Verify nhanh

1. **FOMO** — product detail; badge theo `page_type` (vd. *“… các trang product detail”*) sau Spark → Redis.
2. **Grafana Heatmap** — http://localhost:13000/d/clickstream-heatmap/heatmap
3. **Grafana Containers** — http://localhost:13000/d/containers/containers (CPU/RAM `clickstream-*`)
4. **MinIO** — http://localhost:19001 — bucket `clickstream`, `raw/` + `agg/`

## Tài liệu

| Path | Vai trò |
|---|---|
| [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) | Runbook local end-to-end |
| [documents/dac-ta-he-thong-clickstream.md](documents/dac-ta-he-thong-clickstream.md) | Đặc tả học thuật hệ thống clickstream (+ PDF qua `documents/export-pdf.ps1`) |
| [docs/STREAMING_CONCEPTS.md](docs/STREAMING_CONCEPTS.md) | Window, watermark, bin, SDK batch vs Spark |
| [docs/EXPERIMENT_DESIGN.md](docs/EXPERIMENT_DESIGN.md) | Protocol thực nghiệm (Playwright + k6 + metrics) |
| [docs/experiments/results/k6-light-20260805T053539/REPORT.md](docs/experiments/results/k6-light-20260805T053539/REPORT.md) | Báo cáo mẫu k6 light (metrics + diagram) |
| [agent-documents/system-overview.md](agent-documents/system-overview.md) | Tổng quan hệ thống + data contract |
| [agent-documents/layers/README.md](agent-documents/layers/README.md) | Index 6 layer |
| [AGENTS.md](AGENTS.md) | Orchestration cho AI agent |

### App / infra README

- [apps/web](apps/web/README.md) · [apps/ingestion-api](apps/ingestion-api/README.md) · [apps/spark-jobs](apps/spark-jobs/README.md) · [apps/fomo-api](apps/fomo-api/README.md)
- [loadgen/playwright](loadgen/playwright/README.md) · [loadgen/k6](loadgen/k6/README.md) · [loadgen/eval](loadgen/eval/README.md)
- [infra/redpanda](infra/redpanda/README.md) · [infra/redis](infra/redis/README.md) · [infra/influxdb](infra/influxdb/README.md) · [infra/minio](infra/minio/README.md) · [infra/grafana](infra/grafana/README.md) · [infra/prometheus](infra/prometheus/README.md) · [infra/cadvisor](infra/cadvisor/README.md) · [infra/storage](infra/storage/README.md)
