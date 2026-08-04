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
| Docker Desktop | Compose cho Redpanda, Redis, Influx, MinIO, Spark, FOMO, Grafana |
| Node.js 20+ | `apps/web`, `loadgen/playwright` |
| Python 3.11+ + [uv](https://docs.astral.sh/uv/) | `apps/ingestion-api`, `apps/fomo-api`, smoke scripts |
| Playwright browsers | Sau `npm ci` trong `loadgen/playwright`: `npx playwright install chromium` |

Không cần JDK trên host nếu chạy Spark qua Docker (`spark-clickstream`).

---

## 2. Bring-up infra (Compose)

Từ **root** repo:

```bash
docker compose up -d
```

Services chính trong [`docker-compose.yml`](../docker-compose.yml):

| Service | Vai trò |
|---|---|
| `redpanda` + `redpanda-init` | Broker + tạo topic |
| `redpanda-console` | UI topic / message |
| `redis` | Hot path FOMO keys |
| `influxdb` | Hot path `heatmap_bins` |
| `minio` + `minio-init` | Cold path bucket `clickstream` (`raw/`, `agg/`) |
| `fomo-api` | HTTP đọc Redis (host `:18000`) |
| `grafana` | Heatmap dashboard (host `:13000`) |

`redpanda-init` chạy một lần khi healthy — tạo topic `clickstream.raw-events` / `clickstream.invalid-events`.

Kiểm tra nhanh:

- Redpanda Console: http://localhost:28080
- Redis: `localhost:16379`
- Influx: http://localhost:8087
- MinIO Console: http://localhost:19001 (`minioadmin` / `minioadmin`)
- FOMO health: http://localhost:18000/health
- Grafana: http://localhost:13000 (`admin` / `admin`)

Chi tiết từng sink: [infra/redpanda](../infra/redpanda/README.md), [infra/redis](../infra/redis/README.md), [infra/influxdb](../infra/influxdb/README.md), [infra/minio](../infra/minio/README.md), [infra/grafana](../infra/grafana/README.md).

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

Trong Compose, job dùng `redpanda:9092`, Redis/Influx/MinIO nội bộ. Demo defaults: window **5s**, watermark **30s**, Redis TTL **120s**.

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

Làm chậm action để quan sát:

```powershell
$env:PW_SLOW_MO='1000'
npx playwright test --headed --workers=1
```

(`PW_SLOW_MO` được đọc trong [`playwright.config.ts`](../loadgen/playwright/playwright.config.ts).)

Nếu lỗi `Executable doesn't exist` → chạy lại `npx playwright install chromium` (hoặc `npx playwright install`).

Xem [loadgen/playwright/README.md](../loadgen/playwright/README.md).

---

## 6. Verify 3 path

Đợi vài micro-batch Spark (khoảng 10–30s sau traffic) rồi kiểm tra:

| Path | Cách verify |
|---|---|
| **Hot — FOMO / Redis** | Product detail: badge *“N người đang xem…”*; hoặc `GET http://localhost:18000/v1/fomo/active-users?page_type=product_detail` → `active_users > 0` |
| **Hot — Grafana / Influx** | http://localhost:13000/d/clickstream-heatmap/heatmap — Last 15m: Events, By page type, Bins có data |
| **Cold — MinIO** | Console http://localhost:19001 — bucket `clickstream`, dưới `raw/` và `agg/` có Parquet theo `dt=` / `hour=` |

Checklist đầy đủ đã chạy E2E: [agent-documents/logs/layers/e2e-verify.checklist.md](../agent-documents/logs/layers/e2e-verify.checklist.md).  
Playwright 3-path: [agent-documents/logs/layers/playwright-3path-verify.checklist.md](../agent-documents/logs/layers/playwright-3path-verify.checklist.md).

Smoke storage (optional):

```bash
# từ root / theo README infra/storage
# ví dụ: python infra/storage/smoke_read.py (xem infra/storage/README.md)
```

ML PoC đọc Parquet: [apps/spark-jobs/batch/README.md](../apps/spark-jobs/batch/README.md).

---

## 7. Troubleshooting

| Triệu chứng | Hướng xử lý |
|---|---|
| Playwright: `Executable doesn't exist` / thiếu `chrome.exe` | `cd loadgen/playwright` rồi `npx playwright install chromium` |
| Port đã dùng (9092, 3000, 6379, …) | Stack dùng port host đã đổi (`19092`, `13000`, `16379`, …) — xem bảng ở [README](../README.md) |
| FOMO luôn `active_users: 0` | Chưa có traffic `product_detail`, Spark chưa sink Redis, hoặc TTL 120s hết; xem `docker compose logs spark-clickstream` |
| Grafana “No data” | Time range Last 15m; Spark → Influx; đợi vài batch sau khi có mouse/click |
| MinIO trống `raw/` / `agg/` | Spark chưa `sink_minio_*_ok`; kiểm tra health MinIO + log Spark |
| Ingestion không produce | `docker compose ps` Redpanda healthy; `REDPANDA_BOOTSTRAP_SERVERS=localhost:19092`; log API `produce_ok` |
| Web không gửi batch | Ingestion `:8000` up; CORS / `VITE_INGESTION_URL`; DevTools Network |

Reset dữ liệu broker/volume (phá hủy local data):

```bash
docker compose down -v
docker compose up -d
```

---

## 8. Đọc tiếp

| Tài liệu | Nội dung |
|---|---|
| [system-overview.md](../agent-documents/system-overview.md) | Mục tiêu, Hot/Cold, data contract |
| [layers/README.md](../agent-documents/layers/README.md) | Index Layer 1–6 |
| [layer-01 … layer-06](../agent-documents/layers/) | Spec từng layer |
| [logs/layers/*.checklist.md](../agent-documents/logs/layers/) | Checklist implement / verify |
| [AGENTS.md](../AGENTS.md) | Orchestration agent |
| [coding-rules.md](../agent-documents/coding-rules.md) / [commit-rules.md](../agent-documents/commit-rules.md) | Quy ước code & commit |

`documents/` dành cho báo cáo LaTeX — không lẫn với runbook này hay `agent-documents/`.
