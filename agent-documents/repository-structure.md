# Cây thư mục repository (Repository Structure)

Tài liệu mô tả **cây thư mục mục tiêu** của monorepo. Một số thư mục chưa được scaffold — vẫn dùng làm chuẩn khi thêm code mới.

---

## Cây thư mục mục tiêu

```text
ecommerce-clickstream-analytics/
├── AGENTS.md                         # Orchestration cho AI agent
├── LICENSE
├── README.md                         # (repo README — có thể bổ sung sau)
├── .env.example                      # Mẫu biến môi trường (không commit .env)
├── docker-compose.yml                # Redpanda, Redis, Influx, MinIO, Spark, FOMO, Grafana, Prometheus, cAdvisor
│
├── apps/                             # Ứng dụng chạy được (deployable)
│   ├── web/                          # Layer 1: React + Vite + Tracking SDK
│   ├── ingestion-api/                # Layer 2: FastAPI
│   ├── spark-jobs/                   # Layer 4: streaming / batch
│   │   ├── streaming/
│   │   └── batch/
│   └── fomo-api/                     # Layer 6: query Redis cho FOMO
│
├── packages/
│   └── event-schema/                 # Shared data contract (JSON Schema / types)
│
├── loadgen/                          # Layer 1: giả lập traffic
│   ├── playwright/                   # Browser-real sessions
│   ├── k6/                           # Stress trực tiếp Ingestion API
│   └── eval/                         # Collect / summarize experiment metrics
│
├── infra/
│   ├── redpanda/                     # Layer 3
│   ├── grafana/                      # Layer 6 dashboards (Heatmap + Containers)
│   ├── prometheus/                   # Ops: scrape cAdvisor
│   ├── cadvisor/                     # Ops: Docker container metrics
│   ├── influxdb/                     # Layer 5 Hot Path
│   ├── redis/                        # Layer 5 Hot Path
│   ├── minio/                        # Layer 5 Cold Path
│   └── storage/                      # Smoke read Hot/Cold
│
├── docs/
│   ├── GETTING_STARTED.md            # Runbook local
│   ├── STREAMING_CONCEPTS.md         # Window / watermark / bin
│   ├── EXPERIMENT_DESIGN.md          # Protocol thực nghiệm
│   └── experiments/results/          # Run summaries (+ template)
│
├── agent-documents/                  # Spec cho agent & developer (Markdown)
│   ├── README.md
│   ├── system-overview.md
│   ├── repository-structure.md       # (file này)
│   ├── coding-rules.md
│   ├── commit-rules.md
│   └── layers/
│       ├── README.md
│       ├── layer-01-data-collection.md
│       ├── layer-02-ingestion.md
│       ├── layer-03-message-broker.md
│       ├── layer-04-stream-processing.md
│       ├── layer-05-storage-tiering.md
│       └── layer-06-business-value.md
│
├── documents/                        # Báo cáo học thuật LaTeX (tương lai)
│   └── report/                       # main.tex, chapters/, figures/, bib/
│
└── .cursor/
    └── rules/
        ├── coding.mdc                # Mirror của coding-rules.md
        └── commit.mdc                # Mirror của commit-rules.md
```

---

## Mapping thư mục ↔ layer

| Thư mục | Layer | Vai trò |
|---|---|---|
| `apps/web` | 1 (+ UI FOMO ở 6) | Website demo + Tracking SDK |
| `loadgen/` | 1 | Playwright / k6 / eval scripts |
| `apps/ingestion-api` | 2 | HTTP ingestion, produce Redpanda |
| `infra/redpanda` | 3 | Broker config |
| `apps/spark-jobs` | 4 | Stream / batch processing |
| `infra/redis`, `infra/influxdb`, `infra/minio` | 5 | Hot / Cold storage |
| `apps/fomo-api`, `infra/grafana` | 6 | Khai thác nghiệp vụ |
| `infra/prometheus`, `infra/cadvisor` | ops | Container CPU/RAM → Grafana Containers |
| `packages/event-schema` | ngang layer | Contract dùng chung |
| `agent-documents/` | — | Spec triển khai / agent |
| `documents/` | — | LaTeX báo cáo môn học |

---

## Hai loại tài liệu — đừng lẫn

| Thư mục | Nội dung | Định dạng | Đối tượng |
|---|---|---|---|
| `agent-documents/` | Kiến trúc, layer design, rules | Markdown | Agent, developer |
| `documents/` | Báo cáo / thesis | LaTeX → PDF | Giảng viên, hội đồng |

Khi cập nhật quy ước code/commit: sửa **cả** Markdown trong `agent-documents/` **và** file mirror `.cursor/rules/*.mdc`.

---

## Liên kết

- [System Overview](./system-overview.md)
- [Layers index](./layers/README.md)
- [AGENTS.md](../AGENTS.md)
