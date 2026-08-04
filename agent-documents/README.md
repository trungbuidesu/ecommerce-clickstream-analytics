# Agent Documents — Mục lục

Bộ tài liệu thiết kế và quy ước cho dự án **ecommerce-clickstream-analytics**.

**Bắt đầu từ:** [`AGENTS.md`](../AGENTS.md) (orchestration).

Hub người đọc / GitHub: [`README.md`](../README.md). Runbook local: [`docs/GETTING_STARTED.md`](../docs/GETTING_STARTED.md).

| File | Vai trò |
|---|---|
| [../README.md](../README.md) | Entry root: quick start, ports, links |
| [../docs/GETTING_STARTED.md](../docs/GETTING_STARTED.md) | Runbook bring-up + verify 3 path + Containers |
| [../infra/prometheus/README.md](../infra/prometheus/README.md) | Prometheus scrape cAdvisor |
| [../infra/cadvisor/README.md](../infra/cadvisor/README.md) | cAdvisor container metrics |
| [system-overview.md](./system-overview.md) | Tổng quan hệ thống, Hot/Cold Path, data contract rút gọn |
| [layers/README.md](./layers/README.md) | Index 6 layer + sơ đồ end-to-end |
| [layers/layer-01-data-collection.md](./layers/layer-01-data-collection.md) | Layer 1 – thu thập & giả lập |
| [layers/layer-02-ingestion.md](./layers/layer-02-ingestion.md) | Layer 2 – Ingestion API |
| [layers/layer-03-message-broker.md](./layers/layer-03-message-broker.md) | Layer 3 – Redpanda |
| [layers/layer-04-stream-processing.md](./layers/layer-04-stream-processing.md) | Layer 4 – Spark |
| [layers/layer-05-storage-tiering.md](./layers/layer-05-storage-tiering.md) | Layer 5 – Redis / Influx / MinIO |
| [layers/layer-06-business-value.md](./layers/layer-06-business-value.md) | Layer 6 – FOMO / Grafana / ML |
| [repository-structure.md](./repository-structure.md) | Cây thư mục monorepo mục tiêu |
| [coding-rules.md](./coding-rules.md) | Quy ước viết code (mirror: `.cursor/rules/coding.mdc`) |
| [commit-rules.md](./commit-rules.md) | Quy ước commit (mirror: `.cursor/rules/commit.mdc`) |

`documents/` (ngoài thư mục này) dành cho báo cáo LaTeX — không đặt spec Markdown vào đó.
