# E-commerce Clickstream Analytics

Pipeline demo thu thập hành vi người dùng (chuột, click, `add_to_cart`, …), stream qua Redpanda + Spark, rồi định tuyến **Hot Path** (Redis / InfluxDB) và **Cold Path** (MinIO Parquet) để phục vụ FOMO UI, Grafana heatmap, và đọc batch AI/ML.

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

Từ root repo (cần Docker Desktop):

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

FOMO API và Grafana đã có trong Compose (`:18000`, `:13000`). Mở shop: http://localhost:5173

Hướng dẫn đầy đủ (prereq, Spark, Playwright, verify 3 path, troubleshooting): **[docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**.

## Port host (canonical)

| Service | Host |
|---|---|
| Web (Vite) | `5173` |
| Ingestion API | `8000` |
| FOMO API | `18000` |
| Grafana | `13000` (`admin` / `admin`) |
| Redpanda Kafka | `19092` |
| Redpanda Console | `28080` |
| Redis | `16379` |
| InfluxDB | `8087` |
| MinIO S3 / Console | `19000` / `19001` (`minioadmin` / `minioadmin`) |

## Verify nhanh

1. **FOMO** — mở product detail (vd. iPhone); badge kiểu *“N người đang xem…”* sau khi Spark ghi Redis.
2. **Grafana** — http://localhost:13000/d/clickstream-heatmap/heatmap — Events / By page type / Bins có data.
3. **MinIO** — http://localhost:19001 — bucket `clickstream`, prefix `raw/` và `agg/`.

## Tài liệu

| Path | Vai trò |
|---|---|
| [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) | Runbook local end-to-end |
| [agent-documents/system-overview.md](agent-documents/system-overview.md) | Tổng quan hệ thống + data contract |
| [agent-documents/layers/README.md](agent-documents/layers/README.md) | Index 6 layer |
| [AGENTS.md](AGENTS.md) | Orchestration cho AI agent |

### App / infra README

- [apps/web](apps/web/README.md) · [apps/ingestion-api](apps/ingestion-api/README.md) · [apps/spark-jobs](apps/spark-jobs/README.md) · [apps/fomo-api](apps/fomo-api/README.md)
- [loadgen/playwright](loadgen/playwright/README.md)
- [infra/redpanda](infra/redpanda/README.md) · [infra/redis](infra/redis/README.md) · [infra/influxdb](infra/influxdb/README.md) · [infra/minio](infra/minio/README.md) · [infra/grafana](infra/grafana/README.md) · [infra/storage](infra/storage/README.md)
