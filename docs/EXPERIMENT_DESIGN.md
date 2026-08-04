# Experiment Design — Clickstream SUT

Protocol thực nghiệm cho **stack hiện tại** (Web → Ingestion → Redpanda → Spark → Redis / Influx / MinIO → FOMO / Grafana).

Không so sánh stack đối thủ. **Baseline** trong protocol = idle + light load trên cùng SUT trước khi ramp.

Liên quan: [GETTING_STARTED.md](./GETTING_STARTED.md) · [STREAMING_CONCEPTS.md](./STREAMING_CONCEPTS.md) · [loadgen/k6](../loadgen/k6/README.md) · [loadgen/playwright](../loadgen/playwright/README.md) · [loadgen/eval](../loadgen/eval/README.md).

---

## 1. Mục tiêu

Chứng minh (số liệu tái lập được) rằng pipeline tiered:

1. Chịu workload **realistic** (Playwright browser sessions) và **API stress** (k6 → Ingestion).
2. Hot path vẫn phục vụ FOMO / heatmap trong ngưỡng demo.
3. Cold path vẫn ghi Parquet; container không OOM / restart loop ở mức medium.

---

## 2. SUT & anti-confounders

| Hạng mục | Quy ước |
|---|---|
| SUT | Compose + web/ingestion host theo [GETTING_STARTED.md](./GETTING_STARTED.md) |
| Resource caps | Giữ `mem_limit`/`cpus` trong `docker-compose.yml` (demo ~32GB host) |
| Parallelism | **Một** cell (kind × intensity) tại một thời điểm |
| Identity | Ghi `git rev-parse --short HEAD`, OS, thời gian UTC, `run_id` |
| Reset giữa run | Ghi rõ nếu reuse Redis/Influx/MinIO state; ưu tiên chờ TTL Redis (~120s) hoặc note “dirty state” |

---

## 3. Factors (biến độc lập)

| Factor | Mức | Tool |
|---|---|---|
| `workload_kind` | `realistic` \| `api_stress` | Playwright \| k6 |
| `intensity` | `light` \| `medium` \| `heavy` | workers / VUs |
| Phase | warm-up → steady → cooldown | runner / k6 stages |

### Ma trận intensity

| Intensity | Playwright (`realistic`) | k6 (`api_stress`) |
|---|---|---|
| light | `--workers=1` | VUs **10** |
| medium | `--workers=3` | VUs **50** |
| heavy | `--workers=5` | VUs **100** |

Duration mặc định (k6 stages trong script; Playwright theo số repeat):

- Warm-up: ~2 phút (hoặc idle collect trước load)
- Steady: ~5–10 phút (k6) / đủ `repeat-each` để ~5 phút (Playwright)
- Cooldown: ~1 phút rồi `collect`

Chạy **tuần tự** từng cell.

---

## 4. Metrics (biến phụ thuộc)

| Nhóm | Metric | Nguồn |
|---|---|---|
| Ingestion | throughput, latency p50/p95/p99, error% | k6 `--summary-export` |
| E2E realism | session pass rate; FOMO `active_users > 0` | Playwright exit + FOMO API |
| Broker | topic describe / message presence | `rpk` via collect (best-effort) |
| Spark | sink ok/fail trong logs (best-effort) | `docker compose logs` |
| Hot path | Redis `page:*:active_users`; Influx `heatmap_bins` recent | collect script |
| Cold path | object count `raw/` + `agg/` | MinIO |
| Ops | CPU/RAM `clickstream-*` | Prometheus `dockerstats_*` |

Thu thập: [`loadgen/eval/collect_run.py`](../loadgen/eval/collect_run.py) → `metrics.json`.  
Tóm tắt: [`loadgen/eval/summarize_run.py`](../loadgen/eval/summarize_run.py) → markdown từ template.

---

## 5. SLO demo (chấp nhận)

Ngưỡng ban đầu — chỉnh sau dry-run nếu máy host khác biệt:

| ID | Điều kiện | Mức áp dụng |
|---|---|---|
| SLO-1 | k6 HTTP error rate **&lt; 1%** | medium (light cũng kỳ vọng pass; heavy chỉ ghi saturation) |
| SLO-2 | FOMO `GET /v1/fomo/active-users?page_type=product_detail` → `active_users > 0` trong **≤ 60s** sau traffic có tọa độ / product_detail | light + medium (`realistic` hoặc `api_stress` với `page_type=product_detail`) |
| SLO-3 | Không OOM / restart loop `spark-clickstream` trong steady medium | medium |
| SLO-4 | MinIO có object mới hoặc count `raw/`+`agg/` không giảm về 0 sau steady (pipeline cold sống) | light+ |

Heavy: **không bắt buộc pass** SLO-1; ghi nhận khi error%/latency tăng (saturation).

---

## 6. Quy trình chạy một cell

1. `docker compose up -d` và chờ Spark healthy; web + ingestion theo runbook.
2. Tạo `run_id` (ví dụ `20260805T051800Z-k6-medium`) và thư mục:
   `docs/experiments/results/<run_id>/`
3. **Idle baseline (2′):** không traffic →  
   `uv run python collect_run.py --run-dir ... --label idle`
4. Chạy load:
   - Playwright: `npm run test:load:light|medium|heavy` trong `loadgen/playwright`
   - k6: xem [loadgen/k6/README.md](../loadgen/k6/README.md) (`--summary-export` vào run dir)
5. Ngay sau steady:  
   `uv run python collect_run.py --run-dir ... --label post`
6. (Tuỳ chọn) poll FOMO đến khi `active_users > 0` hoặc hết 60s — ghi vào template.
7. `summarize_run.py` → điền / sinh `summary.md` từ [`_template.md`](./experiments/results/_template.md).

---

## 7. Dry-run checklist

- [x] Compose + Spark up
- [x] Idle collect OK (`metrics-idle.json`)
- [ ] Playwright light → FOMO/Grafana smoke (manual; npm scripts ready)
- [ ] k6 light/medium → summary JSON (requires k6 on PATH)
- [x] Một `summary.md` mẫu: [`experiments/results/dryrun-idle-collect/summary.md`](./experiments/results/dryrun-idle-collect/summary.md)
- [x] k6 light full cell + báo cáo: [`experiments/results/k6-light-20260805T053539/REPORT.md`](./experiments/results/k6-light-20260805T053539/REPORT.md)

Smoke 2026-08-05: 20 HTTP batches → FOMO `active_users=20` trong ≤60s; MinIO object count tăng; SLO demo giữ nguyên.

k6 light (10 VUs, ~5m): **6843** requests, **0%** error, p95 **~8 ms**; FOMO 0→17; Influx/MinIO tăng — chi tiết trong REPORT trên.

---

## 8. Kết quả

Mỗi run: `metrics.json`, optional `k6-summary.json`, `summary.md`.  
Không commit payload PII / tọa độ thô; chỉ aggregate counts và latency.
