# Tổng quan hệ thống (System Overview)

**Dự án:** E-commerce Clickstream & Heatmap  
**Phiên bản tài liệu:** 1.0

Tài liệu này mô tả bức tranh toàn hệ thống. Chi tiết từng layer nằm trong [`layers/`](./layers/README.md).

---

## Mục lục

1. [Mục tiêu hệ thống](#1-mục-tiêu-hệ-thống)
2. [Sơ đồ kiến trúc](#2-sơ-đồ-kiến-trúc)
3. [Data pipeline](#3-data-pipeline-luồng-dữ-liệu)
4. [Hot Path và Cold Path](#4-hot-path-và-cold-path)
5. [Data contract (rút gọn)](#5-data-contract-rút-gọn)
6. [Liên kết layer](#6-liên-kết-layer)
7. [Tài liệu & thư mục liên quan](#7-tài-liệu--thư-mục-liên-quan)

---

## 1. Mục tiêu hệ thống

Hệ thống xử lý **real-time event streaming** (luồng sự kiện thời gian thực) cho nền tảng e-commerce demo. Nhiệm vụ chính:

- Thu thập hành vi người dùng: tọa độ chuột, click, `add_to_cart`, …
- Phân tích với độ trễ thấp (low latency).
- Định tuyến lưu trữ theo hai luồng:
  - **Hot Path** — phục vụ biểu đồ, chỉ số realtime (FOMO, heatmap gần tức thì).
  - **Cold Path** — lưu dài hạn (Parquet trên MinIO) phục vụ AI/ML.

Đây là pipeline big-data đủ lớp: collection → ingestion → broker → stream processing → storage tiering → business consumption.

---

## 2. Sơ đồ kiến trúc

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

    Web -->|"1_batch_JSON_200to500ms"| API
    API -->|"2_produce"| RP
    RP -->|"3_consume"| Spark
    Spark -->|"4a_hot_agg"| Redis
    Spark -->|"4b_hot_coords"| Influx
    Spark -->|"4c_cold_path"| MinIO
    Redis -.->|"5a_query"| FOMO
    Influx -.->|"5b_query"| Grafana
    MinIO -.->|"5c_batch_read"| ML
```

---

## 3. Data pipeline (luồng dữ liệu)

| Bước | Layer | Việc chính |
|---|---|---|
| 1 | Data Collection | Website + DataLayer + SDK buffer/batch; Playwright/k6 giả lập traffic |
| 2 | Ingestion | FastAPI nhận POST, validate nhẹ, produce Redpanda (stateless) |
| 3 | Message Broker | Redpanda hấp thụ spike, decouple (tách rời) API khỏi Spark |
| 4 | Stream Processing | Windowing, binning, filtering, routing |
| 5 | Storage Tiering | Redis + InfluxDB (hot) / MinIO Parquet (cold) |
| 6 | Business Value | FOMO UI, Grafana heatmap, AI/ML đọc cold path |

---

## 4. Hot Path và Cold Path

**Hot Path – Redis:** trạng thái tức thời theo **`page_type`**, ví dụ `page:product_detail:active_users = 120`. Frontend/FOMO query với mục tiêu latency thấp (không theo từng product_id).


**Hot Path – InfluxDB:** chuỗi dữ liệu không gian–thời gian. Grafana query để render heatmap gần realtime.

**Cold Path – MinIO/Parquet:** raw + aggregated events nén columnar. Giảm dung lượng, tăng tốc độ scan cho Data Science / AI/ML.

---

## 5. Data contract (rút gọn)

Batch từ Tracking SDK → Ingestion API (chi tiết đầy đủ ở Layer 1–2):

```json
{
  "schema_version": "1.0",
  "batch_id": "batch_01J4ABCD1234",
  "client_timestamp": 1715012345678,
  "session": {
    "session_id": "sess_9876abc123",
    "anonymous_user_id": "anon_456def",
    "device_type": "desktop",
    "viewport_width": 1440,
    "viewport_height": 900
  },
  "page": {
    "page_url": "/products/iphone-15-pro",
    "page_type": "product_detail",
    "referrer": "/products"
  },
  "events": [
    {
      "event_id": "evt_01J4E001",
      "event_type": "mouse_move",
      "timestamp": 1715012345678,
      "x_percent": 45.2,
      "y_percent": 30.8,
      "track_id": "product-image-main",
      "track_zone": "product-detail-left-panel",
      "metadata": {}
    },
    {
      "event_id": "evt_01J4E002",
      "event_type": "add_to_cart",
      "timestamp": 1715012345901,
      "x_percent": 72.4,
      "y_percent": 48.1,
      "track_id": "add-to-cart-button",
      "metadata": {
        "product_id": "IP15P-256-BLK",
        "price": 999.0,
        "quantity": 1
      }
    }
  ]
}
```

Sau Ingestion: flatten thành normalized event + `ingest_timestamp`, produce vào topic `clickstream.raw-events`.

---

## 6. Liên kết layer

| Layer | File |
|---|---|
| Index | [layers/README.md](./layers/README.md) |
| 1 – Data Collection | [layer-01-data-collection.md](./layers/layer-01-data-collection.md) |
| 2 – Ingestion | [layer-02-ingestion.md](./layers/layer-02-ingestion.md) |
| 3 – Message Broker | [layer-03-message-broker.md](./layers/layer-03-message-broker.md) |
| 4 – Stream Processing | [layer-04-stream-processing.md](./layers/layer-04-stream-processing.md) |
| 5 – Storage Tiering | [layer-05-storage-tiering.md](./layers/layer-05-storage-tiering.md) |
| 6 – Business Value | [layer-06-business-value.md](./layers/layer-06-business-value.md) |

---

## 7. Tài liệu & thư mục liên quan

| Path | Vai trò |
|---|---|
| [`README.md`](../README.md) | Entry root: overview, quick start, ports |
| [`docs/GETTING_STARTED.md`](../docs/GETTING_STARTED.md) | Runbook local end-to-end (gồm Prometheus / cAdvisor) |
| [`infra/prometheus/README.md`](../infra/prometheus/README.md) | Scrape container metrics |
| [`infra/cadvisor/README.md`](../infra/cadvisor/README.md) | Export Docker metrics (Desktop caveats) |
| [`AGENTS.md`](../AGENTS.md) | Orchestration cho AI agent |
| [`repository-structure.md`](./repository-structure.md) | Cây thư mục monorepo mục tiêu |
| [`coding-rules.md`](./coding-rules.md) / [`commit-rules.md`](./commit-rules.md) | Quy ước code & commit |
| `agent-documents/` | Spec kỹ thuật cho agent & dev |
| `documents/` | Báo cáo LaTeX (học thuật) — **không** lẫn với `agent-documents/` |

Stack mặc định: React + Vite + TypeScript + Tailwind (web), FastAPI (ingestion + FOMO), Redpanda, Spark, Redis, InfluxDB, MinIO, Grafana; ops: cAdvisor + Prometheus (container CPU/RAM, không thay heatmap Influx).

**Ops vs business:** clickstream metrics = Influx/`heatmap_bins` + FOMO Redis; container metrics = cAdvisor → Prometheus → Grafana dashboard **Containers**.

