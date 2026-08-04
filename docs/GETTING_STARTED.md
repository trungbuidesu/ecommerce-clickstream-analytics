# Getting Started — Local Runbook

Hướng dẫn vận hành stack **ecommerce-clickstream-analytics** trên máy local (Windows-friendly). Tổng quan ngắn: [README.md](../README.md). Spec thiết kế: [agent-documents/](../agent-documents/).

```mermaid
flowchart LR
  prereq[Prerequisites] --> compose[Compose_infra]
  compose --> apps[Local_apps]
  apps --> spark[Spark_job]
  spark --> traffic[Playwright_or_manual]
  traffic --> verify[Verify_3_paths]
```

---

## 1. Prerequisites

| Tool | Ghi chú |
|---|---|
| Docker Desktop | Compose: broker, sinks, Spark, FOMO, Grafana, Prometheus, cAdvisor |
| Node.js 20+ | `apps/web`, `loadgen/playwright` |
| Python 3.11+ + [uv](https://docs.astral.sh/uv/) | `apps/ingestion-api`, `apps/fomo-api`, smoke scripts |
| Playwright browsers | Sau `npm ci` trong `loadgen/playwright`: `npx playwright install chromium` |

Không cần JDK trên host nếu chạy Spark qua Docker (`spark-clickstream`).

Compose dùng `mem_limit`/`cpus` tối ưu demo trên host ~**32GB RAM** (Spark 6g / 3 CPU). Điều chỉnh trong [`docker-compose.yml`](../docker-compose.yml) nếu OOM.

---

## 2. Bring-up infra (Compose)

Từ **root** repo:

```bash
docker compose up -d
```

Lệnh này đã start **spark-clickstream**, **fomo-api**, **grafana**, **prometheus**, **cadvisor** (và sinks). Rebuild Spark khi đổi code job:

```bash
docker compose up -d --build spark-clickstream
```

Services chính trong [`docker-compose.yml`](../docker-compose.yml):

| Service | Vai trò |
|---|---|
| `redpanda` + `redpanda-init` | Broker + tạo topic |
| `redpanda-console` | UI topic / message |
| `redis` | Hot path FOMO keys |
| `influxdb` | Hot path `heatmap_bins` |
| `minio` + `minio-init` | Cold path bucket `clickstream` (`raw/`, `agg/`) |
| `spark-clickstream` | Stream processing → Redis / Influx / MinIO |
| `fomo-api` | HTTP đọc Redis (host `:18000`) |
| `grafana` | Heatmap (Influx) + Containers (Prometheus) `:13000` |
| `prometheus` | Scrape cAdvisor + docker-stats (`:19090`) |
| `cadvisor` | cgroup metrics (`:18080`; Desktop often no per-container names) |
| `docker-stats-exporter` | Docker Stats API → Grafana Containers (`:19487`) |

`redpanda-init` chạy một lần khi healthy — tạo topic `clickstream.raw-events` / `clickstream.invalid-events`.

Kiểm tra nhanh:

- Redpanda Console: http://localhost:28080
- Redis: `localhost:16379`
- Influx: http://localhost:8087
- MinIO Console: http://localhost:19001 (`minioadmin` / `minioadmin`)
- FOMO health: http://localhost:18000/health
- Grafana: http://localhost:13000 (`admin` / `admin`)
- Prometheus: http://localhost:19090
- cAdvisor: http://localhost:18080
- docker-stats-exporter: http://localhost:19487

Chi tiết: [infra/redpanda](../infra/redpanda/README.md), [infra/redis](../infra/redis/README.md), [infra/influxdb](../infra/influxdb/README.md), [infra/minio](../infra/minio/README.md), [infra/grafana](../infra/grafana/README.md), [infra/prometheus](../infra/prometheus/README.md), [infra/cadvisor](../infra/cadvisor/README.md).

---

## 3. Apps local (web + ingestion)

FOMO có thể dùng service Compose; web và ingestion thường chạy trên host để hot-reload.

### Web (`apps/web`)

```bash
cd apps/web
npm ci
cp .env.example .env
npm run dev
```

- URL: http://localhost:5173
- `VITE_INGESTION_URL` mặc định `http://localhost:8000`
- Proxy FOMO: `/api/fomo` → `:18000` (xem Vite config)

Xem [apps/web/README.md](../apps/web/README.md).

### Ingestion API (`apps/ingestion-api`)

```bash
cd apps/ingestion-api
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload --port 8000
```

- Health: http://localhost:8000/health
- `REDPANDA_BOOTSTRAP_SERVERS=localhost:19092`

Xem [apps/ingestion-api/README.md](../apps/ingestion-api/README.md).

### FOMO API (nếu chạy local thay vì Compose)

```bash
cd apps/fomo-api
uv sync
cp .env.example .env
uv run uvicorn app.main:app --host 0.0.0.0 --port 18000 --reload
```

Redis host: `localhost:16379`. Xem [apps/fomo-api/README.md](../apps/fomo-api/README.md).

---

## 4. Spark streaming job

**Khuyến nghị trên Windows:** chạy trong Docker (image có Java + Spark).

```bash
# từ root
docker compose up -d --build spark-clickstream
docker compose logs -f spark-clickstream
```

Trong Compose: `redpanda:9092`, Redis/Influx/MinIO nội bộ; window **5s**, watermark **30s**, Redis TTL **120s**, `SPARK_DRIVER_MEMORY=2g` dưới `mem_limit: 6g`.

Local (cần JDK 17+): xem [apps/spark-jobs/README.md](../apps/spark-jobs/README.md).

Log mỗi micro-batch nên có sink OK (`sink_redis_ok`, `sink_influx_ok`, `sink_minio_*`) — **không** dump PII / raw coordinates.

---

## 5. Traffic (manual hoặc Playwright)

### Manual

1. Mở http://localhost:5173
2. Duyệt Home → Sản phẩm → product detail → thêm giỏ → checkout
3. Di chuyển chuột trên trang để SDK batch `mouse_move` / click

### Playwright loadgen

```powershell
cd loadgen/playwright
npm ci
npx playwright install chromium
npx playwright test --headed --workers=1
```

Ma trận intensity (light/medium/heavy):

```powershell
npm run test:load:light
npm run test:load:medium
npm run test:load:heavy
```

Làm chậm action để quan sát:

```powershell
$env:PW_SLOW_MO='1000'
npx playwright test --headed --workers=1
```

(`PW_SLOW_MO` được đọc trong [`playwright.config.ts`](../loadgen/playwright/playwright.config.ts).)

Nếu lỗi `Executable doesn't exist` → chạy lại `npx playwright install chromium` (hoặc `npx playwright install`).

Xem [loadgen/playwright/README.md](../loadgen/playwright/README.md).

### k6 API stress + protocol thực nghiệm

Stress thẳng Ingestion (`POST /v1/events/batch`): [loadgen/k6/README.md](../loadgen/k6/README.md).

Thu thập metrics / tóm tắt run: [loadgen/eval/README.md](../loadgen/eval/README.md).

Protocol đầy đủ (factors, SLO, checklist): [EXPERIMENT_DESIGN.md](./EXPERIMENT_DESIGN.md).

---

## 6. Verify 3 path (+ containers)

Đợi vài micro-batch Spark (khoảng 10–30s sau traffic) rồi kiểm tra:

| Path | Cách verify |
|---|---|
| **Hot — FOMO / Redis** | Product detail: badge theo `page_type` (vd. *“… các trang product detail”*); `GET …/v1/fomo/active-users?page_type=product_detail` → `active_users > 0` |
| **Hot — Grafana / Influx** | http://localhost:13000/d/clickstream-heatmap/heatmap — Last 15m có data |
| **Cold — MinIO** | http://localhost:19001 — `raw/` + `agg/` Parquet |
| **Ops — Containers** | http://localhost:13000/d/containers/containers — series `clickstream-*` |

Checklist E2E: [agent-documents/logs/layers/e2e-verify.checklist.md](../agent-documents/logs/layers/e2e-verify.checklist.md).  
Playwright 3-path: [agent-documents/logs/layers/playwright-3path-verify.checklist.md](../agent-documents/logs/layers/playwright-3path-verify.checklist.md).

Smoke storage: xem [infra/storage/README.md](../infra/storage/README.md) (`uv run` từ `apps/spark-jobs` theo README đó).

ML PoC: [apps/spark-jobs/batch/README.md](../apps/spark-jobs/batch/README.md).

---

## 7. Troubleshooting

| Triệu chứng | Hướng xử lý |
|---|---|
| Playwright: `Executable doesn't exist` | `npx playwright install chromium` trong `loadgen/playwright` |
| Port đã dùng | Xem bảng port [README](../README.md) (`19092`, `13000`, `19090`, `18080`, …) |
| FOMO `active_users: 0` | Traffic `product_detail`, Spark sink Redis, TTL 120s; `docker compose logs spark-clickstream` |
| Grafana Heatmap “No data” | Last 15m; đợi batch sau mouse/click |
| Containers “No data” | `prometheus` + `docker-stats-exporter` up; Targets http://localhost:19090/targets (job `docker-stats`); cAdvisor alone thường không có tên `clickstream-*` trên Desktop |
| Spark OOM / restart loop | Giảm load hoặc tăng `mem_limit` Spark; giữ `SPARK_DRIVER_MEMORY` dưới cap |
| cAdvisor / docker.sock errors | Xem [infra/cadvisor/README.md](../infra/cadvisor/README.md); WSL2 backend |
| MinIO trống `raw/` / `agg/` | Log Spark `sink_minio_*_ok` |
| Ingestion không produce | Redpanda healthy; `REDPANDA_BOOTSTRAP_SERVERS=localhost:19092` |

Reset volumes:

```bash
docker compose down -v
docker compose up -d
```

---

## 8. Đọc tiếp

| Tài liệu | Nội dung |
|---|---|
| [system-overview.md](../agent-documents/system-overview.md) | Mục tiêu, Hot/Cold, data contract, ops metrics |
| [layers/README.md](../agent-documents/layers/README.md) | Index Layer 1–6 |
| [infra/prometheus](../infra/prometheus/README.md) / [infra/cadvisor](../infra/cadvisor/README.md) | Container metrics |
| [logs/layers/*.checklist.md](../agent-documents/logs/layers/) | Checklist implement / verify |
| [AGENTS.md](../AGENTS.md) | Orchestration agent |

`documents/` dành cho báo cáo LaTeX — không lẫn với runbook này hay `agent-documents/`.
