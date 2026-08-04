# Thiết kế các Layer (Layers Design)

Tài liệu gốc gom chung 6 layer của hệ thống E-commerce Clickstream & Heatmap. Mỗi layer có file chi tiết riêng; đọc file này trước để nắm bức tranh tổng thể, rồi mở layer liên quan tới task đang làm.

## Bảng tổng quan

| Layer | Tên | Trách nhiệm chính | Công nghệ chính | Path code dự kiến | File chi tiết |
|---|---|---|---|---|---|
| 1 | Data Collection | Thu thập & giả lập hành vi người dùng | React, Vite, TS, Tracking SDK, Playwright/k6 | `apps/web`, `loadgen/` | [layer-01-data-collection.md](./layer-01-data-collection.md) |
| 2 | Ingestion | Nhận batch HTTP, validate, produce event | FastAPI, Kafka-compatible producer | `apps/ingestion-api` | [layer-02-ingestion.md](./layer-02-ingestion.md) |
| 3 | Message Broker | Buffer & decouple (tách rời) ingestion khỏi processing | Redpanda (Kafka-compatible) | `infra/redpanda` | [layer-03-message-broker.md](./layer-03-message-broker.md) |
| 4 | Stream Processing | Windowing, binning, filtering, routing | Apache Spark Structured Streaming | `apps/spark-jobs` | [layer-04-stream-processing.md](./layer-04-stream-processing.md) |
| 5 | Storage Tiering | Hot Path + Cold Path storage | Redis, InfluxDB, MinIO/Parquet | `infra/` | [layer-05-storage-tiering.md](./layer-05-storage-tiering.md) |
| 6 | Business Value | FOMO, heatmap dashboard, AI/ML | Frontend FOMO, Grafana, ML pipeline | `apps/fomo-api`, `infra/grafana` | [layer-06-business-value.md](./layer-06-business-value.md) |

## Luồng end-to-end

```text
Traffic Generator / User
    ↓
Layer 1: Website + DataLayer + Tracking SDK (batch JSON 200–500ms)
    ↓
Layer 2: Ingestion API (validate + normalize + produce)
    ↓
Layer 3: Redpanda topics
    ↓
Layer 4: Spark Structured Streaming
    ├─ Hot Path aggregation  → Redis
    ├─ Hot Path coordinates  → InfluxDB
    └─ Cold Path columnar    → MinIO (Parquet)
    ↓
Layer 6: FOMO UI / Grafana Heatmap / AI-ML
```

## Sơ đồ kiến trúc

```mermaid
graph TD
    subgraph L1[Layer1_DataCollection]
        Web[E-commerce_Website]
        Bot[Playwright_or_k6]
        Bot -.->|simulate| Web
    end

    subgraph L2[Layer2_Ingestion]
        API[Ingestion_API]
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

    Web -->|"batch JSON"| API
    API -->|produce| RP
    RP -->|consume| Spark
    Spark -->|hot_agg| Redis
    Spark -->|hot_coords| Influx
    Spark -->|cold_path| MinIO
    Redis -.->|query| FOMO
    Influx -.->|query| Grafana
    MinIO -.->|batch_read| ML
```

## Độ sâu tài liệu

- **Layer 1–6:** đặc tả + demo đã implement end-to-end (xem checklist `logs/layers/`).
- Chi tiết contract chốt: `infra/*/README.md` và code — ưu tiên hơn ví dụ lịch sử trong markdown nếu lệch.

## Tài liệu liên quan

- [System Overview](../system-overview.md)
- [Repository Structure](../repository-structure.md)
- [AGENTS.md](../../AGENTS.md) — orchestration cho agent
